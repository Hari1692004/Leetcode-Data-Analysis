import time
import json
import logging
from typing import Dict, Any, Optional
import os
import requests
from functools import wraps

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())


def retry(max_attempts: int = 5, backoff_factor: float = 0.5, allowed_exceptions=(Exception,)):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            attempt = 0
            while True:
                try:
                    return fn(*args, **kwargs)
                except allowed_exceptions as e:
                    attempt += 1
                    if attempt >= max_attempts:
                        logger.exception("Max retries reached.")
                        raise
                    sleep_for = backoff_factor * (2 ** (attempt - 1))
                    logger.warning("Retry %d/%d after exception: %s; sleeping %.2fs", attempt, max_attempts, e, sleep_for)
                    time.sleep(sleep_for)
        return wrapper
    return decorator


class GraphQLClient:
    """
    Minimal GraphQL client with rate-limiting, retries and raw-page persistence.
    """

    def __init__(self, base_url: str = "https://leetcode.com/graphql/",
                 session_cookie: Optional[str] = None,
                 user_agent: Optional[str] = None,
                 request_delay: float = 1.0,
                 raw_dir: str = "raw"):
        self.base_url = base_url
        self.session = requests.Session()
        self.request_delay = float(request_delay or 1.0)
        self._last_request = 0.0
        headers = {
            "Content-Type": "application/json",
            "Referer": "https://leetcode.com",
            "User-Agent": user_agent or "leetcode-extractor/1.0"
        }
        if session_cookie:
            headers["Cookie"] = f"LEETCODE_SESSION={session_cookie}"
        self.session.headers.update(headers)
        self.raw_dir = raw_dir
        os.makedirs(self.raw_dir, exist_ok=True)

    def load_query(self, path: str) -> str:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()

    def _rate_limit(self):
        now = time.time()
        delta = now - self._last_request
        if delta < self.request_delay:
            time.sleep(self.request_delay - delta)

    @retry(max_attempts=6, backoff_factor=0.7, allowed_exceptions=(requests.exceptions.RequestException,))
    def post(self, query: str, variables: Dict[str, Any], persist_raw: bool = True, raw_tag: Optional[str] = None) -> Dict[str, Any]:
        self._rate_limit()
        payload = {"query": query, "variables": variables}
        resp = self.session.post(self.base_url, json=payload, timeout=30)
        resp.raise_for_status()
        self._last_request = time.time()
        data = resp.json()
        if persist_raw:
            tag = raw_tag or f"raw_{int(time.time() * 1000)}"
            fn = os.path.join(self.raw_dir, f"{tag}.json")
            try:
                with open(fn, "w", encoding="utf-8") as f:
                    json.dump({"payload": payload, "response": data}, f, indent=2, ensure_ascii=False)
            except Exception:
                logger.exception("Failed to persist raw page")
        if "errors" in data:
            logger.warning("GraphQL returned errors: %s", data.get("errors"))
            return data
        return data.get("data", {})