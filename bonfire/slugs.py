"""Slug generation from organisation names.

A Bonfire tenant lives at ``[slug].bonfirehub.{ca,com}``.  We cannot know an
org's slug a priori, so we generate a small family of plausible slugs from each
name and DNS-test them (cheap, thanks to the no-wildcard property).

VARIANT RULES (each normalised to a valid DNS label and de-duplicated):

  Normalisation
    - Unicode-fold accents (é→e), lowercase, ``&``→``and``, keep [a-z0-9]+ tokens.

  From the FULL token list (every word):
    1. tokens joined with no separator        "Halifax Regional Municipality" → halifaxregionalmunicipality
    2. tokens joined with hyphens                                              → halifax-regional-municipality
    3. acronym (first letter of each token)                                    → hrm

  From the CORE token list (after dropping generic words such as
  of/the/city/town/regional/municipality/authority/board/health/services …):
    4. core tokens joined, no separator        "City of Halifax" → halifax
    5. core tokens joined with hyphens
    6. first core token alone                                                  → halifax
    7. first two core tokens joined                                            → halifaxregional
    8. acronym of core tokens

  Municipality conventions:
    9. cityof<firstcore>, townof<firstcore>, <firstcore>region, regionof<firstcore>

  University / college conventions (when category hints "education"):
   10. u<firstcore> (ualberta), <firstcore>u (yorku), acronym (ubc, sfu)

  11. Caller-supplied ALIASES (e.g. "Port of Halifax" for "Halifax Port
      Authority") are expanded through the same rules.
   12. A small MANUAL table supplies well-known web slugs that no rule derives
      (utoronto, uoft, nsha, ttc, …).

Slugs shorter than 2 chars, longer than 63, or not matching ``^[a-z0-9-]+$``
are discarded.  Each org is capped at ``max_variants`` slugs (longest-first is
avoided; we keep the most "canonical" short forms preferentially).
"""

from __future__ import annotations

import re
import unicodedata
from typing import Dict, Iterable, List, Sequence, Set

# Generic words removed to find the distinctive "core" of a name.
STOPWORDS = {
    "of", "the", "and", "for", "a", "an", "in", "at",
    "de", "du", "des", "la", "le", "les", "et", "aux", "sur",
    "city", "town", "village", "township", "municipality", "municipal",
    "regional", "region", "county", "district", "corporation", "corp",
    "borough", "parish", "rural",
    "authority", "board", "commission", "agency", "services", "service",
    "network", "centre", "center", "department", "office", "system",
    "company", "co", "ltd", "limited", "inc", "incorporated",
}

# University/college web-slug conventions that no rule derives.
MANUAL_SLUGS: Dict[str, Sequence[str]] = {
    "university of toronto": ("utoronto", "uoft"),
    "university of alberta": ("ualberta", "uofa"),
    "university of calgary": ("ucalgary",),
    "university of british columbia": ("ubc",),
    "university of victoria": ("uvic",),
    "university of saskatchewan": ("usask",),
    "university of manitoba": ("umanitoba",),
    "university of ottawa": ("uottawa",),
    "university of waterloo": ("uwaterloo",),
    "university of guelph": ("uoguelph",),
    "western university": ("westernu", "uwo"),
    "york university": ("yorku",),
    "queen's university": ("queensu",),
    "queens university": ("queensu",),
    "brock university": ("brocku",),
    "carleton university": ("carletonu",),
    "simon fraser university": ("sfu",),
    "memorial university of newfoundland": ("mun",),
    "toronto metropolitan university": ("torontomu", "ryerson"),
    "nova scotia health": ("nshealth", "nsha"),
    "alberta health services": ("ahs",),
    "halifax regional municipality": ("hrm",),
    "toronto transit commission": ("ttc",),
    "toronto district school board": ("tdsb",),
    "vancouver fraser port authority": ("portvancouver", "portofvancouver"),
    "port of halifax": ("portofhalifax",),
    "halifax port authority": ("portofhalifax",),
}

_LABEL_RE = re.compile(r"^[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?$")
_EDU_HINTS = {"education", "university", "college"}


def _fold(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c))


def _tokens(name: str) -> List[str]:
    folded = _fold(name).lower().replace("&", " and ").replace("'", "")
    return [t for t in re.split(r"[^a-z0-9]+", folded) if t]


def _valid(slug: str) -> bool:
    return 2 <= len(slug) <= 63 and bool(_LABEL_RE.match(slug)) and not slug.isdigit()


def _acronym(tokens: Sequence[str]) -> str:
    return "".join(t[0] for t in tokens if t)


def _variants_for_text(name: str, category: str | None) -> List[str]:
    toks = _tokens(name)
    if not toks:
        return []
    core = [t for t in toks if t not in STOPWORDS] or toks
    out: List[str] = []

    # Order matters only for the per-org cap: put the most canonical first.
    out.append(core[0])                                   # rule 6
    out.append("".join(core))                             # rule 4
    out.append("".join(toks))                             # rule 1
    if len(core) >= 2:
        out.append("".join(core[:2]))                     # rule 7
        out.append(_acronym(core))                        # rule 8
        out.append("-".join(core))                        # rule 5
    if len(toks) >= 2:
        out.append(_acronym(toks))                        # rule 3
        out.append("-".join(toks))                        # rule 2

    # Municipality conventions (rule 9) — only for actual municipalities.
    if category in (None, "municipality"):
        out += [f"cityof{core[0]}", f"townof{core[0]}",
                f"{core[0]}region", f"regionof{core[0]}"]

    # Education conventions (rule 10)
    if category in _EDU_HINTS:
        out += [f"u{core[0]}", f"{core[0]}u", _acronym(core)]

    return out


def slug_variants(
    name: str,
    category: str | None = None,
    aliases: Iterable[str] = (),
    max_variants: int = 14,
) -> List[str]:
    """Return ordered, de-duplicated, DNS-valid slug candidates for ``name``."""
    seen: Set[str] = set()
    ordered: List[str] = []

    def add(slug: str) -> None:
        s = slug.strip("-")
        if _valid(s) and s not in seen:
            seen.add(s)
            ordered.append(s)

    for manual in MANUAL_SLUGS.get(name.strip().lower(), ()):  # rule 12
        add(manual)
    for text in (name, *aliases):                              # rules 1-11
        for v in _variants_for_text(text, category):
            add(v)

    return ordered[:max_variants]
