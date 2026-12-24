"""Adapter for San Diego County BuyNet (sdbuynet.sandiegocounty.gov) - the
County of San Diego's solicitations, including Health and Human Services
Agency and detention-facility medical/dental contracts. Ivalua platform,
public RFx list, no login. Thin wrapper around adapters/ivalua_rfp.py."""
from adapters import ivalua_rfp

BASE_URL = "https://sdbuynet.sandiegocounty.gov"


def search(page, keyword):
    return ivalua_rfp.search(page, BASE_URL, keyword, default_org="County of San Diego")
