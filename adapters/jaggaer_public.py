"""Shared adapter for Jaggaer (formerly SciQuest) public sourcing sites -
bids.sciquest.com/apps/Router/PublicEvent?CustomerOrg=<org>. Used for
Montana's eMACS (CustomerOrg=StateOfMontana) and New Mexico
(StateOfNewMexico); any other public customer org on the same router has
identical markup. (StateOfOklahoma exists but listed no events on
2026-12-23, so it isn't wired in.)

Public, no login. The "Open for Bid" tab is server-rendered at 20 rows a
page; this pages through with "Next page" and reads every open event, each with
title, short description, open/close dates, type and number. There are
only a few dozen open at a time, so callers filter title + description by
keyword locally (same pattern as adapters/iowa_bids.py).

The per-event "Details" links carry a session AuthToken that expires, so
rows link to the public list instead, with the event number in notes.
"""
import re

ROUTER = "https://bids.sciquest.com/apps/Router/PublicEvent"


_ROWS_JS = """() => [...document.querySelectorAll('tr')]
    .filter(tr => tr.querySelector('span.status-badge') && tr.querySelector('a.btn-link-header'))
    .map(tr => {
        const f = {};
        tr.querySelectorAll('.table-row-layout').forEach(row => {
            const n = row.querySelector('.data-row-name'), c = row.querySelector('.data-row-content');
            if (n && c) f[n.innerText.trim().toUpperCase()] = c.innerText.trim();
        });
        const a = tr.querySelector('a.btn-link-header');
        const d = a.closest('td').querySelector('.label-mini');
        return {status: tr.querySelector('span.status-badge').innerText.trim(),
                title: a.innerText.trim(), description: d ? d.innerText.trim() : '',
                open: f.OPEN || '', close: f.CLOSE || '', type: f.TYPE || '',
                number: f.NUMBER || ''};
    })"""


def fetch_all_open(page, customer_org):
    url = f"{ROUTER}?CustomerOrg={customer_org}"
    resp = page.goto(url, timeout=60000, wait_until="domcontentloaded")
    if resp is not None and resp.status >= 400:
        raise RuntimeError(f"{url} returned HTTP {resp.status}")
    page.wait_for_function(
        "() => document.querySelector('span.status-badge') || /No Events/.test(document.body.innerText)",
        timeout=45000)
    if page.query_selector("span.status-badge") is None:
        return []  # "No Events have upcoming key dates"
    rows, seen = [], set()
    for _ in range(20):  # 20 rows a page; a few dozen open events in all
        for r in page.evaluate(_ROWS_JS):
            key = (r["number"], r["title"])
            if key not in seen:
                seen.add(key)
                rows.append(r)
        nxt = page.query_selector("button[aria-label='Next page']:not([disabled])")
        if nxt is None or not re.search(r"Page \d+ of (\d+)", page.inner_text("body")):
            break
        m = re.search(r"Page (\d+) of (\d+)", page.inner_text("body"))
        if m and m.group(1) == m.group(2):
            break
        nxt.click()
        page.wait_for_load_state("domcontentloaded")
        page.wait_for_timeout(2500)
    results = []
    for r in rows:
        if r["status"].lower() != "open":
            continue
        results.append({
            "ref": r["number"] or r["title"],
            "title": r["title"],
            "description": " ".join(r["description"].split()),
            # "2/3/2027, 2:00 PM MST" -> drop the zone so dateutil doesn't warn
            "close_date": re.sub(r"\s+[A-Z]{2,4}$", "", r["close"].replace(",", "")),
            "type": r["type"],
            "status": "Open",
            "link": url,
        })
    return results


def filter_keyword(rows, keyword):
    pattern = re.compile(r"\b" + re.escape(keyword) + r"\b", re.IGNORECASE)
    return [r for r in rows if pattern.search(r["title"]) or pattern.search(r["description"])]
