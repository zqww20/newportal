"""Central configuration: defaults, domains, markers, reference constants.

Everything tunable lives here so the rest of the code stays declarative.
CLI flags in ``bonfire_discover.py`` override the runtime values.
"""

from __future__ import annotations

# --- Target domains -------------------------------------------------------
# Bonfire / Euna procurement portals live at [slug].bonfirehub.{ca,com}.
BASE_DOMAINS = ("bonfirehub.ca", "bonfirehub.com")
TLDS = ("ca", "com")

# --- Concurrency / politeness --------------------------------------------
DEFAULT_CONCURRENCY = 20          # global cap on in-flight DNS+HTTP work
DEFAULT_DNS_TIMEOUT = 5.0         # seconds per DNS query
DEFAULT_HTTP_TIMEOUT = 12.0       # seconds per HTTP request
DEFAULT_DNS_RETRIES = 2           # retries on *soft* DNS failures (timeouts)
DEFAULT_HTTP_RETRIES = 2          # retries on transient HTTP failures
# Minimum seconds between requests to the same *source* host (crt.sh, etc.).
SOURCE_MIN_INTERVAL = 1.5
# Minimum seconds between HTTP probes to the same portal host.
PORTAL_MIN_INTERVAL = 0.0

USER_AGENT = (
    "bonfire-portal-discovery/1.0 "
    "(+https://example.org/bonfire-discovery; research/inventory tool)"
)

# --- Cache TTLs (seconds) -------------------------------------------------
DNS_CACHE_TTL = 30 * 24 * 3600     # resolved / nxdomain results are stable
HTTP_CACHE_TTL = 14 * 24 * 3600    # portal content changes slowly
SOURCE_CACHE_TTL = 24 * 3600       # discovery-source responses, refresh daily
DEFAULT_CACHE_PATH = ".bonfire_cache.sqlite3"

# --- Portal confirmation --------------------------------------------------
# Paths to try, in order, when confirming a resolver is a real portal.
PORTAL_PATHS = ("/portal/", "/")

# STRONG markers: presence of any one confirms a Bonfire/Euna portal.
STRONG_PORTAL_MARKERS = (
    "bonfirehub",
    "powered by bonfire",
    "bonfire interactive",
    "gobonfire",
    "euna solutions",
    "bonfire portal",
    "bonfirecdn",
)
# WEAK markers: procurement-ish text that is suggestive but not conclusive on
# its own (other e-procurement systems use the same words). Two weak markers,
# or one weak marker together with a Bonfire asset reference, count as a hit.
WEAK_PORTAL_MARKERS = (
    "public opportunities",
    "vendor registration",
    "open opportunities",
    "request for proposal",
    "submit a proposal",
    "procurement portal",
)

# Hosts that mean "this is the marketing site / a parked redirect, not a
# tenant portal". If an HTTP probe ends up here, the candidate is NOT a portal.
MARKETING_HOSTS = (
    "bonfirehub.ca",
    "www.bonfirehub.ca",
    "bonfirehub.com",
    "www.bonfirehub.com",
    "gobonfire.com",
    "www.gobonfire.com",
    "euna.com",
    "www.euna.com",
    "eunasolutions.com",
    "www.eunasolutions.com",
)

# --- Discovery sources ----------------------------------------------------
CRTSH_URL = "https://crt.sh/?q=%25.{domain}&output=json"
HACKERTARGET_URL = "https://api.hackertarget.com/hostsearch/?q={domain}"
CERTSPOTTER_URL = (
    "https://api.certspotter.com/v1/issuances"
    "?domain={domain}&include_subdomains=true&expand=dns_names"
)
URLSCAN_URL = "https://urlscan.io/api/v1/search/?q=domain:{domain}&size=10000"
ANUBIS_URL = "https://jldc.me/anubis/subdomains/{domain}"
WAYBACK_URL = (
    "https://web.archive.org/cdx/search/cdx"
    "?url=*.{domain}&output=json&fl=original&collapse=urlkey&limit=50000"
)

# Statistics Canada census-subdivision population file (2021 Census, table
# 98-10-0002).  If it cannot be fetched/parsed we fall back to a baked-in list
# of municipalities over 20k (see reference_data.MUNICIPALITIES_OVER_20K).
STATCAN_CSD_URL = (
    "https://www12.statcan.gc.ca/census-recensement/2021/dp-pd/prof/"
    "details/download-telecharger/comp/GetFile.cfm"
    "?Lang=E&FILETYPE=CSV&GEONO=001"
)

# --- Output ---------------------------------------------------------------
DEFAULT_OUTPUT_CSV = "canadian_bonfire_portals.csv"
CSV_COLUMNS = (
    "portal_url",
    "slug",
    "tld",
    "org_name",
    "province",
    "classification",
    "discovery_source",
    "verified_at",
)

CLASS_CANADA = "canada"
CLASS_REVIEW = "needs_review"
