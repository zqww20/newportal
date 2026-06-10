"""Bonfire/Euna Canadian procurement-portal discovery toolkit.

This package discovers candidate ``[slug].bonfirehub.ca`` / ``.com`` subdomains
from several sources, verifies them via DNS (the core primitive: these domains
do NOT use wildcard DNS, so a resolving subdomain is a real portal and an
NXDOMAIN is a clean negative), confirms over HTTP that each resolver is a live
Bonfire/Euna portal, classifies it as Canadian / needs-review, and emits a CSV.

See ``README.md`` for the full pipeline and the slug-variant rules.
"""

__version__ = "1.0.0"
