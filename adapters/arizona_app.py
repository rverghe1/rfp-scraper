"""Adapter for the Arizona Procurement Portal (APP, app.az.gov) - Arizona's
statewide eProcurement system on the Ivalua platform. Public RFx list, no
login (the "Registration was denied" note in secrets.json is about vendor
registration, not about reading solicitations). Besides state agencies it
carries cities, counties and colleges on the state system (Mesa, Gilbert,
Coconino County, ...). Thin wrapper around adapters/ivalua_rfp.py."""
from adapters import ivalua_rfp

BASE_URL = "https://app.az.gov"


def search(page, keyword):
    return ivalua_rfp.search(page, BASE_URL, keyword)
