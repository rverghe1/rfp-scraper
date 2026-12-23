"""Adapter for Montana's eMACS (Montana Acquisition & Contracting System) -
the state's Jaggaer public bid site, covering every state agency and the
Montana University System. Public, no login. Thin wrapper around
adapters/jaggaer_public.py. Montana counties and cities come in through
BidNet Montana instead."""
from adapters import jaggaer_public

CUSTOMER_ORG = "StateOfMontana"


def fetch_all_open(page):
    return jaggaer_public.fetch_all_open(page, CUSTOMER_ORG)


filter_keyword = jaggaer_public.filter_keyword
