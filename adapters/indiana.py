"""Adapter for the Indiana IDOA Current Business Opportunities page
(secure.in.gov/idoa/procurement) - statewide, fully public, no login needed.

Indiana has no dedicated vendor-portal credential in Mike's docx (only a
CAI MSP shift-management registration, which isn't an RFP board) - this
public listing is the real source for Indiana state solicitations.
"""

import re

BASE_URL = "https://secure.in.gov/idoa/procurement/current-business-opportunities"


def fetch_all(page):
    """Every row of the events table. The page used to wrap it in a
    DataTables grid with its own search box (input[aria-controls=
    "events-table"]); that box is gone (found 2026-12-22), and with it this
    adapter's only way in, so it returned nothing for months. The table is
    a short static list (~45 rows), so read it all and filter locally."""
    page.goto(BASE_URL, timeout=60000, wait_until="domcontentloaded")
    page.wait_for_selector("#events-table tbody tr", timeout=45000)

    results = []
    for r in page.query_selector_all("#events-table tbody tr"):
        cells = [c.inner_text().strip() for c in r.query_selector_all("td")]
        if len(cells) < 5 or "No matching records found" in cells[0]:
            continue
        title = cells[0].split("\n")[0].strip()
        doc_link = None
        for a in r.query_selector_all("a"):
            if "Bid Documents" in a.inner_text():
                doc_link = a.get_attribute("href")
                break
        results.append({
            "title": title,
            "org": cells[1],
            "ref": cells[2],
            "description": " ".join(cells[3].split()),
            "close_date": cells[4],
            "link": ("https://secure.in.gov" + doc_link) if doc_link and doc_link.startswith("/")
                    else (doc_link or BASE_URL),
        })
    return results


def search(page, keyword):
    pattern = re.compile(r"\b" + re.escape(keyword) + r"\b", re.IGNORECASE)
    return [r for r in fetch_all(page) if pattern.search(r["title"]) or pattern.search(r["description"])]
