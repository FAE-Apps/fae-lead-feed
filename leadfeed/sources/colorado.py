"""Colorado Secretary of State, 'Business Entities in Colorado' (data.colorado.gov, 4ykn-tg5h).
Updated daily. Public domain."""
from ..schema import Lead
from .socrata import query, day_range

DOMAIN, DATASET = "data.colorado.gov", "4ykn-tg5h"


def parse(rec: dict) -> Lead:
    agent = rec.get("agentorganizationname") or " ".join(
        x for x in (rec.get("agentfirstname"), rec.get("agentmiddlename"), rec.get("agentlastname")) if x)
    etype = rec.get("entitytype", "")
    eid = rec.get("entityid", "")
    return Lead(
        state="CO",
        entity_id=eid,
        business_name=rec.get("entityname", ""),
        entity_type=etype,
        formed_date=(rec.get("entityformdate") or "")[:10],
        is_foreign=etype.upper().startswith("F"),
        street=rec.get("principaladdress1", ""),
        city=rec.get("principalcity", ""),
        addr_state=rec.get("principalstate", ""),
        zip=rec.get("principalzipcode", ""),
        # Colorado lists a person as agent for most small businesses: usually the owner.
        owner_name="" if rec.get("agentorganizationname") else agent,
        registered_agent=agent,
        source_url=f"https://www.sos.state.co.us/biz/BusinessEntityDetail.do?entityId={eid}",
    ).finalize()


def fetch(day: str) -> list[Lead]:
    start, end = day_range(day)
    rows = query(DOMAIN, DATASET,
                 where=f"entityformdate between '{start}' and '{end}'",
                 order="entityid")
    return [parse(r) for r in rows]
