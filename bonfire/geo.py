"""Geo-classification: is a confirmed portal Canadian, or does it need review?

Signals (a portal is classified ``canada`` if any STRONG signal fires, or the
weighted MEDIUM/WEAK score reaches the threshold; otherwise ``needs_review``):

  STRONG (any one is decisive)
    - the resolving slug was generated from a known Canadian body (slug-index
      hit) — also yields an authoritative province;
    - the extracted org name matches the Canadian place/institution reference;
    - a contact email on the page ends in ``.gc.ca`` (Government of Canada).

  MEDIUM / WEAK (summed; threshold = 3)
    - province name in the org name (+2) or page text (+1)
    - a ``.ca`` contact email (+2)
    - a Canadian phone area code in the page (+2)
    - the word "Canada" in the org name (+2) or page text (+1)
    - the ``.ca`` TLD (+1) — a positive hint but, per spec, never decisive alone.

Nothing is ever silently dropped: anything not confidently Canadian is
``needs_review`` for a human to check.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from . import reference_data
from .orgsources import OrgRecord

CLASS_CANADA = "canada"
CLASS_REVIEW = "needs_review"
_SCORE_THRESHOLD = 3

_WS = re.compile(r"\s+")
_PUNCT = re.compile(r"[^a-z0-9 ]+")


def _norm(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text or "")
    folded = "".join(c for c in nfkd if not unicodedata.combining(c)).lower()
    return _WS.sub(" ", _PUNCT.sub(" ", folded)).strip()


# Province phrase -> abbrev, conservative (full names + distinctive French +
# "pei"); two-letter abbreviations are excluded from free-text matching.
def _build_province_lookup() -> Dict[str, str]:
    lk = {_norm(name): ab for name, ab in reference_data.PROVINCES.items()}
    lk.update({
        "newfoundland": "NL", "labrador": "NL",
        "quebec": "QC",
        "pei": "PE",
        "colombie britannique": "BC",
        "nouvelle ecosse": "NS",
        "nouveau brunswick": "NB",
    })
    return lk


_PROVINCE_LOOKUP = _build_province_lookup()


def _build_name_index() -> Tuple[Dict[str, str], Dict[str, str]]:
    """Return (full_name -> province, place_token_phrase -> province)."""
    full: Dict[str, str] = {}
    places: Dict[str, str] = {}

    def add_full(name: str, prov: str):
        n = _norm(name)
        if len(n) >= 3:
            full.setdefault(n, prov)

    # Municipalities double as place phrases we match inside org names.
    for name, prov in reference_data.MUNICIPALITIES_OVER_20K:
        add_full(name, prov)
        places.setdefault(_norm(name), prov)

    for collection in (
        reference_data.PORT_AUTHORITIES,
        reference_data.HEALTH_AUTHORITIES,
        reference_data.UNIVERSITIES_COLLEGES,
        reference_data.TRANSIT_AGENCIES,
        reference_data.SCHOOL_BOARDS,
        reference_data.UTILITIES_POLICE_WATER,
    ):
        for entry in collection:
            name, prov = entry[0], entry[1]
            add_full(name, prov)
            for alias in entry[2:]:
                add_full(alias, prov)
    return full, places


_FULL_NAME_INDEX, _PLACE_INDEX = _build_name_index()


def _phrase_in(phrase: str, text: str) -> bool:
    """True if normalised ``phrase`` occurs as a whole-word run inside ``text``."""
    if not phrase:
        return False
    return re.search(rf"(?:^| ){re.escape(phrase)}(?: |$)", text) is not None


@dataclass
class GeoResult:
    classification: str
    province: str = ""
    score: int = 0
    reasons: List[str] = field(default_factory=list)


def classify(
    slug: str,
    tld: str,
    org_name: str,
    matched_orgs: Optional[List[OrgRecord]] = None,
    emails: Optional[List[str]] = None,
    phone_area_codes: Optional[List[str]] = None,
    page_text: str = "",
) -> GeoResult:
    reasons: List[str] = []
    score = 0
    province = ""
    strong = False

    matched_orgs = matched_orgs or []
    emails = emails or []
    phone_area_codes = phone_area_codes or []
    norm_name = _norm(org_name)
    norm_text = _norm(page_text)

    # STRONG 1: slug came from a known Canadian body.
    if matched_orgs:
        strong = True
        reasons.append(
            "slug_matches_known_org:" + "|".join(sorted({o.name for o in matched_orgs})[:3])
        )
        provs = {o.province for o in matched_orgs if o.province}
        if len(provs) == 1:
            province = next(iter(provs))
        elif len(provs) > 1:
            reasons.append("province_ambiguous:" + ",".join(sorted(provs)))

    # STRONG 2: extracted org name matches the Canadian reference set.
    if norm_name:
        if norm_name in _FULL_NAME_INDEX:
            strong = True
            reasons.append("org_name_in_reference")
            province = province or _FULL_NAME_INDEX[norm_name]
        else:
            for place, prov in _PLACE_INDEX.items():
                if _phrase_in(place, norm_name):
                    strong = True
                    reasons.append(f"place_in_org_name:{place}")
                    province = province or prov
                    break

    # STRONG 3: Government-of-Canada email.
    if any(e.endswith(".gc.ca") for e in emails):
        strong = True
        reasons.append("gc_ca_email")

    # MEDIUM/WEAK signals.
    prov_from_name = _province_in(norm_name)
    if prov_from_name:
        score += 2
        province = province or prov_from_name
        reasons.append(f"province_in_name:{prov_from_name}")
    prov_from_text = _province_in(norm_text)
    if prov_from_text:
        score += 1
        province = province or prov_from_text
        reasons.append(f"province_in_text:{prov_from_text}")

    if any(e.endswith(".ca") and not e.endswith(".gc.ca") for e in emails):
        score += 2
        reasons.append("dot_ca_email")
    ca_codes = sorted(set(phone_area_codes) & reference_data.CANADIAN_AREA_CODES)
    if ca_codes:
        score += 2
        reasons.append("canadian_area_code:" + ",".join(ca_codes[:3]))
    if "canada" in norm_name:
        score += 2
        reasons.append("canada_in_name")
    elif "canada" in norm_text:
        score += 1
        reasons.append("canada_in_text")
    if tld == "ca":
        score += 1
        reasons.append("tld_ca")  # weak hint only; never decisive on its own

    classification = CLASS_CANADA if (strong or score >= _SCORE_THRESHOLD) else CLASS_REVIEW
    # Guard the spec rule: the .ca TLD alone (score==1, no other signal) must
    # not classify as canada.
    if classification == CLASS_CANADA and not strong and score < _SCORE_THRESHOLD:
        classification = CLASS_REVIEW
    return GeoResult(classification, province, score, reasons)


def _province_in(text: str) -> str:
    if not text:
        return ""
    for phrase, ab in _PROVINCE_LOOKUP.items():
        if _phrase_in(phrase, text):
            return ab
    return ""
