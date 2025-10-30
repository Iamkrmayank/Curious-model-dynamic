"""Utility functions."""
import json
import re
from typing import Optional


def detect_hi_or_en(text: str) -> str:
    """Return 'hi' if text is mostly Devanagari, else 'en'."""
    if not text:
        return "en"
    devanagari = sum(0x0900 <= ord(c) <= 0x097F for c in text)
    latin = sum(('A' <= c <= 'Z') or ('a' <= c <= 'z') for c in text)
    total_letters = devanagari + latin
    if total_letters == 0:
        return "hi" if devanagari > 0 else "en"
    return "hi" if (devanagari / total_letters) >= 0.25 else "en"


def slugify_filename(text: str) -> str:
    """Convert text to a safe filename."""
    s = (text or "webstory").strip().lower()
    s = re.sub(r"[:/\\]+", "-", s)
    s = re.sub(r"\s+", "_", s)
    s = re.sub(r"[^a-z0-9_\-\.]", "", s)
    return s or "webstory"


def robust_parse_model_json(raw_reply: str) -> Optional[dict]:
    """Parse model reply into a dict or return None."""
    parsed = None
    try:
        parsed = json.loads(raw_reply)
    except Exception:
        m = re.search(r"\{[\s\S]*\}", raw_reply)
        if m:
            try:
                parsed = json.loads(m.group(0))
            except Exception:
                parsed = None
    return parsed if isinstance(parsed, dict) else None
