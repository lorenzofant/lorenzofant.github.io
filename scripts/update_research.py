#!/usr/bin/env python3
"""Replace "Preprint" references on research/index.html with the published version.

A reference is a link whose text ends in "&mdash; Preprint". The published DOI is
looked up from the preprint server itself:
  - bioRxiv / medRxiv: api.biorxiv.org "pubs" endpoint (published_doi)
  - arXiv: arXiv API (<arxiv:doi>), else Crossref search on the exact arXiv title
Journal name and year then come from Crossref. On success the link points to
https://doi.org/<DOI> and "Preprint" becomes "<Journal>, <year>".
Standard library only.
"""

import html
import json
import os
import re
import sys
import urllib.parse
import urllib.request

PAGE = os.path.join(os.path.dirname(__file__), "..", "research", "index.html")
UA = "academic-website-updater/1.0 (+https://lorenzofant.github.io)"

REF_RE = re.compile(r'(<a href=")([^"]+)("[^>]*>)([^<]*?)&mdash; Preprint(</a>)')


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8")


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def doi_from_rxiv(url):
    m = re.search(r"(med|bio)rxiv\.org/content/(10\.\d+/[\d.]+\d)", url)
    if not m:
        return None
    server = m.group(1) + "rxiv"
    data = json.loads(get(f"https://api.biorxiv.org/pubs/{server}/{m.group(2)}"))
    coll = data.get("collection") or []
    return coll[0].get("published_doi") if coll else None


def doi_from_arxiv(url):
    m = re.search(r"arxiv\.org/(?:abs|pdf)/([\w.\-/]+?)(?:v\d+)?(?:\.pdf)?$", url)
    if not m:
        return None
    xml = get(f"https://export.arxiv.org/api/query?id_list={m.group(1)}")
    d = re.search(r"<arxiv:doi[^>]*>([^<]+)</arxiv:doi>", xml)
    if d:
        return d.group(1).strip()
    # Fallback: Crossref journal article with exactly the same title
    titles = re.findall(r"<title>([^<]+)</title>", xml)
    if len(titles) < 2:
        return None
    title = html.unescape(re.sub(r"\s+", " ", titles[1]))
    q = urllib.parse.urlencode({"query.bibliographic": title, "filter": "type:journal-article",
                                "rows": 5, "select": "DOI,title"})
    for w in json.loads(get(f"https://api.crossref.org/works?{q}"))["message"]["items"]:
        if w.get("title") and norm(w["title"][0]) == norm(title):
            return w["DOI"]
    return None


def journal_and_year(doi):
    w = json.loads(get(f"https://api.crossref.org/works/{urllib.parse.quote(doi)}"))["message"]
    journal = (w.get("container-title") or [""])[0]
    parts = (w.get("issued") or {}).get("date-parts") or [[None]]
    return journal, parts[0][0]


def main():
    path = os.path.abspath(PAGE)
    page = open(path, encoding="utf-8").read()
    changed = 0

    def repl(m):
        nonlocal changed
        url = m.group(2)
        try:
            doi = doi_from_rxiv(url) or doi_from_arxiv(url)
            if not doi:
                return m.group(0)
            journal, year = journal_and_year(doi)
        except Exception as e:
            print(f"  Warning: lookup failed for {url}: {e}", file=sys.stderr)
            return m.group(0)
        if not journal or not year:
            return m.group(0)
        changed += 1
        print(f"  Published: {url} -> {journal}, {year} (doi:{doi})")
        return (m.group(1) + "https://doi.org/" + html.escape(doi) + m.group(3)
                + m.group(4) + "&mdash; " + html.escape(journal) + ", " + str(year) + m.group(5))

    page = REF_RE.sub(repl, page)
    if changed:
        open(path, "w", encoding="utf-8").write(page)
    print(f"{changed} preprint reference(s) updated on research page")


if __name__ == "__main__":
    main()
