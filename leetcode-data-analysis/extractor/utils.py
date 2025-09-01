import json
from datetime import datetime, timezone
from typing import Any, Optional, List, Dict


def parse_runtime_ms(runtime: Any) -> Optional[int]:
    if runtime is None:
        return None
    try:
        if isinstance(runtime, (int, float)):
            return int(runtime)
        s = str(runtime).strip().lower()
        if s.endswith("ms"):
            return int(float(s.replace("ms", "").strip()))
        return int(float(s))
    except Exception:
        return None


def parse_memory_kb(memory: Any) -> Optional[int]:
    if memory is None:
        return None
    try:
        if isinstance(memory, (int, float)):
            return int(memory)
        s = str(memory).strip().lower()
        if s.endswith("kb"):
            return int(float(s.replace("kb", "").strip()))
        if s.endswith("mb"):
            return int(float(s.replace("mb", "").strip()) * 1024)
        return int(float(s))
    except Exception:
        return None


def ts_to_iso(ts: Any) -> Optional[str]:
    if ts is None:
        return None
    try:
        t = int(ts)
        return datetime.fromtimestamp(t, tz=timezone.utc).isoformat()
    except Exception:
        return None


def normalize_status(status: Optional[str]) -> str:
    if not status:
        return "other"
    s = status.strip().lower()
    if "accepted" in s:
        return "accepted"
    if "wrong" in s or "answer" in s:
        return "wrong_answer"
    if "time" in s:
        return "time_limit_exceeded"
    if "runtime" in s:
        return "runtime_error"
    if "compile" in s:
        return "compile_error"
    return s


def normalize_difficulty(d: Optional[str]) -> Optional[str]:
    if not d:
        return None
    d = d.strip().title()
    if d in ("Easy", "Medium", "Hard"):
        return d
    return d