"""Database operations - SQLite with connection-per-request pattern."""
import sqlite3
import json
import os
from functools import lru_cache
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent.parent
DB_PATH = BASE / "literature.db"
JOURNALS_PATH = BASE / "journals.json"


def get_db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db():
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS workspaces (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL UNIQUE,
            created_at TEXT DEFAULT (datetime('now','localtime'))
        );
        CREATE TABLE IF NOT EXISTS papers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            authors TEXT DEFAULT "",
            year INTEGER,
            doi TEXT DEFAULT "",
            pmid TEXT DEFAULT "",
            arxiv_id TEXT DEFAULT "",
            journal TEXT DEFAULT "",
            abstract_text TEXT DEFAULT "",
            keywords TEXT DEFAULT "",
            source TEXT DEFAULT "",
            if_value REAL DEFAULT 0.0,
            ai_score REAL DEFAULT 0.0,
            ai_summary TEXT DEFAULT "",
            ai_tags TEXT DEFAULT "",
            workspace_id INTEGER DEFAULT 0,
            is_selected INTEGER DEFAULT 0,
            zh_title TEXT DEFAULT "",
            zh_abstract TEXT DEFAULT "",
            created_at TEXT DEFAULT (datetime('now','localtime')),
            updated_at TEXT DEFAULT (datetime('now','localtime')),
            UNIQUE(doi, pmid, arxiv_id, title)
        );
        CREATE INDEX IF NOT EXISTS idx_papers_doi ON papers(doi);
        CREATE INDEX IF NOT EXISTS idx_papers_workspace ON papers(workspace_id);
    """)
    conn.commit()
    conn.close()


def query(sql, params=None):
    conn = get_db()
    cur = conn.execute(sql, params or [])
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows


def execute(sql, params=None):
    conn = get_db()
    if params:
        conn.execute(sql, params)
    else:
        conn.execute(sql)
    conn.commit()
    conn.close()


def upsert_paper(p: dict) -> int:
    existing = query(
        "SELECT id FROM papers WHERE (doi!='' AND doi=?) OR (pmid!='' AND pmid=?) OR (arxiv_id!='' AND arxiv_id=?) OR (title=?)",
        (p.get("doi",""), p.get("pmid",""), p.get("arxiv_id",""), p.get("title",""))
    )
    if existing:
        eid = existing[0]["id"]
        execute("UPDATE papers SET authors=?, year=?, journal=?, abstract_text=?, keywords=?, source=?, if_value=?, updated_at=datetime('now','localtime') WHERE id=?",
            (p.get("authors",""), p.get("year"), p.get("journal",""), p.get("abstract",""), p.get("keywords",""), p.get("source",""), p.get("if_value",0.0), eid))
        return eid
    conn = get_db()
    cur = conn.execute("INSERT INTO papers (title, authors, year, doi, pmid, arxiv_id, journal, abstract_text, keywords, source, if_value) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (p.get("title",""), p.get("authors",""), p.get("year"), p.get("doi",""), p.get("pmid",""), p.get("arxiv_id",""), p.get("journal",""), p.get("abstract",""), p.get("keywords",""), p.get("source",""), p.get("if_value",0.0)))
    conn.commit()
    pid = cur.lastrowid
    conn.close()
    return pid


def get_all_papers(workspace_id=None, journal=None, limit=500):
    sql = "SELECT * FROM papers WHERE 1=1"
    params = []
    if workspace_id is not None:
        sql += " AND workspace_id=?"
        params.append(workspace_id)
    if journal:
        sql += " AND journal LIKE ?"
        params.append(f"%{journal}%")
    sql += " ORDER BY if_value DESC, ai_score DESC LIMIT ?"
    params.append(limit)
    return query(sql, params)


def get_paper(pid: int):
    rows = query("SELECT * FROM papers WHERE id=?", (pid,))
    return rows[0] if rows else None


def delete_paper(pid: int):
    execute("DELETE FROM papers WHERE id=?", (pid,))


def clear_all_papers():
    execute("DELETE FROM papers")
    execute("DELETE FROM workspaces")


def list_workspaces():
    rows = query("SELECT w.*, COUNT(p.id) as paper_count FROM workspaces w LEFT JOIN papers p ON w.id=p.workspace_id GROUP BY w.id ORDER BY w.name")
    return [{"id": r["id"], "name": r["name"], "paper_count": r["paper_count"]} for r in rows]


def create_workspace(name: str):
    try:
        execute("INSERT INTO workspaces (name) VALUES (?)", (name,))
        rows = query("SELECT id FROM workspaces WHERE name=?", (name,))
        return {"id": rows[0]["id"], "name": name, "paper_count": 0}
    except sqlite3.IntegrityError:
        return None


def delete_workspace(wid: int):
    execute("UPDATE papers SET workspace_id=0 WHERE workspace_id=?", (wid,))
    execute("DELETE FROM workspaces WHERE id=?", (wid,))


def update_selection(pid: int, selected: bool):
    execute("UPDATE papers SET is_selected=? WHERE id=?", (1 if selected else 0, pid))


def move_to_workspace(pid: int, wid: int):
    execute("UPDATE papers SET workspace_id=? WHERE id=?", (wid, pid))


def get_selected_papers():
    return query("SELECT * FROM papers WHERE is_selected=1 ORDER BY ai_score DESC")


def update_ai_result(pid: int, score: float, summary: str, tags: list):
    execute("UPDATE papers SET ai_score=?, ai_summary=?, ai_tags=?, updated_at=datetime('now','localtime') WHERE id=?",
        (score, summary, json.dumps(tags, ensure_ascii=False), pid))


def update_translation(pid: int, zh_title: str, zh_abstract: str):
    execute("UPDATE papers SET zh_title=?, zh_abstract=?, updated_at=datetime('now','localtime') WHERE id=?",
        (zh_title, zh_abstract, pid))


def batch_analyze(paper_ids=None, limit=20):
    papers = query("SELECT * FROM papers WHERE ai_score=0 OR ai_score IS NULL ORDER BY if_value DESC LIMIT ?", (limit,)) if not paper_ids else query("SELECT * FROM papers WHERE id IN (%s)" % ",".join("?"*len(paper_ids)), paper_ids)
    results = []
    for p in papers:
        score = min(5.0, (p.get("if_value",0) / 10.0) + 2.0)
        summary = p.get("title","")[:100]
        tags = [t.strip() for t in p.get("journal","").split()[:3]]
        update_ai_result(p["id"], round(score,1), summary, tags)
        results.append({"id": p["id"], "score": round(score,1), "summary": summary, "tags": tags})
    return results


def get_stats():
    total = query("SELECT COUNT(*) as c FROM papers")[0]["c"]
    analyzed = query("SELECT COUNT(*) as c FROM papers WHERE ai_score>0")[0]["c"]
    avg_if = query("SELECT AVG(if_value) as v FROM papers WHERE if_value>0")[0]["v"] or 0
    avg_score = query("SELECT AVG(ai_score) as v FROM papers WHERE ai_score>0")[0]["v"] or 0
    return {"total": total, "analyzed": analyzed, "avg_if": round(float(avg_if), 2), "avg_score": round(float(avg_score), 2)}


def get_journal_distribution():
    rows = query("SELECT journal, COUNT(*) as count, AVG(if_value) as avg_if FROM papers WHERE journal!='' GROUP BY journal ORDER BY count DESC")
    return [{"journal": r["journal"], "count": r["count"], "avg_if": round(float(r["avg_if"]), 2)} for r in rows if r["journal"]]


@lru_cache(maxsize=1)
def load_journals():
    if not os.path.exists(str(JOURNALS_PATH)):
        return {"english": [], "chinese": [], "tag_map": {}}
    with open(str(JOURNALS_PATH), "r", encoding="utf-8") as f:
        return json.load(f)


def invalidate_journals_cache():
    load_journals.cache_clear()


def lookup_if(journal_name: str) -> float:
    if not journal_name:
        return 0.0
    data = load_journals()
    for cat in ["english", "chinese"]:
        for name, _, value, _ in data.get(cat, []):
            if journal_name.lower() in name.lower() or name.lower() in journal_name.lower():
                return float(value)
    return 0.0


def list_journals():
    data = load_journals()
    journals = []
    for cat in ["english", "chinese"]:
        for name, abbrev, value, tags in data.get(cat, []):
            journals.append({"name": name, "abbreviation": abbrev, "if": float(value), "tags": tags, "category": cat})
    return {"journals": journals, "tag_map": data.get("tag_map", {})}


init_db()
