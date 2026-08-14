from __future__ import annotations

import re
import unicodedata
from urllib.parse import urlsplit


_TRACKING_PREFIXES = ("utm_",)


def normalize_text(value: str | None) -> str | None:
    if not value or not value.strip():
        return None
    folded = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^a-z0-9]+", " ", folded.casefold()).strip() or None


def normalize_email(value: str | None) -> str | None:
    return value.strip().casefold() if value and value.strip() else None


def normalize_url(value: str | None) -> str | None:
    if not value or not value.strip():
        return None
    raw = value.strip()
    parsed = urlsplit(raw if "://" in raw else f"https://{raw}")
    host = (parsed.hostname or "").casefold()
    if host.startswith("www."):
        host = host[4:]
    if not host:
        return None
    port = parsed.port
    if port and not ((parsed.scheme == "http" and port == 80) or (parsed.scheme == "https" and port == 443)):
        host = f"{host}:{port}"
    path = re.sub(r"/+", "/", parsed.path or "").rstrip("/").casefold()
    return f"{host}{path}"


def normalize_domain(value: str | None) -> str | None:
    normalized = normalize_url(value)
    return normalized.split("/", 1)[0] if normalized else None


def person_company_key(first_name: str | None, last_name: str | None, company: str | None) -> str | None:
    person = normalize_text(" ".join(part for part in (first_name, last_name) if part))
    org = normalize_text(company)
    return f"{person}|{org}" if person and org else None


def dedup_keys(candidate: dict[str, object]) -> dict[str, str]:
    keys: dict[str, str | None] = {
        "email": normalize_email(str(candidate.get("email") or "")),
        "linkedin": normalize_url(str(candidate.get("linkedin_url") or "")),
        "youtube": normalize_url(str(candidate.get("youtube_url") or "")),
        "x": normalize_url(str(candidate.get("x_url") or "")),
        "instagram": normalize_url(str(candidate.get("instagram_url") or "")),
        "person_company": person_company_key(
            str(candidate.get("first_name") or ""),
            str(candidate.get("last_name") or ""),
            str(candidate.get("company") or ""),
        ),
        "website_domain": normalize_domain(str(candidate.get("website") or "")),
    }
    return {key: value for key, value in keys.items() if value}

