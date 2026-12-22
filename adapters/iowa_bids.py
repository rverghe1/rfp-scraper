"""Adapter for Iowa's bid opportunities site (bidopportunities.iowa.gov) -
run by the Department of Administrative Services. Every state agency must
post its formal bids here (DOT and the regent universities also run their
own sites). Public, no login.

The "Active Bid Opportunities" table loads from a plain JSON endpoint
(DT_HostedBidsSearch) that answers ordinary HTTP requests, so this needs no
browser. Only a few dozen active bids exist at a time and each carries a
full description, so it pulls them all and filters title + description by
keyword locally (same pattern as adapters/webs_wa.py).
"""
import datetime
import re
from zoneinfo import ZoneInfo

import requests

BASE_URL = "https://bidopportunities.iowa.gov"
SEARCH_URL = f"{BASE_URL}/Home/DT_HostedBidsSearch?agencyId=&enteredSearchText="
try:
    _CENTRAL = ZoneInfo("America/Chicago")
except Exception:  # no system tz database in the container - fixed CST is close enough for a deadline
    _CENTRAL = datetime.timezone(datetime.timedelta(hours=-6))
_MS_RE = re.compile(r"/Date\((-?\d+)\)/")


def _fmt_date(raw):
    """'/Date(1799089200000)/' (epoch ms, UTC) -> '12/31/2026 02:00 PM'
    in Iowa local time. No zone suffix, so dateutil reads it cleanly in
    core/classifier.py's deadline check."""
    m = _MS_RE.search(raw or "")
    if not m:
        return raw or ""
    dt = datetime.datetime.fromtimestamp(int(m.group(1)) / 1000, tz=datetime.timezone.utc)
    return dt.astimezone(_CENTRAL).strftime("%m/%d/%Y %I:%M %p")


def fetch_all_open():
    resp = requests.get(SEARCH_URL, timeout=60)
    resp.raise_for_status()
    results = []
    for b in resp.json().get("aaData") or []:
        if not b.get("IsActive", True):
            continue
        results.append({
            "ref": b.get("BidNumber") or b.get("ID") or "",
            "title": (b.get("Solicitation") or "").strip(),
            "description": " ".join((b.get("Description") or "").split()),
            "org": (b.get("AgencyName") or "").strip(),
            "county": (b.get("CountyName") or "").strip(),
            "close_date": _fmt_date(b.get("ExpirationDate")),
            "status": b.get("Status") or "Open",
            "link": f"{BASE_URL}/Home/BidInfo?bidId={b.get('ID', '')}",
        })
    return results


def filter_keyword(rows, keyword):
    pattern = re.compile(r"\b" + re.escape(keyword) + r"\b", re.IGNORECASE)
    return [r for r in rows if pattern.search(r["title"]) or pattern.search(r["description"])]
