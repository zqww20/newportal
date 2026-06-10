"""DNS verification — the core primitive.

These domains do NOT use wildcard DNS, so:
  * a subdomain that resolves (A/AAAA)  -> a REAL portal candidate
  * a subdomain that returns NXDOMAIN   -> a clean negative

We distinguish NXDOMAIN (authoritative "does not exist") from soft failures
(timeout / SERVFAIL / no nameservers).  Only NXDOMAIN and NoAnswer are treated
as definitive negatives; soft failures return ``error`` and are retried and
*not* cached, so they get another chance on the next run.
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field
from typing import List, Optional

import dns.exception
import dns.resolver

from . import config
from .cache import Cache

log = logging.getLogger("bonfire.dns")

# Verdict constants.
RESOLVED = "resolved"
NXDOMAIN = "nxdomain"
NO_ANSWER = "no_answer"
ERROR = "error"

_thread_local = threading.local()


def _get_resolver(timeout: float, nameservers: Optional[List[str]]) -> dns.resolver.Resolver:
    """One resolver per thread (dnspython resolvers are not meant to be shared)."""
    res = getattr(_thread_local, "resolver", None)
    if res is None:
        res = dns.resolver.Resolver(configure=True)
        if nameservers:
            res.nameservers = nameservers
        res.timeout = timeout
        res.lifetime = timeout
        _thread_local.resolver = res
    return res


@dataclass
class DnsResult:
    host: str
    status: str
    ips: List[str] = field(default_factory=list)
    from_cache: bool = False

    @property
    def resolves(self) -> bool:
        return self.status in (RESOLVED, NO_ANSWER)


def resolve_host(
    host: str,
    cache: Optional[Cache] = None,
    timeout: float = config.DEFAULT_DNS_TIMEOUT,
    retries: int = config.DEFAULT_DNS_RETRIES,
    nameservers: Optional[List[str]] = None,
) -> DnsResult:
    """Resolve a single host, using/refreshing the cache where possible."""
    if cache is not None:
        cached = cache.get_dns(host)
        if cached is not None:
            return DnsResult(host, cached["status"], cached.get("ips", []), from_cache=True)

    status, ips = _query(host, timeout, retries, nameservers)

    # Only cache definitive verdicts; let soft errors retry next run.
    if cache is not None and status in (RESOLVED, NXDOMAIN, NO_ANSWER):
        cache.set_dns(host, status, ips)

    return DnsResult(host, status, ips)


def _query(host, timeout, retries, nameservers):
    last_soft_error = None
    for attempt in range(retries + 1):
        res = _get_resolver(timeout, nameservers)
        try:
            answer = res.resolve(host, "A", raise_on_no_answer=False)
            ips = [r.address for r in answer] if answer.rrset is not None else []
            if ips:
                return RESOLVED, ips
            # No A record — try AAAA before concluding.
            answer6 = res.resolve(host, "AAAA", raise_on_no_answer=False)
            ips6 = [r.address for r in answer6] if answer6.rrset is not None else []
            if ips6:
                return RESOLVED, ips6
            # The name exists in DNS but carries no address record.
            return NO_ANSWER, []
        except dns.resolver.NXDOMAIN:
            return NXDOMAIN, []
        except dns.resolver.NoAnswer:
            return NO_ANSWER, []
        except (dns.resolver.NoNameservers, dns.exception.Timeout) as exc:
            last_soft_error = exc
            if attempt < retries:
                time.sleep(0.4 * (attempt + 1))
            continue
        except dns.exception.DNSException as exc:
            last_soft_error = exc
            break
    log.debug("soft DNS failure for %s: %s", host, last_soft_error)
    return ERROR, []
