"""Florida Division of Corporations (Sunbiz) daily corporate filings file.

Published each work day over SFTP as doc/cor/YYYYMMDDc.txt, fixed-width.
The state posts the read-only login on its own data-downloads page.
Layout: https://dos.fl.gov/sunbiz/other-services/data-downloads/corporate-data-file/file-structure/
"""
import io
import os

from ..schema import Lead

HOST = os.environ.get("FL_SFTP_HOST", "sftp.floridados.gov")
USER = os.environ.get("FL_SFTP_USER", "Public")
PASSWORD = os.environ.get("FL_SFTP_PASSWORD", "PubAccess1845!")  # published by the state

# (name, start (1-based), length) from the state's file-structure table
FIELDS = [
    ("number", 1, 12), ("name", 13, 192), ("status", 205, 1), ("filing_type", 206, 15),
    ("addr1", 221, 42), ("addr2", 263, 42), ("city", 305, 28), ("state", 333, 2),
    ("zip", 335, 10), ("country", 345, 2),
    ("file_date", 473, 8), ("fei", 481, 14),
    ("agent_name", 545, 42), ("agent_type", 587, 1),
    ("off1_title", 669, 4), ("off1_type", 673, 1), ("off1_name", 674, 42),
]
FILING_TYPES = {
    "DOMP": "FL Profit Corp", "DOMNP": "FL Non-Profit Corp", "FLAL": "FL LLC",
    "FORP": "Foreign Profit Corp", "FORNP": "Foreign Non-Profit Corp", "FORL": "Foreign LLC",
    "DOMLP": "FL Limited Partnership", "FORLP": "Foreign Limited Partnership",
    "NPREG": "Non-Profit Registration", "TRUST": "Trust",
}


def cut(line: str) -> dict:
    return {k: line[s - 1:s - 1 + n].strip() for k, s, n in FIELDS}


def fl_date(mmddyyyy: str) -> str:
    d = mmddyyyy.strip()
    return f"{d[4:8]}-{d[0:2]}-{d[2:4]}" if len(d) == 8 and d.isdigit() else ""


def clean_person(name: str) -> str:
    # Officer names are "LAST FIRST M" with no comma; keep as published, tidy spacing.
    return " ".join(name.split())


def parse(line: str) -> Lead | None:
    if len(line.rstrip("\r\n")) < 700:
        return None
    r = cut(line)
    if not r["number"] or not r["name"]:
        return None
    ftype = r["filing_type"].upper()
    return Lead(
        state="FL",
        entity_id=r["number"],
        business_name=r["name"],
        entity_type=FILING_TYPES.get(ftype, ftype),
        formed_date=fl_date(r["file_date"]),
        is_foreign=ftype.startswith("FOR"),
        street=" ".join(x for x in (r["addr1"], r["addr2"]) if x),
        city=r["city"],
        addr_state=r["state"],
        zip=r["zip"],
        owner_name=clean_person(r["off1_name"]),
        registered_agent=r["agent_name"],
        source_url=("https://search.sunbiz.org/Inquiry/CorporationSearch/SearchResults"
                    f"?inquiryType=DocumentNumber&searchTerm={r['number']}"),
        extra={"status": r["status"], "officer_title": r["off1_title"]},
    ).finalize()


def parse_file(text: str) -> list[Lead]:
    leads = []
    for line in text.splitlines():
        lead = parse(line)
        if lead and lead.extra.get("status", "A") in ("A", ""):
            leads.append(lead)
    return leads


def download(day: str) -> str | None:
    import paramiko  # only needed in the scheduled job

    fname = f"doc/cor/{day.replace('-', '')}c.txt"
    transport = paramiko.Transport((HOST, 22))
    try:
        transport.connect(username=USER, password=PASSWORD)
        sftp = paramiko.SFTPClient.from_transport(transport)
        buf = io.BytesIO()
        try:
            sftp.getfo(fname, buf)
        except FileNotFoundError:
            return None  # weekends / holidays: the state posts no file
        return buf.getvalue().decode("latin-1")
    finally:
        transport.close()


def fetch(day: str) -> list[Lead]:
    text = download(day)
    return parse_file(text) if text else []
