#!/usr/bin/env python3
"""Discover Canadian Bonfire/Euna procurement-portal links.

Pipeline:  discover candidates  ->  DNS-verify (core primitive)  ->  HTTP-confirm
portal  ->  geo-classify (canada / needs_review)  ->  write CSV + print summary.

Run ``python bonfire_discover.py --help`` for options, or just::

    python bonfire_discover.py

See README.md for the full design, the slug-variant rules, and important
caveats about completeness and the needs_review column.
"""

from __future__ import annotations

import argparse
import csv
import logging
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional, Set, Tuple

from bonfire import config, discovery, geo
from bonfire.cache import Cache
from bonfire.concurrency import RateLimiter
from bonfire.dns_verify import resolve_host
from bonfire.http_verify import HttpResult, confirm_portal
from bonfire.orgsources import (
    OrgRecord, build_slug_index, gather_orgs, load_slug_file,
)

log = logging.getLogger("bonfire")

try:
    from tqdm import tqdm
    _HAVE_TQDM = True
except Exception:  # pragma: no cover
    _HAVE_TQDM = False


# --------------------------------------------------------------------------- #
# Candidate model
# --------------------------------------------------------------------------- #
@dataclass
class Candidate:
    host: str
    slug: str
    tld: str
    sources: Set[str] = field(default_factory=set)
    matched_orgs: List[OrgRecord] = field(default_factory=list)
    dns_status: str = ""
    http: Optional[HttpResult] = None

    @property
    def discovery_source(self) -> str:
        return "+".join(sorted(self.sources)) if self.sources else "unknown"


def _split_host(host: str) -> Optional[Tuple[str, str]]:
    for base in config.BASE_DOMAINS:
        suffix = "." + base
        if host.endswith(suffix):
            tld = base.rsplit(".", 1)[1]
            return host[: -len(suffix)], tld
    return None


# --------------------------------------------------------------------------- #
# Stage 1: build candidates
# --------------------------------------------------------------------------- #
def build_candidates(
    cache: Optional[Cache],
    args: argparse.Namespace,
) -> Tuple[Dict[str, Candidate], Dict[str, List[OrgRecord]]]:
    candidates: Dict[str, Candidate] = {}

    def ensure(host: str) -> Optional[Candidate]:
        parts = _split_host(host)
        if parts is None:
            return None
        slug, tld = parts
        c = candidates.get(host)
        if c is None:
            c = Candidate(host=host, slug=slug, tld=tld)
            candidates[host] = c
        return c

    # --- Slug generation from Canadian org names ---
    slug_index: Dict[str, List[OrgRecord]] = {}
    if not args.passive_only:
        orgs = gather_orgs(
            cache, use_statcan=not args.no_statcan, timeout=args.http_timeout,
            statcan_url=args.statcan_url or None, names_file=args.names_file or None,
        )
        slug_index = build_slug_index(orgs, max_variants=args.max_variants)
        log.info("slug generation: %d orgs -> %d distinct slugs", len(orgs), len(slug_index))
        for slug, orgs_for_slug in slug_index.items():
            for tld in config.TLDS:
                c = ensure(f"{slug}.bonfirehub.{tld}")
                if c is not None:
                    c.sources.add("slug-generation")
                    c.matched_orgs = orgs_for_slug

    # --- Raw slug file (test arbitrary slugs directly) ---
    if args.slug_file:
        raw = load_slug_file(args.slug_file)
        for slug in raw:
            for tld in config.TLDS:
                c = ensure(f"{slug}.bonfirehub.{tld}")
                if c is not None:
                    c.sources.add("slug-file")
        log.info("slug file: %d raw slugs added", len(raw))

    # --- Passive discovery (crt.sh, hackertarget, certspotter) ---
    if not args.slugs_only:
        host_sources = discovery.passive_discovery(
            cache, timeout=args.http_timeout, enabled=args.sources
        )
        for host, srcs in host_sources.items():
            c = ensure(host)
            if c is not None:
                c.sources |= srcs

    # Attach known-org matches to every candidate by slug (covers passive hosts
    # whose slug we also generate, so geo can use them regardless of source).
    for c in candidates.values():
        known = slug_index.get(c.slug)
        if known and not c.matched_orgs:
            c.matched_orgs = known

    if args.limit:
        keep = dict(list(candidates.items())[: args.limit])
        log.info("limiting to %d candidates (of %d)", len(keep), len(candidates))
        candidates = keep
    return candidates, slug_index


# --------------------------------------------------------------------------- #
# Stage 2: DNS verification
# --------------------------------------------------------------------------- #
def run_dns(candidates: Dict[str, Candidate], cache, args) -> List[Candidate]:
    hosts = list(candidates.values())
    resolvers = args.resolvers.split(",") if args.resolvers else None
    resolved: List[Candidate] = []

    def work(c: Candidate) -> Candidate:
        r = resolve_host(
            c.host, cache=cache, timeout=args.dns_timeout,
            retries=args.dns_retries, nameservers=resolvers,
        )
        c.dns_status = r.status
        return c

    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        futures = [ex.submit(work, c) for c in hosts]
        for fut in _progress(as_completed(futures), total=len(futures), desc="DNS  "):
            c = fut.result()
            if c.dns_status in ("resolved", "no_answer"):
                resolved.append(c)
    return resolved


# --------------------------------------------------------------------------- #
# Stage 3: HTTP portal confirmation
# --------------------------------------------------------------------------- #
def run_http(resolved: List[Candidate], cache, args) -> None:
    if args.no_http:
        log.info("HTTP confirmation disabled (--no-http): resolvers stay unverified")
        return
    limiter = RateLimiter(config.PORTAL_MIN_INTERVAL)

    def work(c: Candidate) -> Candidate:
        c.http = confirm_portal(
            c.host, cache=cache, timeout=args.http_timeout,
            retries=args.http_retries, rate_limiter=limiter,
        )
        return c

    with ThreadPoolExecutor(max_workers=args.concurrency) as ex:
        futures = [ex.submit(work, c) for c in resolved]
        for fut in _progress(as_completed(futures), total=len(futures), desc="HTTP "):
            fut.result()


# --------------------------------------------------------------------------- #
# Stage 4: build output rows (drop confirmed non-portals; classify the rest)
# --------------------------------------------------------------------------- #
@dataclass
class Row:
    portal_url: str
    slug: str
    tld: str
    org_name: str
    province: str
    classification: str
    discovery_source: str
    verified_at: str
    reasons: str = ""  # diagnostics (not in the required CSV columns)


def build_rows(resolved: List[Candidate], args) -> Tuple[List[Row], Dict[str, int]]:
    rows: List[Row] = []
    stats = {"confirmed": 0, "non_portal_dropped": 0, "http_unverified": 0}
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    for c in resolved:
        http = c.http
        is_portal = http.is_portal if http else None

        if is_portal is False:
            stats["non_portal_dropped"] += 1
            continue  # reached a page; it is parked / marketing -> drop
        if is_portal is None:
            # Could not confirm over HTTP (explicitly skipped, blocked, or a
            # network error). --strict-http drops these; otherwise keep them and
            # flag the portal-confirmation gap in `reasons` for a human check.
            if args.strict_http:
                stats["non_portal_dropped"] += 1
                continue
            stats["http_unverified"] += 1
        else:
            stats["confirmed"] += 1

        org_name = (http.org_name if http and http.org_name else "")
        if not org_name and c.matched_orgs:
            org_name = c.matched_orgs[0].name

        # Classification is purely geographic (canada vs needs_review). HTTP
        # status is an independent axis (is it a live portal?) and is recorded
        # as a diagnostic, not folded into the geographic verdict.
        result = geo.classify(
            slug=c.slug, tld=c.tld, org_name=org_name,
            matched_orgs=c.matched_orgs,
            emails=http.emails if http else None,
            phone_area_codes=http.phone_area_codes if http else None,
            page_text=http.text_sample if http else "",
        )
        classification = result.classification
        reasons = list(result.reasons)
        if is_portal is None:
            reasons.append("http_skipped" if args.no_http else "http_unverified")

        portal_url = (http.url if http and http.url else f"https://{c.host}/portal/")
        rows.append(Row(
            portal_url=portal_url, slug=c.slug, tld=c.tld, org_name=org_name,
            province=result.province, classification=classification,
            discovery_source=c.discovery_source, verified_at=now,
            reasons="; ".join(reasons),
        ))

    rows.sort(key=lambda r: (r.classification != geo.CLASS_CANADA, r.slug, r.tld))
    return rows, stats


# --------------------------------------------------------------------------- #
# Output
# --------------------------------------------------------------------------- #
def write_csv(rows: List[Row], path: str, include_reasons: bool) -> None:
    columns = list(config.CSV_COLUMNS) + (["reasons"] if include_reasons else [])
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(columns)
        for r in rows:
            base = [r.portal_url, r.slug, r.tld, r.org_name, r.province,
                    r.classification, r.discovery_source, r.verified_at]
            if include_reasons:
                base.append(r.reasons)
            writer.writerow(base)


def print_summary(n_candidates, resolved, rows, stats, out_path) -> None:
    n_canada = sum(1 for r in rows if r.classification == geo.CLASS_CANADA)
    n_review = sum(1 for r in rows if r.classification == geo.CLASS_REVIEW)
    print("\n" + "=" * 60)
    print("Bonfire/Euna Canadian portal discovery — summary")
    print("=" * 60)
    print(f"  candidates tested (DNS) : {n_candidates}")
    print(f"  resolved (real subdomain): {len(resolved)}")
    print(f"  confirmed portals (HTTP) : {stats['confirmed']}")
    print(f"  http-unverified (kept)   : {stats['http_unverified']}")
    print(f"  non-portals dropped      : {stats['non_portal_dropped']}")
    print(f"  -> rows written          : {len(rows)}")
    print(f"       canadian            : {n_canada}")
    print(f"       needs_review        : {n_review}")
    print(f"  output                   : {out_path}")
    print("=" * 60)
    if stats["http_unverified"]:
        print("note: HTTP confirmation was skipped or unavailable, so these rows are\n"
              "      geo-classified but NOT confirmed as live portals. The 'reasons'\n"
              "      column flags them (http_skipped/http_unverified) — verify before use.")


# --------------------------------------------------------------------------- #
def _progress(iterable, total, desc):
    if _HAVE_TQDM and sys.stderr.isatty():
        return tqdm(iterable, total=total, desc=desc, unit="host", leave=False)
    return iterable


def build_arg_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="Discover Canadian Bonfire/Euna procurement portals.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    p.add_argument("-o", "--out", default=config.DEFAULT_OUTPUT_CSV, help="output CSV path")
    p.add_argument("--cache-path", default=config.DEFAULT_CACHE_PATH, help="SQLite cache path")
    p.add_argument("--no-cache", action="store_true", help="disable the on-disk cache")
    p.add_argument("--concurrency", type=int, default=config.DEFAULT_CONCURRENCY,
                   help="max in-flight DNS/HTTP workers")
    p.add_argument("--dns-timeout", type=float, default=config.DEFAULT_DNS_TIMEOUT)
    p.add_argument("--dns-retries", type=int, default=config.DEFAULT_DNS_RETRIES)
    p.add_argument("--http-timeout", type=float, default=config.DEFAULT_HTTP_TIMEOUT)
    p.add_argument("--http-retries", type=int, default=config.DEFAULT_HTTP_RETRIES)
    p.add_argument("--resolvers", default="",
                   help="comma-separated DNS server IPs (default: system resolver)")
    p.add_argument("--max-variants", type=int, default=14,
                   help="max slug variants generated per org")
    p.add_argument("--limit", type=int, default=0, help="cap candidates (debug)")
    p.add_argument("--sources", default=None, nargs="*",
                   choices=list(discovery.PASSIVE_SOURCES),
                   help="passive sources to use (default: all)")
    p.add_argument("--slugs-only", action="store_true", help="skip passive sources")
    p.add_argument("--passive-only", action="store_true", help="skip slug generation")
    p.add_argument("--no-statcan", action="store_true",
                   help="skip the StatCan fetch; use the offline municipality list")
    p.add_argument("--statcan-url", default="",
                   help="override the StatCan census-subdivision CSV URL")
    p.add_argument("--names-file", default="",
                   help="extra org names (one per line, optional ', PROV') -> slug variants")
    p.add_argument("--slug-file", default="",
                   help="raw slugs (one per line) to DNS-test directly")
    p.add_argument("--no-http", action="store_true",
                   help="skip HTTP confirmation (resolvers become needs_review)")
    p.add_argument("--strict-http", action="store_true",
                   help="drop resolvers that cannot be HTTP-confirmed as portals")
    p.add_argument("--no-reasons", action="store_true",
                   help="omit the diagnostic 'reasons' column from the CSV")
    p.add_argument("-v", "--verbose", action="store_true")
    p.add_argument("-q", "--quiet", action="store_true")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_arg_parser().parse_args(argv)
    level = logging.DEBUG if args.verbose else logging.WARNING if args.quiet else logging.INFO
    logging.basicConfig(level=level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    if args.slugs_only and args.passive_only:
        log.error("--slugs-only and --passive-only are mutually exclusive")
        return 2

    cache = Cache(args.cache_path, enabled=not args.no_cache)
    t0 = time.time()
    try:
        candidates, _ = build_candidates(cache, args)
        if not candidates:
            log.error("no candidates produced; nothing to do")
            return 1
        log.info("DNS-testing %d candidate hosts", len(candidates))
        resolved = run_dns(candidates, cache, args)
        log.info("%d/%d candidates resolve (real subdomains)", len(resolved), len(candidates))
        run_http(resolved, cache, args)
        rows, stats = build_rows(resolved, args)
        write_csv(rows, args.out, include_reasons=not args.no_reasons)
        print_summary(len(candidates), resolved, rows, stats, args.out)
        log.info("done in %.1fs", time.time() - t0)
    finally:
        cache.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
