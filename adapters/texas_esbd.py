"""Adapter for the Texas Electronic State Business Daily (ESBD) on
txsmartbuy.gov - run by the Comptroller. State agencies must post
solicitations over $25k here, and Texas SmartBuy members (counties, ISDs,
hospital districts, cities) post here too, so it carries local bids as well.
Public, no login.

The ESBD search page is a NetSuite SuiteCommerce app that loads its results
from a JSON service (ESBD.Service.ss) that answers ordinary HTTP requests,
so this needs no browser:
  - POST {"status": "1"} pages through every open solicitation ("Posted",
    which includes "Addendum Posted") - ~500 at a time, 24 a page. Each row
    has title, agency, due date and NIGP class codes, but no description.
  - POST {"status": "1", "keyword": kw} runs the site's own keyword search,
    which also searches the description. Hits that didn't match on title or
    NIGP codes get their description from ESBD.Details.Service.ss and are
    re-checked locally with a word-boundary match, so a loose server match
    doesn't get through.
"""
import html
import re
import time
import urllib.parse

import requests

BASE_URL = "https://www.txsmartbuy.gov"
SERVICE_BASE = f"{BASE_URL}/app/extensions/CPA/CPAMain/1.0.0/services"
LIST_URL = f"{SERVICE_BASE}/ESBD.Service.ss?c=852252&n=2"
DETAIL_URL = f"{SERVICE_BASE}/ESBD.Details.Service.ss"
OPEN_STATUS = "1"  # "Posted" - the site's status filter also returns "Addendum Posted"
MAX_PAGES = 60     # safety stop: ~500 open solicitations is ~22 pages
HEADERS = {"User-Agent": "Mozilla/5.0", "Content-Type": "application/json"}

_AGENCY_CODE_RE = re.compile(r"\s+-\s+[A-Z]?\d+\s*$")
_TAG_RE = re.compile(r"<[^>]+>")


def _post(body):
    resp = requests.post(LIST_URL, json={"lines": [], "urlRoot": "esbd", **body},
                         headers=HEADERS, timeout=60)
    resp.raise_for_status()
    return resp.json()


def _row(line):
    ref = (line.get("solicitationId") or "").strip()
    due = " ".join(x for x in (line.get("responseDue"), line.get("responseTime")) if x)
    return {
        "ref": ref,
        "title": html.unescape(line.get("title") or "").strip(),
        "nigp": " ".join((line.get("nigpCodes") or "").split()),
        "description": "",
        # "Fort Bend ISD - S0791" -> "Fort Bend ISD"
        "org": _AGENCY_CODE_RE.sub("", (line.get("agencyName") or "").strip()),
        "close_date": due,
        "status": line.get("statusName") or "Posted",
        "link": f"{BASE_URL}/esbd/{urllib.parse.quote(ref, safe='')}",
    }


def _pages(body):
    """Yield every line for a search, page by page."""
    page, seen = 1, 0
    while page <= MAX_PAGES:
        data = _post({**body, "page": str(page)})
        lines = data.get("lines") or []
        if not lines:
            return
        yield from lines
        seen += len(lines)
        if seen >= int(data.get("totalRecordsFound") or 0):
            return
        page += 1
        time.sleep(0.3)


def fetch_all_open():
    return [_row(l) for l in _pages({"status": OPEN_STATUS})]


def fetch_description(ref):
    resp = requests.get(DETAIL_URL, params={"c": "852252", "n": "2", "identification": ref,
                                            "urlRoot": "esbd", "email": "", "optOutKey": ""},
                        headers={"User-Agent": HEADERS["User-Agent"]}, timeout=60)
    resp.raise_for_status()
    raw = resp.json().get("description") or ""
    return " ".join(html.unescape(_TAG_RE.sub(" ", raw)).split())


def _pattern(keyword):
    return re.compile(r"\b" + re.escape(keyword) + r"\b", re.IGNORECASE)


def search(keywords):
    """All open solicitations matching any keyword in title, NIGP codes or
    description. Returns rows in keyword order, deduped by ref."""
    all_open = fetch_all_open()
    by_ref = {r["ref"]: r for r in all_open}
    print(f"[texas_esbd] {len(all_open)} open solicitations pulled")

    hits, seen = [], set()
    desc_cache = {}
    for kw in keywords:
        pat = _pattern(kw)
        for r in all_open:
            if r["ref"] not in seen and (pat.search(r["title"]) or pat.search(r["nigp"])):
                seen.add(r["ref"])
                hits.append(r)
        # The site's keyword search also reads descriptions - check those.
        for line in _pages({"status": OPEN_STATUS, "keyword": kw}):
            ref = (line.get("solicitationId") or "").strip()
            if not ref or ref in seen:
                continue
            if ref not in desc_cache:
                try:
                    desc_cache[ref] = fetch_description(ref)
                except Exception as e:
                    print(f"[texas_esbd] description fetch failed for {ref}: {e}")
                    desc_cache[ref] = ""
            if pat.search(desc_cache[ref]):
                r = by_ref.get(ref) or _row(line)
                r["description"] = desc_cache[ref]
                seen.add(ref)
                hits.append(r)
    return hits
