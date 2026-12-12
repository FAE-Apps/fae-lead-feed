# FAE Daily New-Business Lead Feed

Every morning this pulls the businesses registered the day before in Florida,
Colorado and Connecticut from official state open data, cleans them into one
format, tags each with a niche, and writes CSVs.

## Sources

| State | Source | Cadence | Notable fields |
|---|---|---|---|
| FL | Sunbiz daily corporate file (state SFTP, public login posted by the state) | Work days | Officer name, registered agent, address |
| CO | data.colorado.gov `4ykn-tg5h` (public domain) | Daily | Principal address, registered agent |
| CT | data.ct.gov `n7gp-d28j` | Daily | Business email, NAICS code |

Not included yet: NY (filings dataset has no business names; needs a join),
OR (monthly only), PA (no registration date in open data), GA/TX/WA (paid).

## Output columns

`state, entity_id, business_name, entity_type, formed_date, is_foreign, street,
city, addr_state, zip, email, naics_code, naics_description, owner_name,
registered_agent, uses_agent_service, niche, source_url`

`niche` is one of: Contractors & Trades, Restaurants & Food, Beauty & Wellness,
Health & Medical, Fitness, Cleaning & Home Services, Auto, Trucking & Logistics,
Real Estate, Professional Services, Retail & E-commerce, Tech & Software,
Holding / Investment, Other.

## Run

```
pip install -r requirements.txt
python -m leadfeed.main --date 2026-12-11 --states FL,CO,CT
python -m pytest -q
```

The GitHub Action `Daily lead pull` runs at about 6:23 AM Eastern and can be
run by hand from the Actions tab with a specific date.

## Next

- Enrichment: website found / "no website yet", phone, Google Business Profile found
- Delivery: email each subscriber their filtered CSV / Google Sheet
- NY via join of the filings and name datasets
