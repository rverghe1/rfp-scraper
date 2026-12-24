"""Adapter for the Idaho Division of Purchasing's "Open & Future
Solicitations" table (purchasing.idaho.gov/open-and-future-solicitations/).
The page's table loads from a public JSON endpoint
(/wp-json/wm4/v1/procurement-report, refreshed daily from the Division's
Asana) - no login, no browser.

It lists solicitations the Division manages for state agencies (including
Idaho Veterans Services, which runs the state veterans homes), often weeks
or months BEFORE they open for bids in IPRO/Luma - so it doubles as an
early warning. Agency-run procurements are not on it, and the IPRO
supplier portal itself needs registration, so it isn't scraped.

Each project's description carries "(Anticipated) Close Date: mm/dd/yyyy";
that is used as the deadline, falling back to the project due date.
Completed projects, and PA/PADD rows (informational price agreements, no
bids accepted), are skipped.
"""
import re

import requests

REPORT_URL = "https://purchasing.idaho.gov/wp-json/wm4/v1/procurement-report"
PAGE_URL = "https://purchasing.idaho.gov/open-and-future-solicitations/"
_CLOSE_RE = re.compile(r"Close Date:\s*([0-9]{1,2}/[0-9]{1,2}/[0-9]{4}|[A-Z][a-z]+ \d{1,2}, \d{4})")


def fetch_all_open():
    resp = requests.get(REPORT_URL, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    results = []
    for p in resp.json().get("data") or []:
        name = " ".join((p.get("name") or "").split())
        if (p.get("status") or "").lower() == "completed" or re.match(r"PA(DD)?\b", name):
            continue
        desc = " ".join((p.get("project_description") or "").replace("\xa0", " ").split())
        m = _CLOSE_RE.search(desc)
        due = p.get("project_due_date") or ""
        ref = name.split(" - ")[0].strip()
        if not re.search(r"\d", ref):  # unnumbered yet, e.g. "RFP # - Claims, ..."
            ref = name
        results.append({
            "ref": ref,
            "title": name.split(" - ", 1)[1].strip() if " - " in name else name,
            "description": desc,
            "org": (p.get("agency") or "").strip(),
            "close_date": m.group(1) if m else due,
            "status": "Anticipated" if "Anticipated Post Date" in desc else "Open",
            "link": PAGE_URL,
        })
    return results


def filter_keyword(rows, keyword):
    pattern = re.compile(r"\b" + re.escape(keyword) + r"\b", re.IGNORECASE)
    return [r for r in rows if pattern.search(r["title"]) or pattern.search(r["description"])]
