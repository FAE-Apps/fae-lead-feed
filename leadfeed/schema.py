"""One row format for every state, so subscribers get the same columns everywhere."""
from dataclasses import dataclass, field, asdict, fields

COMMERCIAL_AGENT_HINTS = (
    "registered agent", "northwest", "legalzoom", "incfile", "zenbusiness",
    "corporation service", "ct corporation", "c t corporation", "cogency",
    "united states corporation agents", "sunbiz", "national registered",
    "bizfilings", "harbor compliance", "rocket", "swyft", "inc authority",
)


@dataclass
class Lead:
    state: str
    entity_id: str
    business_name: str
    entity_type: str = ""
    formed_date: str = ""          # YYYY-MM-DD
    is_foreign: bool = False       # registered elsewhere, newly registered here
    street: str = ""
    city: str = ""
    addr_state: str = ""
    zip: str = ""
    email: str = ""
    email_status: str = ""         # valid | risky | invalid | "" (see emailcheck.py)
    email_note: str = ""
    naics_code: str = ""
    naics_description: str = ""
    owner_name: str = ""           # first officer / principal where published
    registered_agent: str = ""
    uses_agent_service: bool = False
    niche: str = ""                # filled in by niche.tag()
    source_url: str = ""
    extra: dict = field(default_factory=dict, repr=False)

    def finalize(self) -> "Lead":
        for f in ("business_name", "street", "city", "owner_name", "registered_agent"):
            setattr(self, f, " ".join(str(getattr(self, f) or "").split()))
        self.zip = (self.zip or "").strip()[:5]
        self.email = (self.email or "").strip().lower()
        agent = self.registered_agent.lower()
        self.uses_agent_service = any(h in agent for h in COMMERCIAL_AGENT_HINTS)
        return self

    def row(self) -> dict:
        d = asdict(self)
        d.pop("extra")
        return d


CSV_COLUMNS = [f.name for f in fields(Lead) if f.name != "extra"]
