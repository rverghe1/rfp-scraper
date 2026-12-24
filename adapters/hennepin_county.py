"""Adapter for the Hennepin County (MN) Supplier Portal's public
"Contracting opportunities" list (supplier.hennepin.us) - every county
solicitation open to the public, including Human Services and Public
Health RFPs. Public, no login needed to view.

Same PeopleSoft Strategic Sourcing component as Kansas eSupplier
(SCP_PUBLIC_MENU_FL.SCP_PUB_BID_CMP_FL), with the same row field ids, so
this reuses adapters/kansas_esupplier.py's row reader. Hennepin has no
public per-event deep link, so rows link to the list. Callers filter
titles by keyword locally.
"""
import re

from adapters import kansas_esupplier

LIST_URL = ("https://supplier.hennepin.us/psc/fprd/SUPPLIER/ERP/c/"
            "SCP_PUBLIC_MENU_FL.SCP_PUB_BID_CMP_FL.GBL")


def fetch_all_open(page):
    page.goto(LIST_URL, timeout=60000, wait_until="domcontentloaded")
    page.wait_for_selector("tr[id^='SCP_PUB_AUC_VW$']", timeout=45000)
    results = []
    for r in page.evaluate(kansas_esupplier._ROWS_JS):
        if not r["ref"]:
            continue
        r["org"] = r["org"] or "Hennepin County"
        r["close_date"] = re.sub(r"\s+C[SD]T$", "", r["close_date"])
        r["status"] = "Open"
        r["link"] = LIST_URL
        results.append(r)
    return results


filter_keyword = kansas_esupplier.filter_keyword
