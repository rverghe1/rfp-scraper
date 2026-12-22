"""Adapter for the Kansas eSupplier public bid list (supplier.sok.ks.gov) -
the State of Kansas's PeopleSoft supplier portal. Public, no login. State
agencies only (Kansas county/local bids come in through BidNet Kansas).

The page lists every open bid event in one grid (around 50 at a time), with
event name, business unit (agency), event ID and start/end dates. There's
no description column and the portal's keyword search is a site-wide menu
search, not a bid search, so this reads the whole grid and filters titles
by keyword locally (same pattern as adapters/webs_wa.py).

Event detail opens through a PeopleSoft postback, not a link, but each
event's detail page offers a "Share Bid Event" deep link keyed only on the
event ID - that's what's built here, so detail pages are never fetched.
"""
import re

LIST_URL = ("https://supplier.sok.ks.gov/psc/sokfsprdsup/SUPPLIER/ERP/c/"
            "SCP_PUBLIC_MENU_FL.SCP_PUB_BID_CMP_FL.GBL")
DETAIL_URL = ("https://supplier.sok.ks.gov/psc/sokfsprdsup/SUPPLIER/ERP/c/"
              "KS_FSCM_APP_PK.KS_SCP_PUB_BIDLST.GBL?Page=KS_SCP_PUB_BIDLST&Action=&&AUC_ID={}")

# Grid cells carry stable PeopleSoft field IDs per row index ($0, $1, ...).
_ROWS_JS = """() => [...document.querySelectorAll("tr[id^='SCP_PUB_AUC_VW$']")].map(tr => {
    const v = sel => { const e = tr.querySelector(`[id^='${sel}$']`); return e ? e.innerText.trim() : ''; };
    return {
        title: v('SCP_PUB_AUC_VW_AUC_NAME'),
        org: v('BUS_UNIT_AUC_VW_DESCR'),
        ref: v('SCP_PUB_AUC_VW_AUC_ID'),
        start_date: v('SCP_COSP_WK_FL_SCP_STRT_DATE_CHAR'),
        close_date: v('SCP_COSP_WK_FL_SCP_END_DATE_CHAR'),
    };
})"""


def fetch_all_open(page):
    page.goto(LIST_URL, timeout=60000)
    page.wait_for_selector("tr[id^='SCP_PUB_AUC_VW$']", timeout=30000)
    results = []
    for r in page.evaluate(_ROWS_JS):
        if not r["ref"]:
            continue
        r["status"] = "Open"
        r["link"] = DETAIL_URL.format(r["ref"])
        results.append(r)
    return results


def filter_keyword(rows, keyword):
    pattern = re.compile(r"\b" + re.escape(keyword) + r"\b", re.IGNORECASE)
    return [r for r in rows if pattern.search(r["title"])]
