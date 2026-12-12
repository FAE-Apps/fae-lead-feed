"""Tag each lead with a niche buyers can filter on (contractors, restaurants, ...).

Uses the NAICS code when the state publishes one (Connecticut), otherwise
keywords in the business name. Order matters: first match wins.
"""
import re

# (niche, NAICS prefixes, name keywords)
NICHES = [
    ("Contractors & Trades", ("23",), (
        "construction", "contracting", "contractor", "builders", "building", "roofing",
        "plumbing", "electric", "hvac", "heating", "cooling", "remodel", "renovation",
        "painting", "concrete", "masonry", "flooring", "drywall", "carpentry",
        "fence", "paving", "excavat", "handyman", "home improvement", "pool", "solar",
        "pressure wash", "power wash", "gutter", "siding", "cabinet")),
    ("Restaurants & Food", ("722", "3118", "4452"), (
        "restaurant", "grill", "kitchen", "cafe", "café", "coffee", "bakery", "pizza",
        "taco", "bbq", "barbecue", "catering", "food truck", "eatery", "bistro",
        "diner", "sushi", "burger", "deli", "bar & grill", "brew")),
    ("Beauty & Wellness", ("8121",), (
        "salon", "beauty", "barber", "nails", "lash", "brow", "spa", "esthetic",
        "aesthetic", "hair", "massage", "wax", "tattoo", "skin")),
    ("Cleaning & Home Services", ("5617",), (
        "cleaning", "janitorial", "maid", "landscap", "lawn", "tree service",
        "pest", "junk", "moving", "movers", "hauling", "carpet", "window clean")),
    ("Health & Medical", ("62",), (
        "medical", "health", "clinic", "dental", "dentist", "therapy", "chiropractic",
        "wellness", "pharmacy", "home care", "homecare", "nursing", "pediatric",
        "physician", "counseling", "behavioral", "med spa")),
    ("Fitness", ("71394",), ("fitness", "gym", "yoga", "pilates", "crossfit", "training studio", "martial arts")),
    ("Auto", ("8111", "4411", "4413"), ("auto", "automotive", "motors", "car wash", "detailing", "collision", "tire", "towing", "mechanic")),
    ("Trucking & Logistics", ("484", "492", "493"), ("trucking", "transport", "logistics", "freight", "courier", "delivery", "dispatch", "hauling")),
    ("Real Estate", ("531",), ("realty", "real estate", "properties", "property", "homes", "realtor", "rentals", "housing")),
    ("Professional Services", ("5411", "5412", "5416", "5418", "5413"), (
        "consulting", "accounting", "tax", "bookkeeping", "law", "legal", "marketing",
        "agency", "media", "design", "studio", "engineering", "architect", "insurance")),
    ("Retail & E-commerce", ("44", "45"), ("boutique", "store", "shop", "retail", "apparel", "clothing", "goods", "market")),
    ("Education & Childcare", ("611", "6244"), ("learning", "academy", "tutoring", "school", "education", "daycare", "childcare", "preschool", "montessori")),
    ("Manufacturing & Print", ("31", "32", "33"), ("manufacturing", "fabrication", "printing", "print", "woodwork", "machine shop", "custom creations")),
    ("Tech & Software", ("5112", "5182", "5415", "5132"), ("tech", "technologies", "software", "digital", "data", "ai", "labs", "systems", "cloud", "app", "apps")),
]

HOLDING_HINTS = ("holdings", "investments", "capital", "ventures", "enterprises", "trust", "family", "equity", "partners", "asset")


def _match(word: str, text: str) -> bool:
    """Short words must match as whole words ('spa' not 'space');
    longer ones may be stems ('landscap' matches 'landscaping')."""
    word = word.strip()
    tail = r"\b" if len(word) < 5 else ""
    return re.search(rf"\b{re.escape(word)}{tail}", text) is not None


def tag(name: str, naics: str = "") -> str:
    naics = (naics or "").strip()
    if naics:
        for niche, prefixes, _ in NICHES:
            if naics.startswith(prefixes):
                return niche
    low = f" {(name or '').lower()} "
    for niche, _, words in NICHES:
        if any(_match(w, low) for w in words):
            return niche
    if any(re.search(rf"\b{h}\b", low) for h in HOLDING_HINTS):
        return "Holding / Investment"
    return "Other"
