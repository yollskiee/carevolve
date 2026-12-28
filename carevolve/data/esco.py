"""Download ESCO's own classification of each skill, once, and keep it in data/external/.

ESCO (European Skills, Competences, Qualifications and Occupations) is published by the
European Commission and may be reused free of charge with acknowledgement
(Commission Decision 2011/833/EU). Source: https://esco.ec.europa.eu, API v1.

For every skill URI it stores: the ESCO title and description, skill type (skill or knowledge),
reuse level (transversal / cross-sector / sector-specific / occupation-specific), the collections
it belongs to (e.g. Language, Digital skills), and its path up the ESCO hierarchy
(e.g. SQL -> software and applications development and analysis -> ICT -> knowledge).
"""
import json
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from carevolve.config import ROOT

API = "https://ec.europa.eu/esco/api/resource/{kind}?"
ESCO_FILE = ROOT / "data" / "external" / "esco_skills_it.csv"
_concepts = {}


# Newest ESCO release first. Some skills ADEM used were merged or removed in later releases,
# so if a skill is not found we ask for it in older releases.
VERSIONS = [None, "v1.2.0", "v1.1.2", "v1.1.0"]


def _get(kind, uri, version=None, tries=3):
    """One API call. Returns None if ESCO does not have it (404) or keeps failing (5xx)."""
    q = {"uri": uri, "language": "en"}
    if version:
        q["selectedVersion"] = version
    url = API.format(kind=kind) + urllib.parse.urlencode(q)
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=30) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
        except (urllib.error.URLError, TimeoutError):
            pass
        time.sleep(2 * (i + 1))
    return None


def _path(concept_uri, version):
    """Titles from a hierarchy concept up to the ESCO root (leaf first)."""
    titles, uri = [], concept_uri
    while uri:
        if (uri, version) not in _concepts:
            c = _get("concept", uri, version) or (version and _get("concept", uri)) or {"_links": {}}
            b = c["_links"].get("broaderConcept") or []
            _concepts[(uri, version)] = (c.get("title", ""), b[0]["uri"] if b else None)
        title, uri = _concepts[(uri, version)]
        titles.append(title)
    return titles


def _skill(uri):
    for version in VERSIONS:
        d = _get("skill", uri, version)
        if d:
            break
    else:
        return {"skill_uri": uri, "esco_version": "not found"}
    L = d["_links"]
    titles = lambda k: [x.get("title", "") for x in L.get(k, [])]
    hier = L.get("broaderHierarchyConcept") or []
    path = _path(hier[0]["uri"], version) if hier else []
    desc = (d.get("description", {}).get("en", {}) or {}).get("literal", "")
    return {"skill_uri": uri, "esco_version": version or "latest", "esco_title": d.get("title", ""), "skill_type": "; ".join(titles("hasSkillType")),
            "reuse_level": "; ".join(titles("hasReuseLevel")),
            "collections": "; ".join(t for t in titles("isInScheme") if t not in ("ESCO skills", "ESCO member skills")),
            "broader_skill": "; ".join(titles("broaderSkill")),
            "esco_root": path[-1] if path else "", "esco_level1": path[-2] if len(path) > 1 else "",
            "esco_leaf_group": path[0] if path else "", "esco_path": " > ".join(reversed(path)),
            "description": desc[:400]}


def load_esco(uris, refresh=False, workers=6):
    """Return the ESCO table for these URIs; download only what is not already saved."""
    have = pd.read_csv(ESCO_FILE, keep_default_na=False) if ESCO_FILE.exists() and not refresh else pd.DataFrame()
    todo = sorted(set(uris) - set(have.get("skill_uri", [])))
    if todo:
        print(f"Downloading {len(todo):,} skills from the ESCO API (one time only)...")
        with ThreadPoolExecutor(workers) as ex:
            new = pd.DataFrame(list(ex.map(_skill, todo)))
        have = pd.concat([have, new], ignore_index=True)
        ESCO_FILE.parent.mkdir(parents=True, exist_ok=True)
        have.sort_values("esco_title").to_csv(ESCO_FILE, index=False)
    return have[have.skill_uri.isin(set(uris))].reset_index(drop=True)


# ---- Occupations (Phase 7 Step 6: checking specialisation names) ----
OCC_FILE = ROOT / "data" / "external" / "esco_occupations.json"
SEARCH = "https://ec.europa.eu/esco/api/search?"


def _search_occupation(title, tries=3):
    q = {"text": title, "type": "occupation", "language": "en", "limit": 10}
    for i in range(tries):
        try:
            with urllib.request.urlopen(SEARCH + urllib.parse.urlencode(q), timeout=30) as r:
                return json.load(r)["_embedded"]["results"]
        except (urllib.error.URLError, TimeoutError, KeyError):
            time.sleep(2 * (i + 1))
    return []


def occupations(titles):
    """ESCO occupation records for exact ESCO titles, cached in data/external/esco_occupations.json.

    Each record: title, uri, ESCO code, ISCO-08 unit group (code and title), and the URIs and titles of its
    essential and optional skills. A title that ESCO does not have exactly is reported and skipped.
    """
    cache = json.loads(OCC_FILE.read_text()) if OCC_FILE.exists() else {}
    for t in titles:
        if t in cache:
            continue
        hit = next((r for r in _search_occupation(t) if r["title"].lower() == t.lower()), None)
        if hit is None:
            print(f"ESCO has no occupation titled exactly '{t}'")
            continue
        o = _get("occupation", hit["uri"])
        if o is None:
            continue
        links = o["_links"]
        isco = (links.get("broaderIscoGroup") or [{}])[0]
        cache[t] = {"title": o["title"], "uri": o["uri"], "esco_code": o.get("code"),
                    "isco_code": isco.get("code"), "isco_title": isco.get("title"),
                    "essential": {s["uri"]: s["title"] for s in links.get("hasEssentialSkill", [])},
                    "optional": {s["uri"]: s["title"] for s in links.get("hasOptionalSkill", [])}}
    OCC_FILE.parent.mkdir(parents=True, exist_ok=True)
    OCC_FILE.write_text(json.dumps(cache, indent=1))
    return {t: cache[t] for t in titles if t in cache}


ISCO_FILE = ROOT / "data" / "external" / "esco_ict_occupations.json"


def _occupation_record(uri):
    o = _get("occupation", uri)
    if o is None:
        return None
    links = o["_links"]
    isco = (links.get("broaderIscoGroup") or [{}])[0]
    return {"title": o["title"], "uri": o["uri"], "esco_code": o.get("code"),
            "isco_code": isco.get("code"), "isco_title": isco.get("title"),
            "essential": {s["uri"]: s["title"] for s in links.get("hasEssentialSkill", [])},
            "optional": {s["uri"]: s["title"] for s in links.get("hasOptionalSkill", [])},
            "narrower": [n["uri"] for n in links.get("narrowerOccupation", [])]}


def _fill_isco(records):
    """Narrower occupations (e.g. mobile application developer) have no ISCO link of their own; their ESCO code starts with it."""
    titles = {r["isco_code"]: r["isco_title"] for r in records.values() if r.get("isco_code")}
    for r in records.values():
        if not r.get("isco_code") and r.get("esco_code"):
            r["isco_code"] = r["esco_code"].split(".")[0]
            r["isco_title"] = titles.get(r["isco_code"])
    return records


def isco_occupations(codes):
    """Every ESCO occupation under the given ISCO-08 groups (e.g. ['133', '25']), with its skills.

    Walks the ISCO tree down to the unit groups, then each occupation and its narrower occupations.
    Cached in data/external/esco_ict_occupations.json (one download, then offline).
    """
    if ISCO_FILE.exists():
        cache = json.loads(ISCO_FILE.read_text())
        if cache.get("codes") == list(codes):
            return _fill_isco(cache["occupations"])
    occ_uris, todo = [], [f"http://data.europa.eu/esco/isco/C{c}" for c in codes]
    while todo:
        c = _get("concept", todo.pop())
        if c is None:
            continue
        links = c["_links"]
        todo += [n["uri"] for n in links.get("narrowerConcept", [])]
        occ_uris += [n["uri"] for n in links.get("narrowerOccupation", [])]
    records, seen = {}, set()
    while occ_uris:
        u = occ_uris.pop()
        if u in seen:
            continue
        seen.add(u)
        r = _occupation_record(u)
        if r:
            records[u] = r
            occ_uris += r["narrower"]
    ISCO_FILE.parent.mkdir(parents=True, exist_ok=True)
    ISCO_FILE.write_text(json.dumps({"codes": list(codes), "occupations": records}, indent=1))
    return _fill_isco(records)


# ---- ROME -> ISCO-08 / MASCO 2020 (Phase 8 Step 5b) ----
# ADEM codes every ad with a French ROME job sheet (e.g. C1105). France Travail publishes, for EURES, which ESCO
# occupation(s) each ROME job title ("appellation") corresponds to; ESCO occupations sit under ISCO-08 unit groups,
# and MASCO 2020 is built on ISCO-08 with the same 4-digit unit groups. So: ROME sheet -> its job titles -> ESCO -> ISCO.
ROME_DIR = ROOT / "data" / "external" / "rome_esco"
ROME_TREE = ROME_DIR / "rome_arboprincipale-octobre-2026.xlsx"        # France Travail ROME open data, Oct 2026
ROME_MAP = ROME_DIR / "EURESmapping_occs_FR.csv"                       # ROME 4.0 (25M06) <-> ESCO 1.0.9, France Travail, Nov 2025
ROME_MAP_OLD = ROME_DIR / "EURESmapping_occs_FR_v1.1.csv"              # ROME 3.0 <-> ESCO 1.1, Pole emploi, Jul 2022 (check)
ROME_OCC_FILE = ROOT / "data" / "external" / "esco_rome_occupations.json"


def rome_titles():
    """ROME job titles (appellations): OGR code, title and the 5-character ROME sheet code."""
    t = pd.read_excel(ROME_TREE, sheet_name=1, dtype=str).fillna("")
    t.columns = ["a", "b", "c", "title", "ogr"]
    t = t[t.ogr.str.strip() != ""].copy()
    t["rome_code"] = t.a.str.strip() + t.b.str.strip() + t.c.str.strip()
    t["ogr"] = t.ogr.str.strip()
    return t[["rome_code", "ogr", "title"]]


def rome_esco_links(old=False):
    """France Travail's ROME job title <-> ESCO occupation links: ogr, uri, relation."""
    if old:
        m = pd.read_csv(ROME_MAP_OLD, skiprows=16, dtype=str).iloc[:, [0, 2, 4]]
    else:
        m = pd.read_csv(ROME_MAP, sep=";", skiprows=16, encoding="latin-1", dtype=str)
        m = m[["Classification 1 URI", "Classification 2 ID", "SKOS values"]]
    m.columns = ["uri", "ogr", "relation"]
    return m.dropna(subset=["uri", "ogr"]).assign(ogr=lambda d: d.ogr.str.strip(), uri=lambda d: d.uri.str.strip())


def _isco_of(uri):
    """ISCO-08 unit group of one ESCO occupation (older releases tried if the URI has gone)."""
    for version in VERSIONS:
        o = _get("occupation", uri, version)
        if o:
            isco = (o["_links"].get("broaderIscoGroup") or [{}])[0].get("code")
            code = o.get("code") or ""
            return {"title": o.get("title"), "isco_code": isco or code.split(".")[0] or None}
    return {"title": None, "isco_code": None}


def isco_titles(codes):
    """English ISCO-08 titles of unit groups, from ESCO (cached with the occupations)."""
    cache = json.loads(ROME_OCC_FILE.read_text()) if ROME_OCC_FILE.exists() else {}
    titles = cache.setdefault("isco_titles", {})
    for c in sorted(set(codes) - set(titles)):
        g = _get("concept", f"http://data.europa.eu/esco/isco/C{c}")
        titles[c] = g.get("title") if g else None
    ROME_OCC_FILE.write_text(json.dumps(cache, indent=1))
    return {c: titles[c] for c in codes}


def cached_isco_titles():
    """ISCO-08 unit-group titles already saved by isco_titles() (no download; used by the app, which runs offline)."""
    return json.loads(ROME_OCC_FILE.read_text()).get("isco_titles", {}) if ROME_OCC_FILE.exists() else {}


def rome_isco_votes(codes, old=False, workers=6):
    """Each ROME sheet's ISCO-08 unit groups, weighted by its job titles.

    Every job title linked to ESCO gives one vote, split equally over the ESCO occupations it is linked to;
    returns rome_code, isco_code, votes, share_% (of the sheet's linked titles), titles (linked), esco (occupations).
    """
    t = rome_titles()
    j = t[t.rome_code.isin(codes)].merge(rome_esco_links(old), on="ogr")
    cache = json.loads(ROME_OCC_FILE.read_text()) if ROME_OCC_FILE.exists() else {}
    occ = cache.setdefault("occupations", {})
    todo = sorted(set(j.uri) - set(occ))
    if todo:
        print(f"Downloading {len(todo)} ESCO occupations (one time only)...")
        with ThreadPoolExecutor(workers) as ex:
            occ.update(dict(zip(todo, ex.map(_isco_of, todo))))
        ROME_OCC_FILE.write_text(json.dumps(cache, indent=1))
    j["isco_code"] = j.uri.map(lambda u: occ[u]["isco_code"])
    j = j.dropna(subset=["isco_code"])
    j["vote"] = 1 / j.groupby("ogr").uri.transform("size")
    v = j.groupby(["rome_code", "isco_code"]).agg(votes=("vote", "sum"), esco=("uri", "nunique")).reset_index()
    n = j.groupby("rome_code").ogr.nunique().rename("titles")
    v = v.join(n, on="rome_code")
    v["share_%"] = 100 * v.votes / v.titles
    # ties (equal votes) go to the group with more ESCO occupations, then the lower code, so the result is reproducible
    return v.sort_values(["rome_code", "votes", "esco", "isco_code"], ascending=[True, False, False, True]).reset_index(drop=True)


MASCO_CLEAR, MASCO_MOSTLY = 75.0, 50.0   # share of the sheet's job titles in the main group: clear / mostly / mixed


def masco_strength(share):
    return "clear" if share >= MASCO_CLEAR else "mostly" if share >= MASCO_MOSTLY else "mixed"


def rome_masco(codes, old=False):
    """One row per ROME sheet: main MASCO 2020 / ISCO-08 unit group, its share of the sheet's job titles, and the runner-up."""
    v = rome_isco_votes(codes, old)
    rows = []
    for code, g in v.groupby("rome_code", sort=False):
        g = g.reset_index(drop=True)
        r = {"rome_code": code, "masco_unit": g.isco_code[0], "share_%": round(g["share_%"][0], 1),
             "second_unit": g.isco_code[1] if len(g) > 1 else None,
             "second_share_%": round(g["share_%"][1], 1) if len(g) > 1 else None,
             "job_titles": int(g.titles[0]), "isco_groups": len(g), "strength": masco_strength(g["share_%"][0])}
        rows.append(r)
    out = pd.DataFrame(rows)
    names = isco_titles(set(out.masco_unit) | set(out.second_unit.dropna()))
    out.insert(2, "masco_title", out.masco_unit.map(names))
    out.insert(5, "second_title", out.second_unit.map(names))
    return out
