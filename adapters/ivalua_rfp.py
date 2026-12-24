"""Shared adapter for the real Ivalua buyer platform's public RFx list
(`page.aspx/en/rfp/request_browse_public`) - used by Arizona's APP
(app.az.gov) and San Diego County's BuyNet (sdbuynet.sandiegocounty.gov).
Not the same thing as adapters/ivalua.py, which despite its name is the
Periscope BSO platform (COMMBUYS, NJSTART, ...).

The page is public, no login. Its keyword box is a form postback, so this
drives it with Playwright: set the Status filter to Open (data-value
"val"), fill "Keywords", click Search, read the grid. The search otherwise
returns years of awarded/closed RFx and only the first 15 rows render.

Each customer configures its own grid, so columns are located by header
text rather than position (Arizona: Code / Label / Agency / Status / End;
San Diego: RFx # / RFx Name / RFx Status / RFx End Date, no agency), and
the Status filter control's id differs too (selStatusCode_1 vs
selRfxStatus).

Not usable for Alabama Buys or ND Buys (same platform): both answer with a
"Browser check" captcha page, so they are deliberately not scraped.
"""

_STATUS_CONTROLS = ("body_x_selStatusCode_1", "body_x_selRfxStatus")

_HEADER_KEYS = {
    "ref": ("Code", "RFx #"),
    "title": ("Label", "RFx Name"),
    "org": ("Agency",),
    "commodity": ("Commodity", "Commodities"),
    "status": ("Status", "RFx Status"),
    "close_date": ("End (", "RFx End Date"),
}


def _col(headers, names):
    for name in names:
        for i, h in enumerate(headers):
            if h == name or (name.endswith("(") and h.startswith(name)):
                return i
    return None


def search(page, base_url, keyword, default_org=""):
    resp = page.goto(f"{base_url}/page.aspx/en/rfp/request_browse_public",
                     timeout=60000, wait_until="domcontentloaded")
    if resp is not None and resp.status >= 400:
        raise RuntimeError(f"{base_url} returned HTTP {resp.status}")
    if "browser_check" in page.url:
        raise RuntimeError(f"{base_url} answered with a browser check - not scraping it")
    box = page.get_by_label("Keywords").first
    box.wait_for(timeout=30000)
    for ctl in _STATUS_CONTROLS:
        if page.query_selector(f"#{ctl}_search"):
            # force: on San Diego's page an empty ".text.default" div sits on
            # top of the combobox and intercepts a normal click.
            page.click(f"#{ctl}_search", force=True)
            page.wait_for_timeout(800)
            page.click(f"#{ctl}_MenuItem li[data-value='val']", force=True)
            page.wait_for_timeout(2500)
            break
    box.fill(keyword)
    page.get_by_role("button", name="Search").first.click()
    page.wait_for_timeout(5000)
    data = page.evaluate("""() => {
        const t = [...document.querySelectorAll('table')].find(t => t.querySelector('th') &&
            [...t.querySelectorAll('th')].some(h => /Status/.test(h.innerText)));
        if (!t) return {headers: [], rows: []};
        return {headers: [...t.querySelectorAll('th')].map(h => h.innerText.trim()),
                rows: [...t.querySelectorAll('tr')].filter(tr => tr.querySelectorAll('td').length >= 8)
                    .map(tr => ({cells: [...tr.querySelectorAll('td')].map(td => td.innerText.trim()),
                                 href: (tr.querySelector("a[href*='process_manage_extranet']") || {}).href || ''}))};
    }""")
    headers = data["headers"]
    if not headers and not data["rows"]:
        return []  # no matches: Ivalua renders no grid at all
    idx = {k: _col(headers, v) for k, v in _HEADER_KEYS.items()}
    if idx["title"] is None or idx["status"] is None:
        raise RuntimeError(f"{base_url}: RFx grid columns not recognised: {headers}")
    get = lambda c, k: c[idx[k]] if idx[k] is not None and idx[k] < len(c) else ""
    results = []
    for r in data["rows"]:
        c = r["cells"]
        if get(c, "status") != "Open" and get(c, "status") != "Open for Bidding":
            continue
        results.append({
            "ref": get(c, "ref"),
            "title": get(c, "title"),
            "commodity": get(c, "commodity"),
            "org": " ".join(get(c, "org").split("\n")[0].split()) or default_org,
            "status": "Open",
            "close_date": get(c, "close_date"),
            "link": r["href"] or f"{base_url}/page.aspx/en/rfp/request_browse_public",
        })
    return results
