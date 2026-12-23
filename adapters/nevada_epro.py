"""Adapter for Nevada ePro (nevadaepro.com) - Nevada's statewide
procurement system, run by the State Purchasing Division. Same Periscope
BSO platform as COMMBUYS/OregonBuys (public advancedSearchBid.xhtml, no
login), so this is a thin wrapper around adapters/ivalua.py. Besides state
agencies it carries local governments that use the state system (e.g.
City of North Las Vegas).

One column difference: Nevada's results table has Status at cells[9] and
"Alternate Id" at cells[10]. The search also returns closed bids going back
years, so run_nevada_epro() drops anything whose opening date has passed
before classification.
"""
from adapters import ivalua

BASE_URL = "https://nevadaepro.com"


def search(page, keyword):
    return ivalua.search(page, BASE_URL, keyword, status_col=9)
