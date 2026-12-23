"""Shared adapter for the real Ivalua buyer platform's public RFx list
(`page.aspx/en/rfp/request_browse_public`) - used by Arizona's APP
(app.az.gov). Not the same thing as adapters/ivalua.py, which despite its
name is the Periscope BSO platform (COMMBUYS, NJSTART, ...).

The page is public, no login. Its keyword box is a form postback, so this
drives it with Playwright: fill "Keywords", click Search, read the grid.
Grid columns (confirmed live 2026-12-23): [1] code, [2] label (title),
[3] publication begin, [4] commodity, [5] agency, [7] status, [11] end
(the response deadline). The search also returns old, awarded and
in-evaluation RFx going back years, and only the first 15 rows render,
so the Status filter is set to "Open for Bidding" (data-value "val") before
each search - Arizona had 26 open RFx in all on 2026-12-23. The status is
re-checked per row as well.

Not usable for Alabama Buys (alabamabuys.gov, same platform): it answers
with a "Browser check" page, so it is deliberately not scraped.
"""


def search(page, base_url, keyword):
    resp = page.goto(f"{base_url}/page.aspx/en/rfp/request_browse_public",
                     timeout=60000, wait_until="domcontentloaded")
    if resp is not None and resp.status >= 400:
        raise RuntimeError(f"{base_url} returned HTTP {resp.status}")
    box = page.get_by_label("Keywords").first
    box.wait_for(timeout=30000)
    page.click("#body_x_selStatusCode_1_search")
    page.wait_for_timeout(800)
    page.click("#body_x_selStatusCode_1_MenuItem li[data-value='val']")
    page.wait_for_timeout(2500)
    box.fill(keyword)
    page.get_by_role("button", name="Search").first.click()
    page.wait_for_timeout(5000)
    rows = page.evaluate("""() => [...document.querySelectorAll('table tr')]
        .filter(tr => tr.querySelectorAll('td').length >= 12)
        .map(tr => ({cells: [...tr.querySelectorAll('td')].map(td => td.innerText.trim()),
                     href: (tr.querySelector("a[href*='process_manage_extranet']") || {}).href || ''}))""")
    results = []
    for r in rows:
        c = r["cells"]
        if c[7] != "Open for Bidding":
            continue
        results.append({
            "ref": c[1],
            "title": c[2],
            "commodity": c[4],
            "org": " ".join(c[5].split("\n")[0].split()),
            "status": c[7],
            "close_date": c[11],
            "link": r["href"] or f"{base_url}/page.aspx/en/rfp/request_browse_public",
        })
    return results
