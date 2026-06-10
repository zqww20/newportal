# Canadian Bonfire / Euna Procurement Portal Discovery

A Python CLI that discovers, verifies, and geo-classifies Canadian
**Bonfire/Euna** procurement portals. Bonfire tenants live at
`[slug].bonfirehub.ca` and `[slug].bonfirehub.com`.

> ⚠️ **Read this first.** The output is a list of **discovered** portals, not an
> authoritative registry. **Completeness is not guaranteed** — discovery depends
> on public sources and on guessing tenant slugs, so real portals can be missed.
> Rows classified **`needs_review`** are *not* confidently Canadian and **must be
> checked by a human** before use. Rows flagged `http_unverified` / `http_skipped`
> in the `reasons` column were **not** confirmed as live portals (no HTTP egress
> at run time) and should also be verified.

---

## The core idea: DNS as ground truth

These domains **do not use wildcard DNS** (verified). That gives us a clean,
cheap verification primitive:

| DNS result for `slug.bonfirehub.{ca,com}` | Meaning                  |
| ----------------------------------------- | ------------------------ |
| Resolves (A/AAAA record)                  | A **real** portal host   |
| `NXDOMAIN`                                 | A **clean negative**     |
| Timeout / SERVFAIL                         | Undetermined (retried)   |

Everything else in the pipeline exists to (a) generate good candidate slugs and
(b) confirm that a resolving host is really a live Bonfire portal in Canada.

## Pipeline

```
 discover candidates ─▶ DNS verify ─▶ HTTP confirm portal ─▶ geo-classify ─▶ CSV + summary
   (union, dedupe)      (NXDOMAIN=    (drop parked/marketing  (canada /
                         negative)     redirects, get org)     needs_review)
```

1. **Discover** candidate subdomains from several sources, union + dedupe:
   - **Certificate Transparency** via [crt.sh] (`%.bonfirehub.ca` / `.com`).
     Most certs are wildcards, so this source alone is incomplete — expected;
     it is one input of several.
   - **Passive DNS / CT / archives** that need no API key: [hackertarget]
     hostsearch, [certspotter] issuances, [urlscan.io], Anubis ([jldc.me]), and
     the Wayback Machine CDX index. Missing keys / non-responses are skipped.
   - **Slug generation** from Canadian organisation names (below).
2. **DNS-verify** every candidate against **both** `.ca` and `.com`; keep
   resolvers, discard `NXDOMAIN`.
3. **HTTP-confirm**: GET `https://<host>/portal/` then `https://<host>/`. Confirm
   a Bonfire/Euna marker is present and that it did not just redirect to the
   marketing site; otherwise drop it. Extract the org name and Canada signals.
4. **Geo-classify** each confirmed portal as `canada` or `needs_review`.
5. **Output** `canadian_bonfire_portals.csv` + a console summary.

## Slug generation — organisation sources

Names that seed slug generation come from:

- **Canadian municipalities** — the tool first tries to fetch the Statistics
  Canada census-subdivision list (`--statcan-url` to point at the current CSV).
  If that is unfetchable/unparseable, it **falls back to a baked-in list of
  municipalities over ~20k population** across every province and territory.
- **Curated public bodies** (these also back the geo reference set): Canadian
  port authorities, health authorities & hospitals, universities / colleges /
  CEGEPs, transit agencies, school boards, police / water / utility / regional
  boards, public libraries, airport authorities, crown corporations, First
  Nations & tribal councils, conservation authorities, BC regional districts,
  and housing authorities.
- **Your own names/slugs** via `--names-file` and `--slug-file` (see
  *Maximizing recall* below) — the simplest way to widen coverage.

## Slug variant rules

For each organisation name, the generator (`bonfire/slugs.py`) produces a small,
de-duplicated family of DNS-valid slugs. Using *Halifax Regional Municipality*:

| Rule | Description                                       | Example                          |
| ---- | ------------------------------------------------- | -------------------------------- |
| 1    | all words joined, no separator                    | `halifaxregionalmunicipality`    |
| 2    | all words joined with hyphens                     | `halifax-regional-municipality`  |
| 3    | acronym of all words                              | `hrm`                            |
| 4    | "core" words (generic terms removed), joined      | `halifax`                        |
| 5    | core words joined with hyphens                    | `halifax`                        |
| 6    | first core word only                              | `halifax`                        |
| 7    | first two core words joined                       | `halifaxregional`                |
| 8    | acronym of core words                             | `hrm`                            |
| 9    | municipality forms (municipalities only)          | `cityofhalifax`, `halifaxregion` |
| 10   | university forms (education only)                 | `ualberta`, `yorku`, `ubc`       |
| 11   | aliases expanded through the same rules           | `portofhalifax` (Port of Halifax)|
| 12   | manual table for well-known web slugs             | `utoronto`, `uoft`, `nsha`, `ttc`|

*Core* = the name with generic words removed (of, the, city, town, regional,
municipality, authority, board, health, services, …). Slugs shorter than 2 or
longer than 63 chars, or not matching `^[a-z0-9-]+$`, are discarded; each org is
capped at `--max-variants` (default 14), canonical short forms first.

## Geo-classification

Each confirmed portal is `canada` or `needs_review` (never silently dropped).

- **Strong** (any one ⇒ `canada`): the resolving slug was generated from a known
  Canadian body; the extracted org name matches the Canadian place/institution
  reference set; or a contact email ends in `.gc.ca`.
- **Weighted** (sum ≥ 3 ⇒ `canada`): province name in org name (+2) or page text
  (+1); a `.ca` contact email (+2); a Canadian phone **area code** (+2); the word
  "Canada" in the name (+2) or text (+1); the `.ca` **TLD (+1, weak)**.
- **TLD is never decisive on its own** — `.ca` alone (no other signal) stays
  `needs_review`. Anything not confidently Canadian is `needs_review`.

## Output

`canadian_bonfire_portals.csv` with the required columns:

```
portal_url, slug, tld, org_name, province, classification, discovery_source, verified_at
```

A diagnostic `reasons` column is appended (disable with `--no-reasons`) so you
can see *why* each row was classified and whether HTTP confirmation succeeded.

The console summary reports: candidates tested, resolved, confirmed portals,
http-unverified (kept), non-portals dropped, and the canada / needs_review split.

## Install & run

```bash
pip install -r requirements.txt

# Full run (attempts StatCan + all passive sources + slug generation)
python bonfire_discover.py

# Offline-friendly: skip StatCan fetch, use the baked-in municipality list
python bonfire_discover.py --no-statcan

# If the environment has no HTTP egress (DNS only): skip portal confirmation.
# Resolvers are kept and geo-classified, flagged http_skipped for human review.
python bonfire_discover.py --no-http
```

Useful flags (`--help` for all): `--out`, `--concurrency` (default 20),
`--dns-timeout` / `--http-timeout`, `--resolvers 1.1.1.1,8.8.8.8`,
`--sources crtsh hackertarget certspotter urlscan anubis wayback`,
`--names-file FILE`, `--slug-file FILE`, `--statcan-url URL`,
`--slugs-only` / `--passive-only`, `--strict-http` (drop anything not
HTTP-confirmed), `--max-variants`, `--limit` (debug), `--no-cache`, `-v` / `-q`.

## Maximizing recall

Discovery is precision-first by default. To find as many portals as possible,
in rough order of impact:

1. **Run on an open network.** crt.sh / hackertarget / certspotter / urlscan /
   anubis / wayback return real subdomains directly — no guessing. (In a locked
   -down environment these are blocked and contribute nothing; slug generation
   carries the run.)
2. **Pour in more names** — the highest-leverage local lever:
   ```bash
   # one org per line; optional ", PROV"
   python bonfire_discover.py --names-file my_orgs.txt
   ```
   Each name is expanded through the slug-variant rules. Add municipalities,
   hospitals, libraries, airports, First Nations, crown corps, etc. A bundled
   ~1,050-name starter list spanning every public-sector category ships at
   `data/canadian_public_orgs.txt`:
   ```bash
   python bonfire_discover.py --names-file data/canadian_public_orgs.txt
   ```
3. **Test raw slugs directly** (bypass name→slug generation):
   ```bash
   python bonfire_discover.py --slug-file my_slugs.txt   # one slug per line
   ```
   Good for brute-forcing a wordlist of place names / abbreviations against
   both TLDs — cheap because there is no wildcard DNS.
4. **Unlock all municipalities** with a working StatCan CSV:
   `--statcan-url "<current census-subdivision CSV>"` (drops the 20k threshold
   to every census subdivision). Or extend `MUNICIPALITIES_ADDITIONAL` /
   `CURATED_COLLECTIONS` in `bonfire/reference_data.py` — both flow automatically
   into slug generation *and* the geo classifier.
5. **Raise `--max-variants`** if you add orgs with unusual slug conventions
   (the default 14 rarely binds for normal names).

Re-runs are cheap (DNS results are cached), so iterate: widen inputs → re-run →
review the new rows.

## Engineering notes

- **Concurrency**: threaded DNS + HTTP with a configurable cap (default 20),
  per-host timeouts, and bounded retries (soft DNS failures and 5xx only).
- **Politeness**: a minimum interval between calls to each discovery source.
- **Caching**: results persist to a SQLite cache (`--cache-path`,
  `.bonfire_cache.sqlite3`) so re-runs are cheap; DNS verdicts and confirmed
  pages are written incrementally (an interrupted run keeps its progress).
  Soft failures (timeouts, blocks, network errors) are **not** cached, so they
  get retried on the next run.
- **Resilience**: every discovery source and the StatCan fetch are isolated —
  any one failing is logged and the run continues.
- A `403` / `401` / `429` / `5xx` HTTP response is treated as *undetermined*
  (a block, not proof of "not a portal"), so a blocked probe never drops a real
  portal.

## Tests

```bash
python tests/test_offline.py     # 14 network-free tests
```

They cover slug rules, portal-marker detection, org-name and signal extraction,
the full HTTP confirmation flow (mocked: live / marketing-redirect / non-portal /
network-error / block), and geo scoring (known org, signals-only, TLD-not-
decisive, non-Canadian → review, `.gc.ca` strong).

## Layout

```
bonfire_discover.py        CLI + orchestration
bonfire/
  config.py                constants, domains, markers, TTLs
  cache.py                 SQLite cache (dns / http / source)
  concurrency.py           rate limiter + host helper
  dns_verify.py            DNS primitive (NXDOMAIN-aware)
  http_verify.py           portal confirmation + extraction
  discovery.py             crt.sh / hackertarget / certspotter
  slugs.py                 slug-variant generation (rules above)
  orgsources.py            StatCan fetch + fallback + curated orgs
  reference_data.py        baked-in Canadian reference set
  geo.py                   canada / needs_review classifier
tests/test_offline.py      network-free unit tests
requirements.txt
```

## Caveats

- **Not exhaustive.** Slugs are guessed and CT logs are dominated by wildcards;
  some real portals will not be found. Re-run as sources and the cache evolve.
- **Slug collisions** (e.g. `richmond` → Richmond BC vs Richmond Hill ON) are
  kept, not dropped; the province is left blank and flagged `province_ambiguous`.
- **`needs_review` means review.** Treat it — and any `http_unverified` row — as
  a lead to confirm by hand, not a verified result.

[crt.sh]: https://crt.sh
[hackertarget]: https://hackertarget.com/
[certspotter]: https://sslmate.com/certspotter/
[urlscan.io]: https://urlscan.io/
[jldc.me]: https://jldc.me/
