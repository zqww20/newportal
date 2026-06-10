"""HTTP confirmation that a resolving host is a live Bonfire/Euna portal.

For each resolver we try ``https://<host>/portal/`` then ``https://<host>/``.
A host is a portal iff the fetched page shows a strong Bonfire/Euna marker (or
two weaker procurement markers) AND did not just redirect to the marketing
site.  We also pull the org name and Canada-relevant signals (contact emails,
phone area codes, province mentions) out of the page for the geo step.

``is_portal`` is tri-state:
  * ``True``  -> confirmed portal
  * ``False`` -> reached a page, but it is parked / a marketing redirect
  * ``None``  -> could not reach it at all (network/TLS error); undetermined
"""

from __future__ import annotations

import logging
import re
import threading
from dataclasses import dataclass, field
from typing import List, Optional

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from . import config
from .cache import Cache
from .concurrency import RateLimiter, host_of

try:  # BeautifulSoup is preferred but the module degrades to regex without it.
    from bs4 import BeautifulSoup
    _HAVE_BS4 = True
except Exception:  # pragma: no cover
    _HAVE_BS4 = False

log = logging.getLogger("bonfire.http")

# Status codes that indicate a block / transient failure rather than proof that
# the host is not a portal. These keep the candidate "undetermined", not dropped.
_BLOCK_STATUSES = frozenset({401, 403, 407, 408, 425, 429, 500, 502, 503, 504})

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?:\+?1[\s.\-]?)?\(?([2-9]\d{2})\)?[\s.\-]?\d{3}[\s.\-]?\d{4}")
_TITLE_STRIP = re.compile(
    r"\b(opportunities|public opportunities|open opportunities|home|bonfire|"
    r"euna|procurement portal|portal|powered by bonfire)\b",
    re.IGNORECASE,
)
_WS_RE = re.compile(r"\s+")


@dataclass
class HttpResult:
    host: str
    url: Optional[str] = None          # path that produced the verdict
    final_url: Optional[str] = None    # after redirects
    status_code: Optional[int] = None
    is_portal: Optional[bool] = None
    org_name: str = ""
    emails: List[str] = field(default_factory=list)
    phone_area_codes: List[str] = field(default_factory=list)
    text_sample: str = ""
    reason: str = ""
    from_cache: bool = False

    def to_payload(self) -> dict:
        return {
            "host": self.host,
            "url": self.url,
            "final_url": self.final_url,
            "status_code": self.status_code,
            "is_portal": self.is_portal,
            "org_name": self.org_name,
            "emails": self.emails,
            "phone_area_codes": self.phone_area_codes,
            "text_sample": self.text_sample,
            "reason": self.reason,
        }

    @classmethod
    def from_payload(cls, host: str, payload: dict) -> "HttpResult":
        return cls(
            host=host,
            url=payload.get("url"),
            final_url=payload.get("final_url"),
            status_code=payload.get("status_code"),
            is_portal=payload.get("is_portal"),
            org_name=payload.get("org_name", ""),
            emails=payload.get("emails", []),
            phone_area_codes=payload.get("phone_area_codes", []),
            text_sample=payload.get("text_sample", ""),
            reason=payload.get("reason", ""),
            from_cache=True,
        )


def _build_session(retries: int) -> requests.Session:
    s = requests.Session()
    retry = Retry(
        total=retries,
        connect=retries,
        read=retries,
        backoff_factor=0.5,
        status_forcelist=(502, 503, 504),
        allowed_methods=frozenset({"GET", "HEAD"}),
    )
    adapter = HTTPAdapter(max_retries=retry, pool_maxsize=config.DEFAULT_CONCURRENCY)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    s.headers.update({"User-Agent": config.USER_AGENT, "Accept": "text/html,*/*"})
    return s


_session_local = threading.local()


def _get_session(retries: int) -> requests.Session:
    s = getattr(_session_local, "session", None)
    if s is None:
        s = _build_session(retries)
        _session_local.session = s
    return s


def confirm_portal(
    host: str,
    cache: Optional[Cache] = None,
    timeout: float = config.DEFAULT_HTTP_TIMEOUT,
    retries: int = config.DEFAULT_HTTP_RETRIES,
    rate_limiter: Optional[RateLimiter] = None,
) -> HttpResult:
    """Probe ``host`` over HTTPS and decide whether it is a Bonfire portal."""
    cache_key = f"portal::{host}"
    if cache is not None:
        cached = cache.get_http(cache_key)
        if cached is not None:
            return HttpResult.from_payload(host, cached)

    result = _probe(host, timeout, retries, rate_limiter)

    # Cache only determinate verdicts (reachable pages). Network failures stay
    # uncached so a later run with working egress can retry them.
    if cache is not None and result.is_portal is not None:
        cache.set_http(cache_key, result.to_payload())
    return result


def _probe(host, timeout, retries, rate_limiter) -> HttpResult:
    session = _get_session(retries)
    last_network_reason = ""
    last_non_portal: Optional[HttpResult] = None
    for path in config.PORTAL_PATHS:
        url = f"https://{host}{path}"
        if rate_limiter is not None:
            rate_limiter.wait(host)
        try:
            resp = session.get(url, timeout=timeout, allow_redirects=True)
        except requests.RequestException as exc:
            last_network_reason = f"{type(exc).__name__}: {exc}"
            continue

        # Auth/rate-limit/proxy-block/server-error responses do NOT prove the
        # host is a non-portal — they are blocks, not disproof. Treat them as
        # undetermined (so the candidate is kept for review, not dropped).
        if resp.status_code in _BLOCK_STATUSES:
            last_network_reason = f"http_{resp.status_code}"
            continue

        final_host = host_of(resp.url)
        html = resp.text or ""

        # Redirected onto the marketing site -> not a tenant portal.
        if final_host in config.MARKETING_HOSTS and final_host != host:
            return HttpResult(
                host=host, url=url, final_url=resp.url, status_code=resp.status_code,
                is_portal=False, reason=f"redirect_to_marketing:{final_host}",
            )

        verdict, reason = _looks_like_portal(html, resp.url)
        if verdict:
            org = _extract_org_name(html)
            emails, acodes = _extract_signals(html)
            return HttpResult(
                host=host, url=url, final_url=resp.url, status_code=resp.status_code,
                is_portal=True, org_name=org, emails=emails, phone_area_codes=acodes,
                text_sample=_text_sample(html), reason=reason,
            )
        # Reached a page but it is not a portal; try the next path before giving up.
        last_non_portal = HttpResult(
            host=host, url=url, final_url=resp.url, status_code=resp.status_code,
            is_portal=False, reason=reason or "no_portal_markers",
        )

    # A reached-but-not-a-portal verdict is definite and beats an earlier
    # network error on the other path. Only return "undetermined" (None) when
    # no path ever produced a usable page.
    if last_non_portal is not None:
        return last_non_portal
    return HttpResult(host=host, is_portal=None, reason=last_network_reason or "unreachable")


def _looks_like_portal(html: str, final_url: str):
    low = html.lower()
    for marker in config.STRONG_PORTAL_MARKERS:
        if marker in low:
            return True, f"strong_marker:{marker}"
    # Bonfire serves tenant assets from *.bonfirehub.* — an asset reference is
    # itself a strong signal even without prose markers.
    if "bonfirehub" in low or ".bonfire" in low:
        return True, "asset_reference:bonfirehub"
    weak_hits = [m for m in config.WEAK_PORTAL_MARKERS if m in low]
    if len(weak_hits) >= 2:
        return True, "weak_markers:" + ",".join(weak_hits[:2])
    return False, "no_portal_markers"


def _soup(html: str):
    if _HAVE_BS4:
        return BeautifulSoup(html, "html.parser")
    return None


def _extract_org_name(html: str) -> str:
    soup = _soup(html)
    candidates: List[str] = []
    if soup is not None:
        og = soup.find("meta", attrs={"property": "og:site_name"})
        if og and og.get("content"):
            candidates.append(og["content"])
        if soup.title and soup.title.string:
            candidates.append(soup.title.string)
        h1 = soup.find(["h1", "h2"])
        if h1 and h1.get_text(strip=True):
            candidates.append(h1.get_text(strip=True))
        logo = soup.find("img", alt=True)
        if logo and logo.get("alt"):
            candidates.append(logo["alt"])
    else:  # regex fallback
        m = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
        if m:
            candidates.append(m.group(1))

    for raw in candidates:
        name = _clean_org_name(raw)
        if name and len(name) >= 3:
            return name
    return ""


def _clean_org_name(raw: str) -> str:
    txt = _WS_RE.sub(" ", raw or "").strip()
    # Split on common separators between org name and site descriptor.
    parts = re.split(r"\s*[|\-–—:•]\s*", txt)
    parts = [p for p in parts if p and not _TITLE_STRIP.fullmatch(p.strip())]
    # Prefer the longest meaningful chunk that is not pure boilerplate.
    parts.sort(key=len, reverse=True)
    for p in parts:
        cleaned = _TITLE_STRIP.sub("", p).strip(" -–—|:•")
        cleaned = _WS_RE.sub(" ", cleaned).strip()
        if cleaned and len(cleaned) >= 3:
            return cleaned
    cleaned = _TITLE_STRIP.sub("", txt).strip(" -–—|:•")
    return _WS_RE.sub(" ", cleaned).strip()


def _extract_signals(html: str):
    soup = _soup(html)
    text = soup.get_text(" ", strip=True) if soup is not None else html
    emails = sorted({m.group(0).lower() for m in _EMAIL_RE.finditer(text)})
    # Keep emails that look like real contact addresses, drop asset noise.
    emails = [e for e in emails if not e.endswith((".png", ".jpg", ".gif", ".svg"))]
    area_codes = sorted({m.group(1) for m in _PHONE_RE.finditer(text)})
    return emails[:25], area_codes[:25]


def _text_sample(html: str, limit: int = 4000) -> str:
    soup = _soup(html)
    text = soup.get_text(" ", strip=True) if soup is not None else re.sub(r"<[^>]+>", " ", html)
    return _WS_RE.sub(" ", text)[:limit]
