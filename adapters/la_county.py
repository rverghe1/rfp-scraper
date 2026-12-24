"""Adapter for Los Angeles County solicitations (camisvr.co.la.ca.us/LACoBids)
- every LA County department's open bids, including Health Services (the
county hospital system), Public Health and Mental Health. Public, no login.

The Open Bid List page offers a "Download Open Solicitations" CSV
(/LACoBids/Download/Rpt_Listing/OpenBidList.csv) with every open
solicitation - URL, number, title, department, description, commodity,
open and closing dates - so this fetches that with requests (no browser)
and callers filter by keyword locally. 217 open on 2026-12-24.
"""
import csv
import io
import re

import requests

CSV_URL = "https://camisvr.co.la.ca.us/LACoBids/Download/Rpt_Listing/OpenBidList.csv"


def fetch_all_open():
    resp = requests.get(CSV_URL, timeout=90, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    text = resp.content.decode("utf-8-sig", errors="replace")
    if not text.startswith("Bid URL"):
        raise RuntimeError("LA County CSV did not come back as expected - download URL may have changed")
    results = []
    for r in csv.DictReader(io.StringIO(text)):
        results.append({
            "ref": (r.get("Bid Number") or "").strip(),
            "title": " ".join((r.get("Bid Title") or "").split()),
            "description": " ".join(((r.get("Bid Description") or "") + " " +
                                     (r.get("Commodity Description") or "")).split()),
            "org": (r.get("Department") or "").strip(),
            # "12/24/2026 12:00PM" -> add the space dateutil prefers
            "close_date": re.sub(r"(\d)(AM|PM)$", r"\1 \2", (r.get("Closing Date") or "").strip()),
            "status": "Open",
            "link": (r.get("Bid URL") or "").strip(),
        })
    return results


def filter_keyword(rows, keyword):
    pattern = re.compile(r"\b" + re.escape(keyword) + r"\b", re.IGNORECASE)
    return [r for r in rows if pattern.search(r["title"]) or pattern.search(r["description"])]
