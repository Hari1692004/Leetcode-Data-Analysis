import pandas as pd
import json
from typing import List, Dict, Any, Optional
import sqlite3
import logging

logger = logging.getLogger(__name__)
logger.addHandler(logging.NullHandler())


def load_submissions_df(db_path: str, limit: Optional[int] = None) -> pd.DataFrame:
    conn = sqlite3.connect(db_path)
    query = "SELECT * FROM submissions"
    if limit:
        query += f" LIMIT {limit}"
    df = pd.read_sql_query(query, conn, parse_dates=["created_at"])
    conn.close()
    return df


def explode_tags(df: pd.DataFrame, tags_col: str = "tags") -> pd.DataFrame:
    rows = []
    for _, r in df.iterrows():
        tags = []
        try:
            tags = json.loads(r[tags_col]) if isinstance(r[tags_col], str) else (r[tags_col] or [])
        except Exception:
            tags = r[tags_col] or []
        if not tags:
            rows.append({**r.to_dict(), "tag": None})
        else:
            for t in tags:
                nr = {**r.to_dict(), "tag": t}
                rows.append(nr)
    return pd.DataFrame(rows)


def export_features_one_hot(db_path: str, out_csv: str, max_tags: int = 100):
    df = load_submissions_df(db_path)
    # basic features
    df["hour"] = pd.to_datetime(df["created_at"]).dt.hour
    df["dow"] = pd.to_datetime(df["created_at"]).dt.dayofweek
    # expand tags to top N
    exploded = explode_tags(df)
    top_tags = exploded["tag"].value_counts().head(max_tags).index.tolist()
    def tag_vector(tags_json):
        try:
            tags = json.loads(tags_json) if isinstance(tags_json, str) else (tags_json or [])
        except Exception:
            tags = tags_json or []
        return {f"tag__{t}": (1 if t in tags else 0) for t in top_tags}
    tag_df = pd.DataFrame(df["tags"].apply(tag_vector).tolist()).fillna(0).astype(int)
    out = pd.concat([df.reset_index(drop=True), tag_df.reset_index(drop=True)], axis=1)
    # encode difficulty
    out["difficulty_easy"] = (out["difficulty"] == "Easy").astype(int)
    out["difficulty_medium"] = (out["difficulty"] == "Medium").astype(int)
    out["difficulty_hard"] = (out["difficulty"] == "Hard").astype(int)
    # drop large columns
    out = out.drop(columns=["tags"])
    out.to_csv(out_csv, index=False)
    logger.info("Exported features to %s", out_csv)
    return out_csv