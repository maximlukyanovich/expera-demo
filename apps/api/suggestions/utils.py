import hashlib
import re


def normalize_title(value: str) -> str:
    if not value:
        return ""

    normalized = re.sub(r"\s+", " ", value.strip().lower())
    return normalized


def hash_with_salt(value: str, salt: str) -> str:
    if value is None:
        value = ""
    raw = f"{value}{salt}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def resolve_interest_level(votes_count: int, thresholds: dict) -> str:
    high = thresholds.get("high")
    medium = thresholds.get("medium")
    low = thresholds.get("low")

    if high is not None and votes_count >= high:
        return "HIGH"
    if medium is not None and votes_count >= medium:
        return "MEDIUM"
    if low is not None and votes_count >= low:
        return "LOW"
    return "NEW"
