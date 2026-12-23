"""Adapter for New Mexico's Jaggaer public bid site
(CustomerOrg=StateOfNewMexico) - state agency solicitations posted through
the State Purchasing Division's eProcurement system. Public, no login. Thin
wrapper around adapters/jaggaer_public.py. New Mexico counties and cities
are not on it."""
from adapters import jaggaer_public

CUSTOMER_ORG = "StateOfNewMexico"


def fetch_all_open(page):
    return jaggaer_public.fetch_all_open(page, CUSTOMER_ORG)


filter_keyword = jaggaer_public.filter_keyword
