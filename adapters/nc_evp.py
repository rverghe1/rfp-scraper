"""Adapter for North Carolina's electronic Vendor Portal (eVP, evp.nc.gov) -
run by NC Division of Purchase & Contract. State agencies, universities and
community colleges post here, and so do many counties and cities (e.g.
"COUNTY OF UNION", "City of Raleigh"). Public, no login.

The Solicitations page is a Microsoft Power Pages entity list. Its grid loads
from POST /_services/entity-grid-data.json/<id>, which needs the page's
encrypted view config and an anti-forgery token, so this loads the page in a
browser, captures the grid request the page sends for its default "Open"
filter, and replays it with fetch() from inside the page with a bigger page
size. Only a couple hundred solicitations are open at a time and each has a
full description, so it pulls them all and filters title + description by
keyword locally (same pattern as adapters/gpr_ga.py).
"""
import json
import re

BASE_URL = "https://evp.nc.gov"
LIST_URL = f"{BASE_URL}/solicitations/"
DETAIL_URL = f"{BASE_URL}/solicitations/details/?id={{}}"
PAGE_SIZE = 250
MAX_PAGES = 20  # safety stop: ~200 open solicitations fit in one page

_FETCH_JS = """async ([url, body, token]) => {
    const r = await fetch(url, {
        method: 'POST', body: JSON.stringify(body),
        headers: {'Content-Type': 'application/json; charset=UTF-8',
                  '__RequestVerificationToken': token,
                  'X-Requested-With': 'XMLHttpRequest'},
    });
    if (!r.ok) throw new Error('grid request failed: ' + r.status);
    return await r.json();
}"""


def _attrs(record):
    return {a.get("Name"): a for a in record.get("Attributes") or []}


def _display(attrs, name):
    a = attrs.get(name) or {}
    v = a.get("DisplayValue")
    if v is None:
        v = a.get("Value")
    return " ".join(str(v or "").split())


def fetch_all_open(page):
    grid_reqs = []
    page.on("request", lambda r: grid_reqs.append(r) if "entity-grid-data" in r.url else None)
    page.goto(LIST_URL, wait_until="networkidle", timeout=90000)

    # The page first loads the unfiltered view, then re-requests with its
    # default filter (status = Open) in metaFilter. Use the filtered one.
    filtered = [r for r in grid_reqs if (json.loads(r.post_data or "{}").get("metaFilter"))]
    if not filtered:
        raise RuntimeError("nc_evp: the page never sent its Open-filtered grid request")
    req = filtered[-1]
    body = json.loads(req.post_data)
    token = req.headers.get("__requestverificationtoken", "")

    records = []
    for n in range(1, MAX_PAGES + 1):
        data = page.evaluate(_FETCH_JS, [req.url, {**body, "page": n, "pageSize": PAGE_SIZE}, token])
        records.extend(data.get("Records") or [])
        if not data.get("MoreRecords"):
            break

    results = []
    for rec in records:
        a = _attrs(rec)
        status = _display(a, "statuscode") or "Open"
        if status.lower() != "open":
            continue
        rec_id = rec.get("Id") or _display(a, "evp_solicitationid")
        results.append({
            "ref": _display(a, "evp_solicitationnbr") or rec_id,
            "title": _display(a, "evp_name"),
            "description": _display(a, "evp_description"),
            "org": _display(a, "owningbusinessunit"),
            # "Opening Date" is the bid opening, i.e. the response deadline.
            "close_date": _display(a, "evp_opendate"),
            "status": status,
            "link": DETAIL_URL.format(rec_id),
        })
    return results


def filter_keyword(rows, keyword):
    pattern = re.compile(r"\b" + re.escape(keyword) + r"\b", re.IGNORECASE)
    return [r for r in rows if pattern.search(r["title"]) or pattern.search(r["description"])]
