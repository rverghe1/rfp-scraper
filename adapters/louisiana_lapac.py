"""Adapter for LaPAC (Louisiana Procurement and Contract Network,
wwwcfprd.doa.louisiana.gov/osp/lapac) - the Office of State Procurement's
public bid board. Covers state agencies, the university system and its
public medical centers, community/technical colleges, and some local
bodies that post through it (e.g. Jefferson Parish). Public, no login.

"Search For Open Bids" (srchopen.cfm) is a plain GET form; an empty
keyword returns every open solicitation (~60 on 2026-12-23) on one page,
so this pulls them all with requests (no browser) and callers filter by
keyword locally. Main rows have 5 cells - bid number, description
("<title> Original: <number> ..."), date issued, bid open date/time, help
code; addendum rows have 2 cells and are skipped.
"""
import html
import re

import requests

BASE_URL = "https://wwwcfprd.doa.louisiana.gov"
SEARCH_URL = (f"{BASE_URL}/osp/lapac/srchopen.cfm?deptno=all&catno=all&dateStart=&dateEnd="
              "&compareDate=O&keywords=&keywordsCheck=all")


def _text(fragment):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def fetch_all_open():
    resp = requests.get(SEARCH_URL, timeout=90, headers={"User-Agent": "Mozilla/5.0"})
    resp.raise_for_status()
    page = resp.text
    start = page.find(">Bid Number<")
    if start < 0:
        if "No bids were found" in page:
            return []
        raise RuntimeError("LaPAC results table not found - page layout may have changed")
    results = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", page[start:], re.S):
        cells = re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)
        if len(cells) < 5:
            continue
        ref = _text(cells[0])
        desc = _text(cells[1])
        title = desc.split(" Original:")[0].strip()
        hrefs = [h for h in re.findall(r'href="([^"]+)"', tr) if h.startswith("/osp/")]
        results.append({
            "ref": ref,
            "title": title,
            "description": desc,
            "issued": _text(cells[2]),
            # "02/15/2027 4:00:00 PM CT" -> drop the zone for dateutil
            "close_date": re.sub(r"\s+C[SD]?T$", "", _text(cells[3])),
            "help": _text(cells[4]),
            "status": "Open",
            "link": BASE_URL + hrefs[0] if hrefs else SEARCH_URL,
        })
    return results


def filter_keyword(rows, keyword):
    pattern = re.compile(r"\b" + re.escape(keyword) + r"\b", re.IGNORECASE)
    return [r for r in rows if pattern.search(r["title"])]
