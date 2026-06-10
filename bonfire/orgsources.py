"""Gather Canadian organisation names that seed slug generation.

Sources, unioned:
  * Statistics Canada census-subdivision list (best effort over the network).
    If it cannot be fetched or parsed, fall back to the baked-in list of
    municipalities over ~20k population (reference_data.MUNICIPALITIES_OVER_20K).
  * Curated public bodies: port authorities, health authorities,
    universities/colleges, transit agencies, school boards, and
    police/water/utility boards.

Each org becomes one or more slug candidates (see ``slugs.slug_variants``).
``build_slug_index`` returns the reverse map slug -> [OrgRecord], which the geo
step uses to attach an authoritative province and a strong "Canadian" signal
when a resolving slug matches a known Canadian body.
"""

from __future__ import annotations

import csv
import io
import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

import requests

from . import config, reference_data
from .cache import Cache
from .slugs import slug_variants

log = logging.getLogger("bonfire.orgs")


@dataclass
class OrgRecord:
    name: str
    province: str
    category: str
    aliases: Tuple[str, ...] = field(default_factory=tuple)
    source: str = "curated"

    @property
    def slug_category(self) -> Optional[str]:
        # Passed to slug generation so it can apply category-specific rules
        # (education conventions, municipality city/town/region forms).
        return self.category


def _records_from_pairs(pairs, category: str, source: str) -> List[OrgRecord]:
    out: List[OrgRecord] = []
    for entry in pairs:
        name, province = entry[0], entry[1]
        aliases = tuple(entry[2:]) if len(entry) > 2 else ()
        out.append(OrgRecord(name, province, category, aliases, source))
    return out


def fetch_statcan_municipalities(
    cache: Optional[Cache] = None,
    timeout: float = config.DEFAULT_HTTP_TIMEOUT,
    url: Optional[str] = None,
) -> List[OrgRecord]:
    """Best-effort StatCan census-subdivision fetch. Empty list on any failure."""
    url = url or config.STATCAN_CSD_URL
    if cache is not None:
        cached = cache.get_source("statcan_csd")
        if cached is not None:
            return [OrgRecord(**r) for r in cached]
    try:
        resp = requests.get(
            url,
            timeout=timeout,
            headers={"User-Agent": config.USER_AGENT},
        )
        resp.raise_for_status()
        records = _parse_statcan_csv(resp.text)
        if records and cache is not None:
            cache.set_source("statcan_csd", [r.__dict__ for r in records])
        if records:
            log.info("StatCan: parsed %d census subdivisions over 20k", len(records))
        return records
    except Exception as exc:  # network, parse, anything — fall back silently
        log.warning("StatCan fetch failed (%s); using fallback municipality list", exc)
        return []


def _parse_statcan_csv(text: str) -> List[OrgRecord]:
    """Tolerant parser: find a name-ish column and a population column.

    StatCan layouts vary, so we sniff headers instead of hard-coding indices.
    Names are kept only when an associated population value parses to >= 20000.
    """
    try:
        dialect = csv.Sniffer().sniff(text[:4096], delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    reader = csv.reader(io.StringIO(text), dialect)
    rows = list(reader)
    if len(rows) < 2:
        return []

    header = [h.strip().lower() for h in rows[0]]
    name_idx = _find_col(header, ("geo name", "geography", "csd name", "municipalit", "name"))
    pop_idx = _find_col(header, ("population, 2021", "population 2021", "population", "pop"))
    prov_idx = _find_col(header, ("province", "prov", "pr name", "region"))
    if name_idx is None or pop_idx is None:
        return []

    out: List[OrgRecord] = []
    seen = set()
    for row in rows[1:]:
        if len(row) <= max(name_idx, pop_idx):
            continue
        name = row[name_idx].strip()
        pop = _to_int(row[pop_idx])
        if not name or pop is None or pop < 20000:
            continue
        province = ""
        if prov_idx is not None and len(row) > prov_idx:
            province = _abbrev(row[prov_idx].strip())
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        out.append(OrgRecord(name, province, "municipality", source="statcan"))
    return out


def _find_col(header, needles) -> Optional[int]:
    for needle in needles:
        for i, h in enumerate(header):
            if needle in h:
                return i
    return None


def _to_int(value: str) -> Optional[int]:
    digits = "".join(ch for ch in (value or "") if ch.isdigit())
    return int(digits) if digits else None


def _abbrev(province: str) -> str:
    p = province.strip()
    if p in reference_data.PROVINCES.values():
        return p
    return reference_data.PROVINCES.get(p, "")


def load_names_file(path: str) -> List[OrgRecord]:
    """Load arbitrary org names, one per line. Optional ``Name, PROV`` form.

    Lines beginning with ``#`` are comments. The province (2-letter) is optional
    and used to fill the CSV / geo when present.
    """
    out: List[OrgRecord] = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                province = ""
                name = line
                if "," in line:
                    name, maybe_prov = line.rsplit(",", 1)
                    maybe_prov = maybe_prov.strip().upper()
                    if maybe_prov in reference_data.PROVINCES.values():
                        province = maybe_prov
                    else:
                        name = line  # comma was part of the name, not a province
                out.append(OrgRecord(name.strip(), province, "user", source="names-file"))
    except OSError as exc:
        log.warning("could not read names file %s: %s", path, exc)
    return out


def load_slug_file(path: str) -> List[str]:
    """Load raw slugs to DNS-test directly (one per line, ``#`` comments)."""
    slugs: List[str] = []
    try:
        with open(path, encoding="utf-8") as fh:
            for line in fh:
                s = line.strip().lower()
                if s and not s.startswith("#"):
                    slugs.append(s)
    except OSError as exc:
        log.warning("could not read slug file %s: %s", path, exc)
    return slugs


def gather_orgs(
    cache: Optional[Cache] = None,
    use_statcan: bool = True,
    timeout: float = config.DEFAULT_HTTP_TIMEOUT,
    statcan_url: Optional[str] = None,
    names_file: Optional[str] = None,
) -> List[OrgRecord]:
    """Union of all org-name sources, de-duplicated by (name, category)."""
    orgs: List[OrgRecord] = []

    municipalities: List[OrgRecord] = []
    if use_statcan:
        municipalities = fetch_statcan_municipalities(cache, timeout, statcan_url)
    if not municipalities:
        municipalities = _records_from_pairs(
            reference_data.all_municipalities(), "municipality", "fallback_municipality"
        )
    orgs += municipalities

    # Every curated collection from the registry (adding one there flows here).
    for collection, category in reference_data.CURATED_COLLECTIONS:
        orgs += _records_from_pairs(collection, category, "curated")

    # User-supplied names (highest-recall lever: pour in any org names).
    if names_file:
        orgs += load_names_file(names_file)

    # De-duplicate by (lowercased name, category).
    seen = set()
    unique: List[OrgRecord] = []
    for o in orgs:
        key = (o.name.lower(), o.category)
        if key not in seen:
            seen.add(key)
            unique.append(o)
    return unique


def build_slug_index(
    orgs: List[OrgRecord], max_variants: int = 14
) -> Dict[str, List[OrgRecord]]:
    """slug -> list of orgs that generated it (collisions are kept, not dropped)."""
    index: Dict[str, List[OrgRecord]] = {}
    for org in orgs:
        for slug in slug_variants(
            org.name, category=org.slug_category, aliases=org.aliases,
            max_variants=max_variants,
        ):
            index.setdefault(slug, []).append(org)
    return index
