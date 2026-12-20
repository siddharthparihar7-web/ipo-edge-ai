import os
import requests
import streamlit as st

BASE_URL = "https://api.ipoalerts.in"
STATUSES = ("open", "upcoming", "announced")
MAX_PAGES_PER_STATUS = 25
GMP_KEYS = {"gmp", "kostak", "subjecttosauda", "gmptrend", "gmptrends"}

def get_api_key():
    try:
        key = st.secrets.get("IPOALERTS_API_KEY", "")
    except Exception:
        key = ""
    return str(key or os.getenv("IPOALERTS_API_KEY", "")).strip()

def strip_gmp_fields(value):
    if isinstance(value, dict):
        return {k: strip_gmp_fields(v) for k, v in value.items()
                if str(k).replace("_", "").replace("-", "").lower() not in GMP_KEYS}
    if isinstance(value, list):
        return [strip_gmp_fields(v) for v in value]
    return value

def fetch_page(status, page, api_key):
    headers = {"Accept": "application/json"}
    if api_key:
        headers["x-api-key"] = api_key
    response = requests.get(
        f"{BASE_URL}/ipos",
        params={"status": status, "type": "EQ", "page": page, "limit": 1},
        headers=headers, timeout=20
    )
    response.raise_for_status()
    payload = response.json()
    if not isinstance(payload, dict):
        raise ValueError("Unexpected API response")
    return payload

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_mainboard_ipos():
    api_key = get_api_key()
    records, errors, pagination = {}, [], {}
    for status in STATUSES:
        page, total_pages = 1, 1
        while page <= min(total_pages, MAX_PAGES_PER_STATUS):
            try:
                payload = fetch_page(status, page, api_key)
                meta = payload.get("meta") or {}
                rows = payload.get("ipos") or []
                total_pages = int(meta.get("totalPages") or 1)
                pagination[status] = {
                    "total": meta.get("count"),
                    "pages_fetched": page,
                    "total_pages": total_pages,
                    "info": meta.get("info")
                }
                for row in rows:
                    if isinstance(row, dict):
                        clean = strip_gmp_fields(row)
                        clean["_feed_status"] = status
                        identity = str(clean.get("id") or clean.get("symbol") or clean.get("name") or "")
                        if identity:
                            records[identity] = clean
                if not api_key or not rows:
                    break
                page += 1
            except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
                errors.append(f"{status}: {exc}")
                break
    return {
        "ipos": list(records.values()),
        "errors": errors,
        "pagination": pagination,
        "has_api_key": bool(api_key),
        "partial": not bool(api_key),
        "source": "ipoalerts.in"
    }
