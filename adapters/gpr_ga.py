"""Adapter for the Georgia Procurement Registry (ssl.doas.state.ga.us/gpr) -
Georgia's central bid registry, run by DOAS. Public, no login. Unlike most
state portals it also carries local-government postings: counties, cities,
health boards and school boards post here (free; required for local bids
over $100K), alongside state agencies.

The search page is a DataTables grid backed by a JSON endpoint
(POST /gpr/eventSearch). A plain `requests` POST gets an empty, non-JSON
reply, so the call is made with fetch() from inside the loaded page instead.

The site's own keyword box only matches event ID and title, and the whole
registry has only a few hundred OPEN events at a time, so this pulls every
open event in one go and filters by keyword locally (same pattern as
adapters/webs_wa.py). Closed/awarded history goes back to 2009 but isn't
fetched: run_all.py doesn't write closed postings anywhere right now.
"""
import re

BASE_URL = "https://ssl.doas.state.ga.us/gpr/"
PAGE_SIZE = 500

# Mirrors the form fields the page itself sends (minus the DataTables
# column definitions, which the endpoint doesn't need).
_FETCH_JS = """async ({start, length}) => {
    const body = new URLSearchParams({
        draw: '1', start: String(start), length: String(length),
        'order[0][column]': '5', 'order[0][dir]': 'asc',
        'search[value]': '', 'search[regex]': 'false',
        responseType: 'ALL', eventStatus: 'OPEN', eventIdTitle: '',
        govType: 'ALL', govEntity: '', catType: 'ALL', eventProcessType: 'ALL',
        dateRangeType: '', rangeStartDate: '', rangeEndDate: '',
        isReset: 'false', persisted: '', refreshSearchData: 'false',
    });
    const r = await fetch('/gpr/eventSearch', {
        method: 'POST', body,
        headers: {'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8',
                  'X-Requested-With': 'XMLHttpRequest'},
    });
    return await r.json();
}"""


def fetch_all_open(page):
    page.goto(BASE_URL, timeout=40000)
    page.wait_for_selector("#eventSearchButton", timeout=20000)
    events, start = [], 0
    while True:
        data = page.evaluate(_FETCH_JS, {"start": start, "length": PAGE_SIZE})
        batch = data.get("data") or []
        events.extend(batch)
        start += PAGE_SIZE
        if not batch or start >= data.get("recordsFiltered", 0):
            break

    results = []
    for e in events:
        num = e.get("esourceNumber") or ""
        results.append({
            "ref": num,
            "title": (e.get("title") or "").strip(),
            "description": (e.get("esourceDescription") or "").strip(),
            "org": (e.get("agencyName") or "").strip(),
            "gov_type": e.get("governmentType") or "",
            "close_date": e.get("closingDateStr") or e.get("closingDate") or "",
            "status": e.get("status") or "Open",
            "link": f"{BASE_URL}eventDetails?eSourceNumber={num}&sourceSystemType={e.get('sourceId', '')}",
        })
    return results


def filter_keyword(rows, keyword):
    pattern = re.compile(r"\b" + re.escape(keyword) + r"\b", re.IGNORECASE)
    return [r for r in rows if pattern.search(r["title"]) or pattern.search(r["description"])]
