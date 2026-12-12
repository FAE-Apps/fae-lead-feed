from pathlib import Path

from leadfeed import emailcheck, main
from leadfeed.schema import Lead

DNS = {"goodbiz.com": "ok", "gmail.com": "ok", "webonly.com": "a_only",
       "slowdns.com": "timeout", "nosuchdomain123.com": "nxdomain", "nullmx.com": "null_mx"}


def checker():
    return emailcheck.EmailChecker(resolver=lambda d: DNS.get(d, "nxdomain"),
                                   disposable={"mailinator.com"})


def test_statuses():
    c = checker()
    c.prefetch(["a@" + d for d in DNS])
    assert c.check("owner@goodbiz.com") == ("valid", "")
    assert c.check("Info@GoodBiz.com") == ("valid", "role inbox")
    assert c.check("") == ("", "")
    assert c.check("not-an-email")[0] == "invalid"
    assert c.check("joe@nosuchdomain123.com") == ("invalid", "domain does not exist")
    assert c.check("joe@nullmx.com")[0] == "invalid"
    assert c.check("joe@mailinator.com") == ("invalid", "disposable domain")
    assert c.check("noreply@goodbiz.com")[0] == "invalid"
    assert c.check("none@goodbiz.com")[0] == "invalid"
    assert c.check("joe@gmial.com") == ("risky", "likely typo, did you mean joe@gmail.com")
    assert c.check("joe@webonly.com")[0] == "risky"
    assert c.check("joe@slowdns.com")[0] == "risky"


def test_each_domain_looked_up_once():
    calls = []
    c = emailcheck.EmailChecker(resolver=lambda d: calls.append(d) or "ok", disposable=set())
    c.prefetch(["a@x.com", "b@x.com", "c@y.com"])
    for e in ("a@x.com", "b@x.com", "c@y.com"):
        c.check(e)
    assert sorted(calls) == ["x.com", "y.com"]


def test_only_valid_emails_are_sendable(tmp_path: Path, monkeypatch):
    leads = [Lead("CT", "1", "Good LLC", email="owner@goodbiz.com"),
             Lead("CT", "2", "Bad LLC", email="x@nosuchdomain123.com"),
             Lead("CT", "3", "Typo LLC", email="joe@gmial.com"),
             Lead("CT", "4", "No Email LLC")]
    class Fake:
        @staticmethod
        def fetch(day): return leads
    monkeypatch.setitem(main.SOURCES, "CT", Fake)
    s = main.run("2026-12-11", ["CT"], tmp_path, checker=checker())
    assert s["sendable"] == 1
    rows = (tmp_path / "2026-12-11" / "sendable.csv").read_text().splitlines()
    assert len(rows) == 2 and "owner@goodbiz.com" in rows[1]
    assert s["states"]["CT"]["email_status"] == {"valid": 1, "invalid": 1, "risky": 1}
