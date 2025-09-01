import os
import logging
from typing import List, Dict, Any, Optional
from .graphql_client import GraphQLClient
from .utils import parse_runtime_ms, parse_memory_kb, ts_to_iso, normalize_status, normalize_difficulty
from .enricher import fetch_submission_code_length

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())


class Ingestor:
    """
    High-level ingestion orchestrator.
    Use fetch_and_store(...) to run full pipeline (metadata, submissions, normalize, enrich, persist).
    """

    def __init__(self, username: str, client: GraphQLClient, storage, query_dir: str = "queries"):
        self.username = username
        self.client = client
        self.storage = storage
        self.query_dir = query_dir

    def _load_query(self, name: str) -> str:
        path = os.path.join(self.query_dir, name)
        return self.client.load_query(path)

    def fetch_problem_meta(self, page_size: int = 100) -> Dict[str, Dict[str, Any]]:
        meta = {}
        skip = 0
        query = self._load_query("problemsetQuestionList.graphql")
        while True:
            variables = {"categorySlug": "", "limit": page_size, "skip": skip, "filters": {}}
            data = self.client.post(query, variables, persist_raw=True, raw_tag=f"problems_skip_{skip}")
            block = data.get("problemsetQuestionList", {}) if isinstance(data, dict) else {}
            questions = block.get("questions", []) or []
            for q in questions:
                slug = q.get("titleSlug")
                if not slug:
                    continue
                meta[slug] = {
                    "problem_id": slug,
                    "frontend_id": q.get("frontendQuestionId"),
                    "title": q.get("title"),
                    "difficulty": normalize_difficulty(q.get("difficulty")),
                    "tags": [t.get("name") for t in q.get("topicTags") or []],
                    "ac_rate": q.get("acRate"),
                    "is_paid_only": q.get("paidOnly", False)
                }
            total = block.get("total")
            skip += len(questions)
            if len(questions) < page_size or (total is not None and skip >= total):
                break
        logger.info("Fetched %d problem metadata entries", len(meta))
        return meta

    def fetch_all_submissions(self, page_limit: int = 100, max_retries: int = 3, retry_delay: float = 5.0) -> List[Dict[str, Any]]:
        """Fetch all submissions using cursor-based pagination with retries.
        
        Args:
            page_limit: Number of submissions per page (max 100)
            max_retries: Maximum number of retry attempts per request
            retry_delay: Base delay between retries (exponential backoff)
            
        Returns:
            List of raw submission dictionaries
        """
        all_subs: List[Dict[str, Any]] = []
        last_key = None
        query = self._load_query("submissionList.graphql")
        page_no = 0
        
        while True:
            # Use cursor-based pagination only (no offset)
            variables = {"offset": 0, "limit": min(page_limit, 100), "lastKey": last_key, "questionSlug": ""}
            
            # Implement retry logic
            retry_count = 0
            while retry_count <= max_retries:
                try:
                    data = self.client.post(
                        query, 
                        variables, 
                        persist_raw=True, 
                        raw_tag=f"subs_lk_{last_key or 'None'}"
                    )
                    block = data.get("submissionList", {}) if isinstance(data, dict) else {}
                    subs = block.get("submissions", []) or []
                    break
                except Exception as e:
                    retry_count += 1
                    if retry_count > max_retries:
                        logger.error("Failed to fetch submissions after %d retries: %s", max_retries, e)
                        raise
                    wait = retry_delay * (2 ** (retry_count - 1))  # exponential backoff
                    logger.warning(
                        "Fetch failed (attempt %d/%d), retrying in %.1f seconds: %s",
                        retry_count, max_retries, wait, e
                    )
                    import time
                    time.sleep(wait)
            
            all_subs.extend(subs)
            last_key = block.get("lastKey")
            has_next = bool(block.get("hasNext"))
            page_no += 1
            
            logger.info(
                "Fetched submissions page %d: %d records (hasNext=%s, lastKey=%s)", 
                page_no, len(subs), has_next, last_key
            )
            
            if not has_next or not last_key:
                break
                
        logger.info("Total submissions fetched: %d", len(all_subs))
        return all_subs

    def normalize_and_enrich(self, raw_subs: List[Dict[str, Any]], problem_meta: Dict[str, Any],
                             enrich: bool = False, session_gap_seconds: int = 1800) -> List[Dict[str, Any]]:
        # dedupe and sort
        unique = {s.get("id"): s for s in raw_subs if s.get("id")}
        sorted_subs = sorted(unique.values(), key=lambda s: int(s.get("timestamp") or 0))
        # group by problem slug
        groups = {}
        for s in sorted_subs:
            slug = s.get("titleSlug") or s.get("title") or "unknown"
            groups.setdefault(slug, []).append(s)

        # session segmentation (global chronological)
        session_map = {}
        last_ts = None
        session_counter = 0
        for s in sorted_subs:
            ts = int(s.get("timestamp") or 0)
            if last_ts is None or (ts - last_ts) > session_gap_seconds:
                session_counter += 1
            session_map[s.get("id")] = f"session_{session_counter}"
            last_ts = ts

        rows = []
        requests_session = self.client.session if enrich else None

        for slug, subs in groups.items():
            subs_sorted = sorted(subs, key=lambda x: int(x.get("timestamp") or 0))
            first_attempt_ts = int(subs_sorted[0].get("timestamp") or 0) if subs_sorted else None
            first_accepted_ts = None
            for s in subs_sorted:
                if (s.get("statusDisplay") or "").strip().lower() == "accepted":
                    first_accepted_ts = int(s.get("timestamp") or 0)
                    break
            time_taken = None
            if first_attempt_ts and first_accepted_ts:
                time_taken = max(0, first_accepted_ts - first_attempt_ts)
            total_attempts = len(subs_sorted)
            for idx, s in enumerate(subs_sorted, start=1):
                runtime_ms = parse_runtime_ms(s.get("runtime"))
                memory_kb = parse_memory_kb(s.get("memory"))
                created_at = ts_to_iso(s.get("timestamp"))
                meta = problem_meta.get(slug, {})
                row = {
                    "submission_id": s.get("id"),
                    "user_id": self.username,
                    "problem_id": slug,
                    "problem_title": s.get("title") or meta.get("title"),
                    "difficulty": meta.get("difficulty"),
                    "tags": meta.get("tags") or [],
                    "language": s.get("lang"),
                    "status": normalize_status(s.get("statusDisplay")),
                    "runtime_ms": runtime_ms,
                    "memory_kb": memory_kb,
                    "attempt_count": total_attempts,
                    "attempt_ordinal": idx,
                    "time_taken_seconds": time_taken,
                    "first_attempt_ts": first_attempt_ts,
                    "first_accepted_ts": first_accepted_ts,
                    "created_at": created_at,
                    "session_id": session_map.get(s.get("id")),
                    "source": "graphql",
                    "runtime_percentile": s.get("runtimePercentile"),
                    "memory_percentile": s.get("memoryPercentile"),
                    "code_length": None
                }
                if enrich and requests_session:
                    sub_url = s.get("url")
                    if sub_url:
                        try:
                            code_len = fetch_submission_code_length(requests_session, sub_url, delay=self.client.request_delay)
                            row["code_length"] = code_len
                        except Exception:
                            logger.exception("Enrichment failed for %s", sub_url)
                rows.append(row)
        logger.info("Normalized %d submission rows", len(rows))
        return rows

    def validate_rows(self, rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        valid = []
        seen_ids = set()
        for r in rows:
            sid = r.get("submission_id")
            pid = r.get("problem_id")
            if not sid:
                logger.warning("Dropping row without submission_id: %s", r)
                continue
            if sid in seen_ids:
                logger.debug("Duplicate submission_id skipped: %s", sid)
                continue
            seen_ids.add(sid)
            if not pid:
                logger.warning("Row with missing problem_id: %s", sid)
                # still include but mark problem_id as unknown
                r["problem_id"] = "unknown"
            # ensure attempt ordinal <= attempt_count
            ao = r.get("attempt_ordinal") or 0
            ac = r.get("attempt_count") or 0
            if ac and ao > ac:
                logger.warning("attempt_ordinal > attempt_count for %s; fixing", sid)
                r["attempt_count"] = max(ac, ao)
            valid.append(r)
        logger.info("Validated %d rows", len(valid))
        return valid

    def fetch_and_store(self, page_size: int = 100, page_limit: int = 100,
                        enrich: bool = False, session_gap_seconds: int = 1800,
                        max_retries: int = 3, retry_delay: float = 5.0) -> List[Dict[str, Any]]:
        """Run the full ingestion pipeline.
        
        Args:
            page_size: Number of problems to fetch per page
            page_limit: Number of submissions per page (max 100)
            enrich: Whether to fetch additional submission data
            session_gap_seconds: Time gap to consider a new coding session
            max_retries: Maximum retry attempts for failed requests
            retry_delay: Base delay between retries (exponential backoff)
            
        Returns:
            List of processed submission records
        """
        # 1. problems
        problem_meta = self.fetch_problem_meta(page_size=page_size)
        problems = list(problem_meta.values())
        self.storage.upsert_problems(problems)
        
        # 2. submissions with retry handling
        raw_subs = self.fetch_all_submissions(
            page_limit=page_limit,
            max_retries=max_retries,
            retry_delay=retry_delay
        )
        
        # 3. normalize & enrich
        rows = self.normalize_and_enrich(
            raw_subs,
            problem_meta,
            enrich=enrich,
            session_gap_seconds=session_gap_seconds
        )
        
        # 4. validate
        rows = self.validate_rows(rows)
        
        # 5. persist
        self.storage.insert_submissions(rows)
        logger.info("Stored %d normalized rows", len(rows))
        return rows