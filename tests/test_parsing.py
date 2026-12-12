from leadfeed import niche
from leadfeed.main import clean
from leadfeed.sources import colorado, connecticut, florida


def fl_line(**vals):
    buf = [" "] * 1440
    for name, start, length in florida.FIELDS:
        v = str(vals.get(name, ""))[:length].ljust(length)
        buf[start - 1:start - 1 + length] = list(v)
    return "".join(buf)


def test_florida_fixed_width():
    line = fl_line(number="L26000512345", name="SUNSHINE ROOFING LLC", status="A",
                   filing_type="FLAL", addr1="123 MAIN ST", city="TAMPA", state="FL",
                   zip="33602", file_date="12112026", agent_name="SMITH JOHN",
                   off1_title="MGR", off1_name="SMITH JOHN")
    leads = florida.parse_file(line + "\n")
    assert len(leads) == 1
    x = leads[0]
    assert (x.state, x.entity_id, x.formed_date) == ("FL", "L26000512345", "2026-12-11")
    assert x.entity_type == "FL LLC" and not x.is_foreign
    assert x.owner_name == "SMITH JOHN" and x.city == "TAMPA"


def test_florida_skips_inactive_and_short_lines():
    inactive = fl_line(number="P1", name="OLD CO", status="I", file_date="12112026")
    assert florida.parse_file(inactive + "\nshort line\n") == []


def test_colorado():
    rec = {"entityid": "20261234567", "entityname": "Orrin LLC", "entitytype": "DLLC",
           "entityformdate": "2026-12-12T00:00:00.000", "principalcity": "Denver",
           "principalzipcode": "80202-1111", "agentorganizationname": "Northwest Registered Agent LLC"}
    x = colorado.parse(rec)
    assert x.formed_date == "2026-12-12" and x.zip == "80202"
    assert x.uses_agent_service and x.owner_name == ""


def test_connecticut_naics_and_email():
    rec = {"accountnumber": "2901234", "name": "Maces Craft Remodeling LLC",
           "date_registration": "2026-12-11T00:00:00.000",
           "naics_code": "Residential Remodelers (236118)",
           "business_email_address": "Owner@Example.com", "citizenship": "Domestic"}
    x = connecticut.parse(rec)
    assert (x.naics_code, x.naics_description) == ("236118", "Residential Remodelers")
    assert x.email == "owner@example.com"
    assert niche.tag(x.business_name, x.naics_code) == "Contractors & Trades"


def test_niche_word_boundaries():
    assert niche.tag("Thai Spice LLC") != "Tech & Software"
    assert niche.tag("Space Coast Holdings LLC") == "Holding / Investment"
    assert niche.tag("Happy Paws Grooming") != "Tech & Software"
    assert niche.tag("Bella Hair Studio") == "Beauty & Wellness"
    assert niche.tag("Green Lawn Care LLC") == "Cleaning & Home Services"
    assert niche.tag("Love Jones LLC", "722410") == "Restaurants & Food"


def test_clean_dedupes_and_drops_old():
    a = colorado.parse({"entityid": "1", "entityname": "A", "entityformdate": "2026-12-11"})
    b = colorado.parse({"entityid": "1", "entityname": "A", "entityformdate": "2026-12-11"})
    old = colorado.parse({"entityid": "2", "entityname": "B", "entityformdate": "2020-01-01"})
    assert [x.entity_id for x in clean([a, b, old], "2026-12-11")] == ["1"]


def test_niche_fixes_from_live_sample():
    assert niche.tag("Antz commercial cleaning and residential home care LLC") == "Cleaning & Home Services"
    assert niche.tag("Excel Learning LLC", "611691") == "Education & Childcare"
    assert niche.tag("Bandana Custom Creations, LLC", "323113") == "Manufacturing & Print"
