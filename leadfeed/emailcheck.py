"""Free email validation. Nothing is ever sent to an address that isn't 'valid'.

Checks, cheapest first (no paid service, no mail sent):
  1. Syntax (email-validator library, RFC rules)
  2. Common domain typos (gmial.com, yaho.com ...)  -> risky
  3. Disposable / throwaway domains (open-source blocklist) -> invalid
  4. DNS: the domain must exist and accept mail (MX record).
       no such domain / null MX           -> invalid
       no MX but has an A record          -> risky
       lookup timed out                   -> risky (unknown)
  5. Role inboxes (info@, sales@ ...) stay valid but are noted.

We do not probe mailboxes over SMTP: GitHub runners block port 25, and
many servers accept-all or blacklist probers, so it is unreliable.

Statuses: valid | risky | invalid | "" (no email)
"""
from __future__ import annotations

import concurrent.futures as cf
import os

import requests

DISPOSABLE_URL = ("https://raw.githubusercontent.com/disposable-email-domains/"
                  "disposable-email-domains/main/disposable_email_blocklist.conf")

TYPO_DOMAINS = {
    "gmial.com": "gmail.com", "gmai.com": "gmail.com", "gamil.com": "gmail.com",
    "gmail.co": "gmail.com", "gmail.con": "gmail.com", "gmaill.com": "gmail.com",
    "gnail.com": "gmail.com", "gmal.com": "gmail.com", "gmail.cm": "gmail.com",
    "yaho.com": "yahoo.com", "yahooo.com": "yahoo.com", "yahoo.co": "yahoo.com",
    "yahoo.con": "yahoo.com", "hotmial.com": "hotmail.com", "hotmai.com": "hotmail.com",
    "hotmail.co": "hotmail.com", "outlok.com": "outlook.com", "outlook.co": "outlook.com",
    "iclod.com": "icloud.com", "icloud.co": "icloud.com", "aol.co": "aol.com",
    "comcast.com": "comcast.net", "msn.co": "msn.com",
}
ROLE_PREFIXES = {
    "info", "admin", "sales", "office", "contact", "support", "hello", "billing",
    "accounts", "accounting", "help", "team", "service", "mail", "inquiries",
    "noreply", "no-reply", "donotreply", "webmaster", "postmaster",
}
NO_REPLY = {"noreply", "no-reply", "donotreply", "do-not-reply"}
# Placeholder addresses people type into state forms
FAKE_LOCALS = {"none", "na", "n/a", "noemail", "nomail", "test", "abc", "xxx", "email", "unknown"}


def load_disposable() -> set[str]:
    path = os.environ.get("DISPOSABLE_LIST")
    try:
        text = open(path).read() if path else requests.get(DISPOSABLE_URL, timeout=30).text
        return {line.strip().lower() for line in text.splitlines()
                if line.strip() and not line.startswith("#")}
    except Exception:
        return set()  # list unavailable: skip this check rather than fail the run


def mx_lookup(domain: str) -> str:
    """'ok' | 'a_only' | 'nxdomain' | 'null_mx' | 'no_mail' | 'timeout'"""
    import dns.exception
    import dns.resolver

    r = dns.resolver.Resolver()
    r.lifetime = 6
    try:
        answers = r.resolve(domain, "MX")
        hosts = [str(a.exchange).rstrip(".") for a in answers]
        if hosts == [""] or hosts == ["."]:
            return "null_mx"
        return "ok"
    except dns.resolver.NXDOMAIN:
        return "nxdomain"
    except dns.resolver.NoAnswer:
        try:
            r.resolve(domain, "A")
            return "a_only"
        except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer, dns.resolver.NoNameservers):
            return "no_mail"
        except dns.exception.Timeout:
            return "timeout"
    except dns.resolver.NoNameservers:
        return "no_mail"
    except dns.exception.Timeout:
        return "timeout"


class EmailChecker:
    def __init__(self, resolver=mx_lookup, disposable: set[str] | None = None):
        self.resolver = resolver
        self.disposable = load_disposable() if disposable is None else disposable
        self._mx: dict[str, str] = {}

    def prefetch(self, emails, workers: int = 16) -> None:
        """Look up each distinct domain once, in parallel."""
        domains = {e.rsplit("@", 1)[-1].lower() for e in emails if e and "@" in e}
        domains -= self._mx.keys()
        with cf.ThreadPoolExecutor(workers) as pool:
            for d, res in zip(domains, pool.map(self.resolver, domains)):
                self._mx[d] = res

    def check(self, email: str) -> tuple[str, str]:
        from email_validator import EmailNotValidError, validate_email

        email = (email or "").strip()
        if not email:
            return "", ""
        try:
            norm = validate_email(email, check_deliverability=False).normalized
        except EmailNotValidError as e:
            return "invalid", f"bad format: {e}"
        local, domain = norm.rsplit("@", 1)
        local_l, domain = local.lower(), domain.lower()

        if local_l in FAKE_LOCALS:
            return "invalid", "placeholder address"
        if local_l in NO_REPLY:
            return "invalid", "no-reply address"
        if domain in TYPO_DOMAINS:
            return "risky", f"likely typo, did you mean {local}@{TYPO_DOMAINS[domain]}"
        if domain in self.disposable:
            return "invalid", "disposable domain"

        if domain not in self._mx:
            self._mx[domain] = self.resolver(domain)
        mx = self._mx[domain]
        if mx in ("nxdomain", "null_mx", "no_mail"):
            return "invalid", {"nxdomain": "domain does not exist",
                               "null_mx": "domain refuses mail",
                               "no_mail": "domain has no mail server"}[mx]
        if mx == "a_only":
            return "risky", "no MX record (website only)"
        if mx == "timeout":
            return "risky", "mail server lookup timed out"
        if local_l in ROLE_PREFIXES:
            return "valid", "role inbox"
        return "valid", ""


def apply(leads, checker: EmailChecker | None = None) -> None:
    emails = [x.email for x in leads if x.email]
    if not emails:
        return
    checker = checker or EmailChecker()
    checker.prefetch(emails)
    for x in leads:
        x.email_status, x.email_note = checker.check(x.email)
