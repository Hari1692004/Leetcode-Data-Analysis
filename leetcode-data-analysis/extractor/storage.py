import sqlite3
import json
import os
from typing import List, Dict, Any, Optional
import logging

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())


DEFAULT_SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS problems (
    problem_id TEXT PRIMARY KEY,
    frontend_id TEXT,
    title TEXT,
    difficulty TEXT,
    ac_rate REAL,
    is_paid_only INTEGER,
    tags_json TEXT
);

CREATE TABLE IF NOT EXISTS submissions (
    submission_id TEXT PRIMARY KEY,
    user_id TEXT,
    problem_id TEXT,
    problem_title TEXT,
    difficulty TEXT,
    tags TEXT,
    language TEXT,
    status TEXT,
    runtime_ms INTEGER,
    memory_kb INTEGER,
    attempt_count INTEGER,
    attempt_ordinal INTEGER,
    time_taken_seconds INTEGER,
    first_attempt_ts INTEGER,
    first_accepted_ts INTEGER,
    created_at TEXT,
    session_id TEXT,
    source TEXT,
    runtime_percentile REAL,
    memory_percentile REAL,
    code_length INTEGER
);

CREATE INDEX IF NOT EXISTS idx_submissions_user_created_at ON submissions(user_id, created_at);
CREATE INDEX IF NOT EXISTS idx_submissions_problem_id ON submissions(problem_id);
CREATE INDEX IF NOT EXISTS idx_submissions_session ON submissions(session_id);
"""


class SqliteStorage:
    def __init__(self, db_path: str = "data/leetcode.db"):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path) or ".", exist_ok=True)
        self.conn = sqlite3.connect(self.db_path, detect_types=sqlite3.PARSE_DECLTYPES)
        self.conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self):
        cur = self.conn.cursor()
        cur.executescript(DEFAULT_SCHEMA)
        self.conn.commit()

    def upsert_problems(self, problems: List[Dict[str, Any]]):
        cur = self.conn.cursor()
        sql = """
INSERT OR REPLACE INTO problems (problem_id, frontend_id, title, difficulty, ac_rate, is_paid_only, tags_json)
VALUES (?, ?, ?, ?, ?, ?, ?)
"""
        for p in problems:
            cur.execute(sql, (
                p.get("problem_id"),
                p.get("frontend_id"),
                p.get("title"),
                p.get("difficulty"),
                p.get("ac_rate"),
                int(bool(p.get("is_paid_only"))),
                json.dumps(p.get("tags") or [])
            ))
        self.conn.commit()

    def insert_submissions(self, rows: List[Dict[str, Any]]):
        cur = self.conn.cursor()
        sql = """
INSERT OR REPLACE INTO submissions (
    submission_id, user_id, problem_id, problem_title, difficulty, tags,
    language, status, runtime_ms, memory_kb, attempt_count, attempt_ordinal,
    time_taken_seconds, first_attempt_ts, first_accepted_ts, created_at,
    session_id, source, runtime_percentile, memory_percentile, code_length
) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
"""
        for r in rows:
            cur.execute(sql, (
                r.get("submission_id"),
                r.get("user_id"),
                r.get("problem_id"),
                r.get("problem_title"),
                r.get("difficulty"),
                json.dumps(r.get("tags") or []),
                r.get("language"),
                r.get("status"),
                r.get("runtime_ms"),
                r.get("memory_kb"),
                r.get("attempt_count"),
                r.get("attempt_ordinal"),
                r.get("time_taken_seconds"),
                r.get("first_attempt_ts"),
                r.get("first_accepted_ts"),
                r.get("created_at"),
                r.get("session_id"),
                r.get("source"),
                r.get("runtime_percentile"),
                r.get("memory_percentile"),
                r.get("code_length"),
            ))
        self.conn.commit()

    def close(self):
        self.conn.close()