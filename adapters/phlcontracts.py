"""Adapter for PHLContracts (phlcontracts.phila.gov) - the City of
Philadelphia's procurement portal. Same Periscope BSO platform as Nevada
ePro, with the same column layout (Status at cells[9], "Alternate Id" at
cells[10]), so this is a thin wrapper around adapters/ivalua.py. Public
search, no login. Results include years of awarded bids ("Bid to PO"), so
run_phlcontracts() drops anything whose opening date has passed.
"""
from adapters import ivalua

BASE_URL = "https://www.phlcontracts.phila.gov"


def search(page, keyword):
    return ivalua.search(page, BASE_URL, keyword, status_col=9)
