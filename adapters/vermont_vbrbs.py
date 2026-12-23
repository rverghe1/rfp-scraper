"""Adapter for the Vermont Business Registry and Bid System
(vermontbusinessregistry.com) - where Vermont state agencies AND towns,
cities, school districts and other local bodies post their bids (Burlington,
Randolph, Barre Town, ...). Public, no login.

"All Open Bids" (BidSearch.aspx?type=1) lists every open bid, 50 per page,
paged by an ASP.NET postback (gvResults Page$N), so this drives it with
Playwright and clicks through the pages. Each entry gives title, authoring
entity and close date; callers filter titles by keyword locally.
"""
import re

BASE_URL = "https://www.vermontbusinessregistry.com"
LIST_URL = f"{BASE_URL}/BidSearch.aspx?type=1"

_ROWS_JS = """() => [...document.querySelectorAll("a[href*='BidPreview.aspx?BidID=']")].map(a => {
    const block = a.closest('table');
    const org = block ? block.querySelector('#lblOrganization') : null;
    const close = block ? block.querySelector('#lblCloseDate') : null;
    const m = a.getAttribute('href').match(/BidID=(\\d+)/);
    return {id: m ? m[1] : '', title: a.innerText.trim(),
            org: org ? org.innerText.trim() : '', close: close ? close.innerText.trim() : ''};
})"""


def fetch_all_open(page):
    resp = page.goto(LIST_URL, timeout=60000, wait_until="domcontentloaded")
    if resp is not None and resp.status >= 400:
        raise RuntimeError(f"{LIST_URL} returned HTTP {resp.status}")
    rows, seen = [], set()
    for page_no in range(2, 30):
        for r in page.evaluate(_ROWS_JS):
            if r["id"] and r["id"] not in seen:
                seen.add(r["id"])
                rows.append(r)
        nxt = page.query_selector(f"a[href*=\"Page${page_no}'\"]")
        if nxt is None:
            break
        nxt.click()
        page.wait_for_load_state("domcontentloaded")
        page.wait_for_timeout(2000)
    return [{
        "ref": r["id"],
        "title": " ".join(r["title"].split()),
        "org": r["org"],
        "close_date": r["close"],
        "status": "Open",
        "link": f"{BASE_URL}/BidPreview.aspx?BidID={r['id']}",
    } for r in rows]


def filter_keyword(rows, keyword):
    pattern = re.compile(r"\b" + re.escape(keyword) + r"\b", re.IGNORECASE)
    return [r for r in rows if pattern.search(r["title"])]
