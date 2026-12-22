"""Adapter for the Wisconsin Bidder Portal (esupplier.wi.gov) - PeopleSoft-based,
statewide, and fully public (no login needed to search solicitations).

The search page is opened directly (SEARCH_URL), and results are extracted via the anchor
elements PeopleSoft renders per row (id="BID_REF$N"), walking up to the row's
<tr> for the rest of the cell values - much more robust than guessing which
of a dozen nested PeopleSoft grid <table> elements is "the" results table.
"""

BASE_URL = "https://esupplier.wi.gov"

_EXTRACT_JS = """
() => {
  const anchors = Array.from(document.querySelectorAll("a[id^='BID_REF']"));
  return anchors.map(a => {
    const tr = a.closest('tr');
    const cells = tr ? Array.from(tr.querySelectorAll('td')).map(td => td.innerText.trim()) : [];
    return {ref: a.innerText.trim(), cells: cells};
  });
}
"""


SEARCH_URL = f"{BASE_URL}/psc/esupplier/SUPPLIER/ERP/c/WI_SS_BIDDER_FLU.WI_SS_BDR_BIDS_FLU.GBL"
_KEYWORD_INPUT = "#WI_SS_BIDR_SRCH_WI_SS_SRCH_KEYWORD"


def _search_frame(page):
    """The frame holding the search form. Opened directly now: the landing
    page no longer has the "Wisconsin Bidder Portal" tile (found 2026-12-22), and
    the search page renders at top level rather than in frames[1]."""
    for fr in page.frames:
        if fr.query_selector(_KEYWORD_INPUT):
            return fr
    raise RuntimeError("wisconsin: search form not found on the solicitations page")


def search(page, keyword):
    page.goto(SEARCH_URL, timeout=60000)
    page.wait_for_selector(_KEYWORD_INPUT, timeout=30000)
    fr = _search_frame(page)
    fr.fill(_KEYWORD_INPUT, keyword)
    fr.click("#WI_SS_BIDR_SRCH_SEARCH")
    page.wait_for_timeout(4000)
    fr2 = _search_frame(page)

    raw = fr2.evaluate(_EXTRACT_JS)
    results = []
    for r in raw:
        cells = r["cells"]
        if len(cells) < 7:
            continue
        results.append({
            "event_number": cells[0],
            "ref": cells[1],
            "type": cells[2],
            "title": cells[3],
            "org": cells[4],
            "status": cells[5],
            "close_date": " ".join(cells[6].split()),
            # PeopleSoft renders row actions as postback JS, not a stable
            # deep link - the search page itself is the closest usable URL.
            "link": SEARCH_URL,
        })
    return results
