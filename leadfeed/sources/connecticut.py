"""Connecticut Business Registry - Business Master (data.ct.gov, n7gp-d28j).
Updated daily. Publishes a business email and NAICS code for most new filings."""
import re

from ..schema import Lead
from .socrata import query, day_range

DOMAIN, DATASET = "data.ct.gov", "n7gp-d28j"
NAICS_RE = re.compile(r"^(.*?)\s*\((\d{2,6})\)\s*$")


def split_naics(value: str) -> tuple[str, str]:
    """'Residential Remodelers (236118)' -> ('236118', 'Residential Remodelers')."""
    value = (value or "").strip()
    m = NAICS_RE.match(value)
    if m:
        return m.group(2), m.group(1)
    return (value, "") if value.isdigit() else ("", value)


def parse(rec: dict) -> Lead:
    code, desc = split_naics(rec.get("naics_code", ""))
    acct = rec.get("accountnumber", "")
    citizenship = (rec.get("citizenship") or "").lower()
    return Lead(
        state="CT",
        entity_id=acct or rec.get("id", ""),
        business_name=rec.get("name", ""),
        entity_type=rec.get("business_type", ""),
        formed_date=(rec.get("date_registration") or "")[:10],
        is_foreign=citizenship.startswith("foreign"),
        street=rec.get("billingstreet", ""),
        city=rec.get("billingcity", ""),
        addr_state=rec.get("billingstate", ""),
        zip=rec.get("billingpostalcode", ""),
        email=rec.get("business_email_address", ""),
        naics_code=code,
        naics_description=desc,
        source_url="https://service.ct.gov/business/s/onlinebusinesssearch",
    ).finalize()


def fetch(day: str) -> list[Lead]:
    start, end = day_range(day)
    rows = query(DOMAIN, DATASET,
                 where=f"date_registration between '{start}' and '{end}'",
                 order="id")
    return [parse(r) for r in rows]
