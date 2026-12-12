"""Daily run: pull one day's new filings from each state, clean, tag, write CSVs.

    python -m leadfeed.main                 # yesterday (US Eastern)
    python -m leadfeed.main --date 2026-12-11 --states FL,CO

Writes out/<date>/all_states.csv, one CSV per state, and summary.json.
A state that fails is logged and skipped so the others still ship.
"""
import argparse
import csv
import json
import sys
import traceback
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from . import niche
from .schema import CSV_COLUMNS, Lead
from .sources import SOURCES

MAX_AGE_DAYS = 30  # drop reinstatements / back-dated records


def yesterday_et() -> str:
    return (datetime.now(ZoneInfo("America/New_York")).date() - timedelta(days=1)).isoformat()


def clean(leads: list[Lead], day: str) -> list[Lead]:
    cutoff = (date.fromisoformat(day) - timedelta(days=MAX_AGE_DAYS)).isoformat()
    seen, out = set(), []
    for lead in leads:
        key = (lead.state, lead.entity_id or lead.business_name.lower())
        if key in seen:
            continue
        if lead.formed_date and lead.formed_date < cutoff:
            continue
        seen.add(key)
        lead.niche = niche.tag(lead.business_name, lead.naics_code)
        out.append(lead)
    return out


def write_csv(path: Path, leads: list[Lead]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        w.writeheader()
        for lead in leads:
            w.writerow(lead.row())


def run(day: str, states: list[str], out_root: Path) -> dict:
    out = out_root / day
    out.mkdir(parents=True, exist_ok=True)
    all_leads, summary = [], {"date": day, "states": {}, "errors": {}}
    for st in states:
        try:
            leads = clean(SOURCES[st].fetch(day), day)
        except Exception as e:  # keep going so one bad source doesn't block the feed
            traceback.print_exc()
            summary["errors"][st] = f"{type(e).__name__}: {e}"
            continue
        write_csv(out / f"{st}.csv", leads)
        all_leads.extend(leads)
        summary["states"][st] = {
            "count": len(leads),
            "with_email": sum(1 for x in leads if x.email),
            "niches": dict(Counter(x.niche for x in leads).most_common()),
        }
        print(f"{st}: {len(leads)} new businesses")
    write_csv(out / "all_states.csv", all_leads)
    summary["total"] = len(all_leads)
    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    return summary


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--date", default=yesterday_et())
    p.add_argument("--states", default=",".join(SOURCES))
    p.add_argument("--out", default="out")
    a = p.parse_args(argv)
    states = [s.strip().upper() for s in a.states.split(",") if s.strip()]
    summary = run(a.date, states, Path(a.out))
    print(json.dumps(summary, indent=2))
    # Fail the job only if every state failed, so a single outage still delivers.
    return 1 if summary["errors"] and not summary["states"] else 0


if __name__ == "__main__":
    sys.exit(main())
