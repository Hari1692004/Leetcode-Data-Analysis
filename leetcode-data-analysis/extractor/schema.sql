CREATE TABLE IF NOT EXISTS problems (
    title TEXT PRIMARY KEY,
    title_slug TEXT NOT NULL,
    frontend_id TEXT NOT NULL,
    difficulty TEXT NOT NULL,
    ac_rate REAL,
    total_accepted INTEGER,
    total_submissions INTEGER,
    paid_only BOOLEAN,
    has_solution BOOLEAN,
    has_video_solution BOOLEAN,
    topic_tags TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS submissions (
    submission_id TEXT PRIMARY KEY,
    problem_title TEXT NOT NULL,
    status TEXT NOT NULL,
    language TEXT NOT NULL,
    runtime TEXT,
    memory TEXT,
    timestamp INTEGER NOT NULL,
    url TEXT,
    attempt_count INTEGER,
    attempt_ordinal INTEGER,
    first_attempt_ts INTEGER,
    first_accepted_ts INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (problem_title) REFERENCES problems(title)
);

CREATE INDEX IF NOT EXISTS idx_submissions_problem_title ON submissions(problem_title);
CREATE INDEX IF NOT EXISTS idx_submissions_timestamp ON submissions(timestamp);
CREATE INDEX IF NOT EXISTS idx_problems_difficulty ON problems(difficulty);