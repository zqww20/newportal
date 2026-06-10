"""Offline unit tests for the parts that do not need network access.

Run with:  python -m pytest tests/ -q     (or)     python tests/test_offline.py
These exercise slug generation, HTML portal-confirmation parsing, org-name
extraction, and geo-classification scoring — the logic that the sandbox's
blocked HTTP egress otherwise prevents us from observing end-to-end.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from bonfire import geo
from bonfire.http_verify import _extract_org_name, _extract_signals, _looks_like_portal
from bonfire.orgsources import OrgRecord
from bonfire.slugs import slug_variants


def test_slug_rules():
    s = slug_variants("Halifax Regional Municipality")
    assert "hrm" in s and "halifax" in s and "cityofhalifax" in s
    assert "halifaxregionalmunicipality" in s
    # Education conventions only for education category.
    edu = slug_variants("University of British Columbia", category="education")
    assert "ubc" in edu
    muni_forms = slug_variants("University of British Columbia", category="education")
    assert "cityofuniversity" not in muni_forms  # municipality rule must not fire
    # Aliases feed the same rules.
    ports = slug_variants("Halifax Port Authority", aliases=("Port of Halifax",))
    assert "portofhalifax" in ports
    print("ok: slug_rules")


def test_portal_markers():
    strong = "<html><body>Powered by Bonfire Interactive</body></html>"
    assert _looks_like_portal(strong, "https://x/")[0] is True
    asset = '<link href="https://cdn.bonfirehub.com/app.css">'
    assert _looks_like_portal(asset, "https://x/")[0] is True
    weak2 = "<html>Public Opportunities. Vendor Registration here.</html>"
    assert _looks_like_portal(weak2, "https://x/")[0] is True
    plain = "<html><body>Welcome to our website</body></html>"
    assert _looks_like_portal(plain, "https://x/")[0] is False
    print("ok: portal_markers")


def test_org_extraction():
    html = "<title>Opportunities - City of Brandon | Bonfire</title>"
    assert "Brandon" in _extract_org_name(html)
    html2 = '<meta property="og:site_name" content="Dalhousie University"><title>Home</title>'
    assert _extract_org_name(html2) == "Dalhousie University"
    print("ok: org_extraction")


def test_signal_extraction():
    html = ("<html>Contact purchasing@brandon.ca or 204-729-2000. "
            "Fax 1 (204) 729-2001</html>")
    emails, acodes = _extract_signals(html)
    assert "purchasing@brandon.ca" in emails
    assert "204" in acodes
    print("ok: signal_extraction")


def test_geo_known_org():
    org = OrgRecord("Burnaby", "BC", "municipality")
    r = geo.classify("burnaby", "ca", "Burnaby", matched_orgs=[org])
    assert r.classification == geo.CLASS_CANADA and r.province == "BC"
    print("ok: geo_known_org")


def test_geo_signals_only():
    # No slug match, but a .ca email + Canadian area code + province in text.
    r = geo.classify(
        "mystery", "com", org_name="Regional Procurement Office",
        emails=["bids@example.ca"], phone_area_codes=["780"],
        page_text="Serving the province of Alberta, Canada",
    )
    assert r.classification == geo.CLASS_CANADA and r.province == "AB"
    print("ok: geo_signals_only")


def test_geo_tld_not_decisive():
    # Only the .ca TLD, nothing else -> must NOT be canada.
    r = geo.classify("acme", "ca", org_name="Acme Procurement Inc", matched_orgs=[])
    assert r.classification == geo.CLASS_REVIEW
    print("ok: geo_tld_not_decisive")


def test_geo_non_canadian_review():
    r = geo.classify(
        "springfield", "com", org_name="City of Springfield",
        emails=["purchasing@springfield.gov"], phone_area_codes=["217"],
        page_text="State of Illinois bidding portal",
    )
    assert r.classification == geo.CLASS_REVIEW
    print("ok: geo_non_canadian_review")


def test_gc_ca_email_strong():
    r = geo.classify("dept", "com", org_name="Some Department",
                     emails=["contracts@tpsgc-pwgsc.gc.ca"])
    assert r.classification == geo.CLASS_CANADA
    print("ok: gc_ca_email_strong")


# --- HTTP confirmation flow (mocked session, no real network) --------------
import requests
from bonfire import http_verify


class _FakeResp:
    def __init__(self, url, text, status=200):
        self.url, self.text, self.status_code = url, text, status


class _FakeSession:
    def __init__(self, routes):
        self.routes = routes  # url -> (_FakeResp | Exception)

    def get(self, url, timeout=None, allow_redirects=True):
        outcome = self.routes.get(url)
        if isinstance(outcome, Exception):
            raise outcome
        if outcome is None:
            raise requests.ConnectionError("no route")
        return outcome


def _patch_session(monkeyish, routes):
    http_verify._get_session = lambda retries: _FakeSession(routes)


def test_confirm_portal_live():
    portal_html = ("<title>Opportunities - City of Burnaby</title>"
                   "<link href='https://cdn.bonfirehub.ca/a.css'>"
                   "Powered by Bonfire. Contact bids@burnaby.ca 604-294-7944")
    _patch_session(None, {"https://burnaby.bonfirehub.ca/portal/":
                          _FakeResp("https://burnaby.bonfirehub.ca/portal/", portal_html)})
    res = http_verify.confirm_portal("burnaby.bonfirehub.ca", cache=None)
    assert res.is_portal is True
    assert "Burnaby" in res.org_name
    assert "604" in res.phone_area_codes
    print("ok: confirm_portal_live")


def test_confirm_portal_marketing_redirect():
    _patch_session(None, {"https://parked.bonfirehub.com/portal/":
                          _FakeResp("https://www.bonfirehub.com/", "<h1>Bonfire</h1>")})
    res = http_verify.confirm_portal("parked.bonfirehub.com", cache=None)
    assert res.is_portal is False and "marketing" in res.reason
    print("ok: confirm_portal_marketing_redirect")


def test_confirm_portal_non_portal_page():
    _patch_session(None, {
        "https://blog.bonfirehub.ca/portal/": _FakeResp("https://blog.bonfirehub.ca/portal/", "404"),
        "https://blog.bonfirehub.ca/": _FakeResp("https://blog.bonfirehub.ca/", "<h1>hello</h1>"),
    })
    res = http_verify.confirm_portal("blog.bonfirehub.ca", cache=None)
    assert res.is_portal is False
    print("ok: confirm_portal_non_portal_page")


def test_confirm_portal_network_error():
    _patch_session(None, {})  # every URL raises ConnectionError
    res = http_verify.confirm_portal("down.bonfirehub.ca", cache=None)
    assert res.is_portal is None
    print("ok: confirm_portal_network_error")


def test_confirm_portal_block_is_undetermined():
    # A 403 (proxy/WAF block) must NOT be read as proof of "not a portal".
    _patch_session(None, {
        "https://blocked.bonfirehub.ca/portal/":
            _FakeResp("https://blocked.bonfirehub.ca/portal/", "Forbidden", status=403),
        "https://blocked.bonfirehub.ca/":
            _FakeResp("https://blocked.bonfirehub.ca/", "Forbidden", status=403),
    })
    res = http_verify.confirm_portal("blocked.bonfirehub.ca", cache=None)
    assert res.is_portal is None  # undetermined -> kept for review, not dropped
    print("ok: confirm_portal_block_is_undetermined")


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for fn in fns:
        fn()
    print(f"\nAll {len(fns)} offline tests passed.")
