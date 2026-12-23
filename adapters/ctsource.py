"""Adapter for CTsource, Connecticut's bid board (portal.ct.gov/das/ctsource/
bidboard). The page embeds Proactis WebProcure's public bid board, which
loads from a plain JSON full-text search service - no login, no browser.
Besides state agencies and UConn, Connecticut towns, cities and boards of
education post here (Stamford, Greenwich, East Hartford Public Schools,
Wilton BOE, ...), and `creatorOrg` names the actual posting body.

The search returns everything ever posted, 10 records per call. sort=sd
orders by start date, newest first, so each keyword search pages until the
postings are older than LOOKBACK_DAYS and keeps only
ctBidstatus.publicStatus == "Open" (confirmed 2026-12-23: the facet's
"Open" count matches that field). The response deadline is `openDate`
(bid opening); `prtcpEndDate` is a creation-time stamp, not a deadline.

The service stems and ORs words ("skilled nursing" matches anything with
"skilled" or "nursing"; "staffing" matches "Staff Training"), so multi-word
keywords are sent as quoted phrases and every hit is re-checked with a
whole-word match on title + description.
"""
import datetime
import re
import time

import requests

SEARCH_URL = "https://webprocure.proactiscloud.com/wp-full-text-search/search/sols"
CUSTOMER_ID = 51
LOOKBACK_DAYS = 240
MAX_PAGES = 15
BOARD_URL = "https://portal.ct.gov/das/ctsource/bidboard"


def _date(ms):
    if not ms:
        return None
    return datetime.datetime.fromtimestamp(ms / 1000, tz=datetime.timezone.utc)


def _get(params):
    """WebProcure sometimes resets the connection when called quickly in a
    row - pause between calls and retry a reset twice."""
    for attempt in range(3):
        try:
            time.sleep(0.5)
            resp = requests.get(SEARCH_URL, timeout=60, headers={"User-Agent": "Mozilla/5.0"}, params=params)
            resp.raise_for_status()
            return resp.json()
        except requests.ConnectionError:
            if attempt == 2:
                raise
            time.sleep(10 * (attempt + 1))


def search(keyword):
    cutoff = datetime.datetime.now(tz=datetime.timezone.utc) - datetime.timedelta(days=LOOKBACK_DAYS)
    pattern = re.compile(r"\b" + re.escape(keyword) + r"\b", re.IGNORECASE)
    results = []
    for page in range(MAX_PAGES):
        records = _get({"customerid": CUSTOMER_ID, "q": f'"{keyword}"' if " " in keyword else keyword,
                        "from": page * 10, "sort": "sd", "f": "", "oids": ""}).get("records") or []
        if not records:
            break
        for r in records:
            if (r.get("ctBidstatus") or {}).get("publicStatus") != "Open":
                continue
            title = " ".join((r.get("title") or "").split())
            description = " ".join(re.sub(r"<[^>]+>", " ", r.get("description") or "").split())
            if not (pattern.search(title) or pattern.search(description)):
                continue
            end = _date(r.get("openDate"))
            results.append({
                "ref": r.get("bidNumber") or str(r.get("bidid", "")),
                "title": title,
                "description": description,
                "org": ((r.get("creatorOrg") or {}).get("name") or
                        (r.get("ownerOrg") or {}).get("name") or "").strip(),
                "close_date": end.strftime("%m/%d/%Y %I:%M %p") if end else "",
                "status": "Open",
                "link": BOARD_URL,
                "bidid": r.get("bidid"),
            })
        oldest = _date(records[-1].get("startDate"))
        if oldest is not None and oldest < cutoff:
            break
    return results
