#!/usr/bin/env python3
"""Fetch publications from Google Scholar and write publications/data.json.

Only the profile page is read (title, year, venue string). Google now puts a JS
verification wall in front of the per-paper pages, so authors are not scraped:
they are kept from the previous data.json, or looked up on Crossref (exact title
match) for new entries.
"""

import json
import os
import re
import sys
import urllib.parse
import urllib.request
from datetime import date

SCHOLAR_ID = "Fqnde5sAAAAJ"
# Scholar entries to hide (matched case-insensitively on title prefix)
EXCLUDE_TITLES = [
    "bassi,.(2016)",
    "new approaches to nuclear quantum effects",
]
OUTPUT = os.path.join(os.path.dirname(__file__), "..", "publications", "data.json")
UA = "academic-website-updater/1.0 (+https://lorenzofant.github.io)"


def build_scholar_url(pub_id):
    # pub_id from scholarly is already "UserID:PaperID"
    return f"https://scholar.google.com/citations?view_op=view_citation&hl=en&user={SCHOLAR_ID}&citation_for_view={pub_id}"


def norm(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower())


def venue_from_citation(cit):
    """'Physical Review E 108 (1), L012401, 2023' -> 'Physical Review E'
    'bioRxiv, 2025.12. 30.697033, 2025' -> 'bioRxiv'"""
    segs = [s.strip() for s in (cit or "").split(",") if s.strip()]
    if segs and re.fullmatch(r"\d{4}", segs[-1]):
        segs = segs[:-1]
    if not segs:
        return ""
    m = re.match(r"(.*?\D)\s+\d+(\s*\([^)]*\))?$", segs[0])
    if m and len(segs) > 1:          # journal + volume(issue), pages
        return m.group(1).strip()
    segs = [s for s in segs if not re.fullmatch(r"[\d.\s\-–]+", s)]  # drop page/article numbers
    return ", ".join(segs)


def crossref_authors(title):
    q = urllib.parse.urlencode({"query.bibliographic": title, "rows": 5, "select": "title,author"})
    req = urllib.request.Request(f"https://api.crossref.org/works?{q}", headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        items = json.load(r)["message"]["items"]
    for w in items:
        if w.get("title") and norm(w["title"][0]) == norm(title) and w.get("author"):
            return " and ".join(
                " ".join(x for x in (a.get("given"), a.get("family")) if x) or a.get("name", "")
                for a in w["author"])
    return ""


def load_previous(path):
    try:
        with open(path, encoding="utf-8") as f:
            pubs = json.load(f).get("publications", [])
    except (OSError, ValueError):
        return {}, {}
    by_url = {p["scholar_url"]: p for p in pubs if p.get("scholar_url")}
    by_title = {norm(p["title"]): p for p in pubs}
    return by_url, by_title


def fetch():
    try:
        from scholarly import scholarly
    except ImportError as e:
        print(f"Cannot import scholarly ({e}) — run: pip install scholarly 'bibtexparser<2'", file=sys.stderr)
        sys.exit(1)

    out_path = os.path.abspath(OUTPUT)
    prev_by_url, prev_by_title = load_previous(out_path)

    print(f"Fetching author {SCHOLAR_ID} …")
    author = scholarly.search_author_id(SCHOLAR_ID)
    author = scholarly.fill(author, sections=["publications"])
    raw_pubs = author.get("publications", [])
    print(f"Found {len(raw_pubs)} publications on profile")

    pubs = []
    for p in raw_pubs:
        bib = p.get("bib", {})
        title = bib.get("title", "").strip()
        if not title:
            continue
        tl = title.lower()
        if any(tl.startswith(t) for t in EXCLUDE_TITLES) or tl.endswith("code and data"):
            continue

        try:
            year = int(bib.get("pub_year") or "")
        except ValueError:
            year = None

        pub_id = p.get("author_pub_id") or ""
        scholar_url = build_scholar_url(pub_id) if pub_id else ""

        prev = prev_by_url.get(scholar_url) or prev_by_title.get(norm(title)) or {}
        authors = prev.get("authors", "")
        if not authors:
            try:
                authors = crossref_authors(title)
            except Exception as e:
                print(f"  Warning: Crossref lookup failed for '{title[:50]}': {e}", file=sys.stderr)
            print(f"  New entry, authors from Crossref: {authors or '(not found)'}")

        pubs.append({
            "title": title,
            "authors": authors,
            "journal": venue_from_citation(bib.get("citation", "")),
            "year": year,
            "scholar_url": scholar_url,
        })
        print(f"  {year} | {pubs[-1]['journal'][:30]:30} | {title[:50]}")

    if not pubs:
        print("No publications fetched — refusing to overwrite data.json", file=sys.stderr)
        sys.exit(1)

    # Sort by year descending, None last
    pubs.sort(key=lambda x: (x["year"] is None, -(x["year"] or 0)))

    data = {"updated": date.today().isoformat(), "publications": pubs}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"Wrote {len(pubs)} publications to {out_path}")


if __name__ == "__main__":
    fetch()
