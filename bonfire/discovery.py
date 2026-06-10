"""Passive discovery of candidate subdomains from free, keyless sources.

  * crt.sh        — Certificate Transparency logs (most certs here are
                    wildcards, so this source alone is incomplete; that's fine,
                    it is one input of several).
  * hackertarget  — free passive-DNS hostsearch (quota-limited).
  * certspotter   — Certificate Transparency issuances (keyless tier).

Every source is wrapped so a failure (network, quota, bad JSON) is logged and
returns an empty set rather than aborting the run.  Results are cached per
source+domain so re-runs are cheap and polite.
"""

from __future__ import annotations

import json
import logging
from typing import Callable, Dict, List, Optional, Set

import requests

from . import config
from .cache import Cache
from .concurrency import RateLimiter, host_of

log = logging.getLogger("bonfire.discovery")


def _normalise_hosts(names, base_domains=config.BASE_DOMAINS) -> Set[str]:
    """Keep real subdomains of the base domains; drop wildcards and the apex."""
    out: Set[str] = set()
    for raw in names:
        if not raw:
            continue
        for piece in str(raw).replace("\\n", "\n").splitlines():
            host = piece.strip().lower().lstrip("*.").strip(".")
            if not host or "*" in host or " " in host:
                continue
            for base in base_domains:
                if host == base:
                    continue
                if host.endswith("." + base):
                    out.add(host)
    return out


def _get_json(url: str, timeout: float, limiter: RateLimiter, key: str):
    limiter.wait(key)
    resp = requests.get(url, timeout=timeout, headers={"User-Agent": config.USER_AGENT})
    resp.raise_for_status()
    # crt.sh sometimes returns concatenated JSON objects rather than an array.
    text = resp.text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        if text and not text.startswith("["):
            return json.loads("[" + text.replace("}\n{", "},\n{") + "]")
        raise


def discover_crtsh(cache, timeout, limiter) -> Set[str]:
    hosts: Set[str] = set()
    for base in config.BASE_DOMAINS:
        cache_key = f"crtsh::{base}"
        cached = cache.get_source(cache_key) if cache else None
        if cached is not None:
            hosts |= set(cached)
            continue
        try:
            data = _get_json(config.CRTSH_URL.format(domain=base), timeout, limiter, "crt.sh")
            names = []
            for row in data:
                names.append(row.get("common_name", ""))
                names.append(row.get("name_value", ""))
            found = _normalise_hosts(names)
            hosts |= found
            if cache:
                cache.set_source(cache_key, sorted(found))
            log.info("crt.sh %s: %d hosts", base, len(found))
        except Exception as exc:
            log.warning("crt.sh %s failed: %s", base, exc)
    return hosts


def discover_hackertarget(cache, timeout, limiter) -> Set[str]:
    hosts: Set[str] = set()
    for base in config.BASE_DOMAINS:
        cache_key = f"hackertarget::{base}"
        cached = cache.get_source(cache_key) if cache else None
        if cached is not None:
            hosts |= set(cached)
            continue
        try:
            limiter.wait("api.hackertarget.com")
            resp = requests.get(
                config.HACKERTARGET_URL.format(domain=base),
                timeout=timeout, headers={"User-Agent": config.USER_AGENT},
            )
            resp.raise_for_status()
            body = resp.text.strip()
            if "API count exceeded" in body or "error" in body.lower():
                raise RuntimeError(body[:120])
            names = [line.split(",")[0] for line in body.splitlines() if line]
            found = _normalise_hosts(names)
            hosts |= found
            if cache:
                cache.set_source(cache_key, sorted(found))
            log.info("hackertarget %s: %d hosts", base, len(found))
        except Exception as exc:
            log.warning("hackertarget %s failed: %s", base, exc)
    return hosts


def discover_certspotter(cache, timeout, limiter) -> Set[str]:
    hosts: Set[str] = set()
    for base in config.BASE_DOMAINS:
        cache_key = f"certspotter::{base}"
        cached = cache.get_source(cache_key) if cache else None
        if cached is not None:
            hosts |= set(cached)
            continue
        try:
            data = _get_json(
                config.CERTSPOTTER_URL.format(domain=base), timeout, limiter, "certspotter"
            )
            names = []
            for row in data:
                names.extend(row.get("dns_names", []) or [])
            found = _normalise_hosts(names)
            hosts |= found
            if cache:
                cache.set_source(cache_key, sorted(found))
            log.info("certspotter %s: %d hosts", base, len(found))
        except Exception as exc:
            log.warning("certspotter %s failed: %s", base, exc)
    return hosts


def discover_urlscan(cache, timeout, limiter) -> Set[str]:
    hosts: Set[str] = set()
    for base in config.BASE_DOMAINS:
        cache_key = f"urlscan::{base}"
        cached = cache.get_source(cache_key) if cache else None
        if cached is not None:
            hosts |= set(cached)
            continue
        try:
            data = _get_json(config.URLSCAN_URL.format(domain=base), timeout, limiter, "urlscan.io")
            names = []
            for row in data.get("results", []) if isinstance(data, dict) else []:
                page = row.get("page", {}) or {}
                names.append(page.get("domain", ""))
                names.append(page.get("apexDomain", ""))
            found = _normalise_hosts(names)
            hosts |= found
            if cache:
                cache.set_source(cache_key, sorted(found))
            log.info("urlscan %s: %d hosts", base, len(found))
        except Exception as exc:
            log.warning("urlscan %s failed: %s", base, exc)
    return hosts


def discover_anubis(cache, timeout, limiter) -> Set[str]:
    hosts: Set[str] = set()
    for base in config.BASE_DOMAINS:
        cache_key = f"anubis::{base}"
        cached = cache.get_source(cache_key) if cache else None
        if cached is not None:
            hosts |= set(cached)
            continue
        try:
            data = _get_json(config.ANUBIS_URL.format(domain=base), timeout, limiter, "jldc.me")
            found = _normalise_hosts(data if isinstance(data, list) else [])
            hosts |= found
            if cache:
                cache.set_source(cache_key, sorted(found))
            log.info("anubis %s: %d hosts", base, len(found))
        except Exception as exc:
            log.warning("anubis %s failed: %s", base, exc)
    return hosts


def discover_wayback(cache, timeout, limiter) -> Set[str]:
    hosts: Set[str] = set()
    for base in config.BASE_DOMAINS:
        cache_key = f"wayback::{base}"
        cached = cache.get_source(cache_key) if cache else None
        if cached is not None:
            hosts |= set(cached)
            continue
        try:
            data = _get_json(config.WAYBACK_URL.format(domain=base), timeout, limiter, "web.archive.org")
            # CDX returns [["original"], ["http://sub.base/..."], ...]; skip header.
            names = []
            for row in (data[1:] if isinstance(data, list) else []):
                url = row[0] if isinstance(row, list) and row else ""
                names.append(host_of(url))
            found = _normalise_hosts(names)
            hosts |= found
            if cache:
                cache.set_source(cache_key, sorted(found))
            log.info("wayback %s: %d hosts", base, len(found))
        except Exception as exc:
            log.warning("wayback %s failed: %s", base, exc)
    return hosts


# Registry of passive sources: name -> callable(cache, timeout, limiter) -> hosts
PASSIVE_SOURCES: Dict[str, Callable] = {
    "crtsh": discover_crtsh,
    "hackertarget": discover_hackertarget,
    "certspotter": discover_certspotter,
    "urlscan": discover_urlscan,
    "anubis": discover_anubis,
    "wayback": discover_wayback,
}


def passive_discovery(
    cache: Optional[Cache],
    timeout: float = config.DEFAULT_HTTP_TIMEOUT,
    enabled: Optional[List[str]] = None,
) -> Dict[str, Set[str]]:
    """Run each enabled passive source. Returns host -> set(source names)."""
    limiter = RateLimiter(config.SOURCE_MIN_INTERVAL)
    names = enabled if enabled is not None else list(PASSIVE_SOURCES)
    host_sources: Dict[str, Set[str]] = {}
    for name in names:
        fn = PASSIVE_SOURCES.get(name)
        if fn is None:
            log.warning("unknown passive source %r, skipping", name)
            continue
        try:
            for host in fn(cache, timeout, limiter):
                host_sources.setdefault(host, set()).add(name)
        except Exception as exc:  # defensive: a source must never kill the run
            log.warning("passive source %s crashed: %s", name, exc)
    return host_sources
