"""Multi-source academic literature search service."""
import json
import math
import os
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from typing import Optional

from app.core.db import lookup_if, load_journals

USER_AGENT = "LitTracker/1.0"


class CrossRefS:
    BASE = "https://api.crossref.org"

    def search(self, query: str, rows: int = 10) -> list:
        try:
            url = f"{self.BASE}/works?query={urllib.parse.quote(query)}&rows={min(rows,50)}"
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode()).get("message", {})
        except Exception:
            return []
        results = []
        for item in data.get("items", []):
            authors = [f"{a.get('given','')} {a.get('family','')}".strip() for a in (item.get("author") or [])[:8]]
            year = None
            for k in ("published-print", "published-online", "created"):
                parts = item.get(k, {}).get("date-parts", [[None]])
                if parts and parts[0] and parts[0][0]:
                    year = parts[0][0]
                    break
            doi = item.get("DOI", "")
            title = (item.get("title") or [""])[0]
            journal = (item.get("container-title") or [""])[0]
            results.append({"title": title, "authors": ", ".join(authors), "year": year,
                "doi": doi, "journal": journal, "source": "crossref",
                "if_value": lookup_if(journal), "abstract": "", "pmid": "", "arxiv_id": ""})
        return results


class PubMedS:
    BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    _last_call = 0.0

    def search(self, query: str, rows: int = 10) -> list:
        elapsed = time.time() - self._last_call
        if elapsed < 0.34:
            time.sleep(0.34 - elapsed)
        try:
            url = f"{self.BASE}esearch.fcgi?db=pubmed&term={urllib.parse.quote(query)}&retmax={rows}&usehistory=y&retmode=xml&sort=relevance"
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as resp:
                root = ET.fromstring(resp.read())
            web_env = root.findtext("WebEnv")
            query_key = root.findtext("QueryKey")
            if not web_env or not query_key:
                return []
            fetch_url = f"{self.BASE}efetch.fcgi?db=pubmed&query_key={query_key}&WebEnv={web_env}&retmax={rows}&retmode=xml&rettype=abstract"
            req2 = urllib.request.Request(fetch_url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req2, timeout=20) as resp:
                xml_data = ET.fromstring(resp.read())
        except Exception:
            return []
        results = []
        for article in xml_data.findall(".//PubmedArticle"):
            try:
                cit = article.find("MedlineCitation")
                if cit is None: continue
                pmid_str = cit.findtext("PMID", "")
                art_el = cit.find("Article")
                if art_el is None: continue
                title = art_el.findtext("ArticleTitle", "")
                authors = []
                auth_list = art_el.find("AuthorList")
                if auth_list is not None:
                    for a in auth_list.findall("Author"):
                        last = a.findtext("LastName", "")
                        fore = a.findtext("ForeName", "")
                        if last: authors.append(f"{last} {fore}".strip())
                abstract_parts = []
                for elem in (art_el.find(".//Abstract") or []):
                    abstract_parts.append("".join(elem.itertext()))
                abstract = " ".join(abstract_parts)[:600]
                journal = art_el.findtext(".//Journal/Title", "")
                year_str = art_el.findtext(".//PubDate/Year", "")
                year = int(year_str) if (year_str and year_str.isdigit()) else None
                doi = ""
                for el in article.findall(".//ELocationID"):
                    if el.get("EIdType") == "doi":
                        doi = el.text or ""
                        break
                results.append({"title": title, "authors": ", ".join(authors[:8]), "year": year,
                    "doi": doi, "pmid": pmid_str, "journal": journal, "source": "pubmed",
                    "abstract": abstract[:600], "if_value": lookup_if(journal), "arxiv_id": ""})
            except Exception:
                continue
        self._last_call = time.time()
        return results


class OpenAlexS:
    BASE = "https://api.openalex.org/works"

    def search(self, query: str, rows: int = 10) -> list:
        try:
            params = urllib.parse.urlencode({"search": query, "per_page": min(rows, 50),
                "mailto": "lit@tracker.com", "sort": "relevance_score:desc"})
            req = urllib.request.Request(f"{self.BASE}?{params}",
                headers={"Accept": "application/json", "User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = json.loads(resp.read().decode())
        except Exception:
            return []
        results = []
        for work in data.get("results", []):
            title = work.get("title", "") or ""
            authors = [a.get("author", {}).get("display_name", "") for a in work.get("authorships", [])]
            doi = work.get("doi", "") or ""
            if doi.startswith("https://doi.org/"):
                doi = doi[16:]
            year = work.get("publication_year")
            source = (work.get("primary_location") or {}).get("source") or {}
            journal = source.get("display_name", "") or ""
            inv_index = work.get("abstract_inverted_index")
            abstract = ""
            if inv_index:
                word_positions = []
                for word, positions in inv_index.items():
                    for pos in positions:
                        word_positions.append((pos, word))
                word_positions.sort()
                abstract = " ".join(w for _, w in word_positions)[:600]
            results.append({"title": title, "authors": ", ".join(authors[:8]), "year": year,
                "doi": doi, "journal": journal, "source": "openalex",
                "abstract": abstract, "if_value": lookup_if(journal), "pmid": "", "arxiv_id": ""})
        return results


def search_all(query: str, rows: int = 10, sources: Optional[list[str]] = None) -> dict:
    if sources is None:
        sources = ["crossref", "pubmed", "openalex"]
    engines = {"crossref": CrossRefS(), "pubmed": PubMedS(), "openalex": OpenAlexS()}
    all_results = []
    status = {}
    for src_name in sources:
        engine = engines.get(src_name)
        if engine is None:
            continue
        try:
            results = engine.search(query, rows)
            all_results.extend(results)
            status[src_name] = f"OK ({len(results)})"
        except Exception as e:
            status[src_name] = f"FAIL: {e}"
    seen = set()
    deduplicated = []
    for r in all_results:
        key = r.get("doi", "") or r.get("title", "")
        if key and key not in seen:
            seen.add(key)
            deduplicated.append(r)
    return {"total": len(deduplicated), "results": deduplicated, "source_status": status}


def today_discover(rows_per_topic: int = 10) -> dict:
    engine = OpenAlexS()
    all_results = []
    for topic in ["environmental", "water", "ecology", "pollution", "climate", "sustainability"]:
        try:
            all_results.extend(engine.search(topic, rows_per_topic))
        except Exception:
            continue
    seen = set()
    deduplicated = []
    for r in all_results:
        key = r.get("doi", "") or r.get("title", "")
        if key and key not in seen:
            seen.add(key)
            deduplicated.append(r)
    return {"total": len(deduplicated), "results": deduplicated}


def parse_bibtex(text: str) -> list:
    papers = []
    for match in re.finditer(r"@(\w+)\{([^,]+),(.*?)\}", text, re.DOTALL):
        fields = {}
        for fm in re.finditer(r'\s*(\w+)\s*=\s*\{(.+?)\}', match.group(3), re.DOTALL):
            fields[fm.group(1).lower()] = fm.group(2).strip()
        year_str = fields.get("year", "")
        papers.append({"title": fields.get("title", ""), "authors": fields.get("author", ""),
            "year": int(year_str) if year_str.isdigit() else None,
            "doi": fields.get("doi", ""), "journal": fields.get("journal", ""),
            "abstract": fields.get("abstract", ""), "source": "bibtex"})
    return papers


def generate_ris(papers: list[dict]) -> str:
    lines = []
    for p in papers:
        lines.append("TY  - JOUR")
        for a in p.get("authors", "").split(", "):
            if a.strip(): lines.append(f"AU  - {a.strip()}")
        lines.append(f"TI  - {p.get('title','')}")
        if p.get("journal"): lines.append(f"JF  - {p['journal']}")
        if p.get("doi"): lines.append(f"DO  - {p['doi']}")
        if p.get("year"): lines.append(f"PY  - {p['year']}")
        lines.append("ER  - ")
    return "\r\n".join(lines)


def generate_bibtex(papers: list[dict]) -> str:
    lines = []
    for p in papers:
        key = p.get("doi", "") or "paper"
        lines.append(f"@article{{{key},")
        lines.append(f"  title = {{{p.get('title','')}}},")
        lines.append(f"  author = {{{p.get('authors','')}}},")
        lines.append(f"  journal = {{{p.get('journal','')}}},")
        lines.append(f"  year = {{{p.get('year','')}}},")
        lines.append(f"  doi = {{{p.get('doi','')}}}")
        lines.append("}")
    return "\n".join(lines)


def build_network_graph(papers: list[dict], threshold: float = 0.3, min_score: float = 0.0) -> dict:
    filtered = [p for p in papers if p.get("ai_score", 0) >= min_score]
    if not filtered:
        return {"html": "<div style='padding:40px;color:#888;text-align:center'>No papers.</div>", "node_count": 0}
    tags = {}
    for p in filtered:
        try:
            tg = json.loads(p.get("ai_tags", "[]") or "[]")
            tags[p["id"]] = [t.strip().lower() for t in tg] if tg else []
        except (json.JSONDecodeError, TypeError):
            tags[p["id"]] = []
    parts = ['<div style="width:100%;height:680px;overflow:hidden"><svg width="100%" height="100%" viewBox="0 0 1200 700" style="background:#fafafa">']
    n = len(filtered)
    cx, cy, radius = 600, 350, 280
    positions = {}
    for i, p in enumerate(filtered):
        angle = 2 * math.pi * i / n
        x = cx + radius * math.cos(angle)
        y = cy + radius * math.sin(angle)
        positions[p["id"]] = (x, y)
        score = min(p.get("ai_score", 1), 10)
        r = max(18, 8 + score * 4)
        label = p.get("title", "")[:18] + "..." if len(p.get("title", "")) > 18 else p.get("title", "")
        title_esc = p.get("title", "")[:80].replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("'", "&apos;")
        parts.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{r:.0f}" fill="#4A6CF7" opacity="0.8" stroke="#fff" stroke-width="2"><title>{title_esc}</title></circle>')
        parts.append(f'<text x="{x:.0f}" y="{y-7:.0f}" text-anchor="middle" font-size="9" fill="#333">{label}</text>')
        parts.append(f'<text x="{x:.0f}" y="{y+5:.0f}" text-anchor="middle" font-size="8" fill="#888">Score:{score:.1f}</text>')
    for i in range(n):
        for j in range(i + 1, n):
            t1 = set(tags.get(filtered[i]["id"], []))
            t2 = set(tags.get(filtered[j]["id"], []))
            if not t1 or not t2: continue
            sim = len(t1 & t2) / len(t1 | t2)
            if sim >= threshold:
                x1, y1 = positions[filtered[i]["id"]]
                x2, y2 = positions[filtered[j]["id"]]
                opacity = 0.2 + sim * 0.5
                width = 1 + sim * 3
                parts.append(f'<line x1="{x1:.0f}" y1="{y1:.0f}" x2="{x2:.0f}" y2="{y2:.0f}" stroke="#999" stroke-width="{width:.1f}" stroke-opacity="{opacity:.2f}"/>')
    parts.append("</svg></div>")
    return {"html": "\n".join(parts), "node_count": n}
