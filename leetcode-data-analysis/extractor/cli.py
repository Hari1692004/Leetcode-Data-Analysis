#!/usr/bin/env python3
import argparse
import os
import logging
from extractor.graphql_client import GraphQLClient
from extractor.ingestion import Ingestor
from extractor.storage import SqliteStorage
from extractor.features import export_features_one_hot

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("leetcode-ingest")

def main():
    p = argparse.ArgumentParser(description="LeetCode robust ingestion + enrichment")
    p.add_argument("--username", "-u", required=True, help="LeetCode username")
    p.add_argument("--session", "-s", default=os.getenv("LEETCODE_SESSION"), help="LEETCODE_SESSION cookie (or set env)")
    p.add_argument("--db", default="data/leetcode.db", help="SQLite DB path")
    p.add_argument("--query-dir", default="queries", help="Directory containing .graphql templates")
    p.add_argument("--delay", type=float, default=1.0, help="Seconds between GraphQL requests")
    p.add_argument("--page-size", type=int, default=100, help="Problem metadata page size")
    p.add_argument("--page-limit", type=int, default=50, help="Submission page limit per request")
    p.add_argument("--enrich", action="store_true", help="Enable optional enrichment (scrape submission code length)")
    p.add_argument("--gap", type=int, default=1800, help="Session gap threshold in seconds")
    p.add_argument("--export-features", default=None, help="Output CSV path to export one-hot tag features")
    args = p.parse_args()

    if not args.session:
        logger.warning("No LEETCODE_SESSION provided. Submission history may be unavailable.")

    client = GraphQLClient(session_cookie=args.session, request_delay=args.delay, raw_dir="raw")
    storage = SqliteStorage(db_path=args.db)
    ingestor = Ingestor(args.username, client, storage, query_dir=args.query_dir)

    rows = ingestor.fetch_and_store(page_size=args.page_size, page_limit=args.page_limit, enrich=args.enrich, session_gap_seconds=args.gap)
    logger.info("Ingestion finished. %d rows", len(rows))

    if args.export_features:
        export_features_one_hot(args.db, args.export_features)
        logger.info("Features exported to %s", args.export_features)

if __name__ == "__main__":
    main()