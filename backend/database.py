"""SQLite database module for LiteratureTracker."""
import sqlite3, json, os

DB_PATH = os.path.join(os.path.dirname(__file__), "literature.db")

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    conn = get_db()
    conn.executescript("""
        PRAGMA journal_mode=WAL;
        PRAGMA foreign_keys=ON;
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

def add_workspace(name):
    conn = get_db()
    try:
        conn.execute("INSERT INTO workspaces (name) VALUES (?)", (name,))
        conn.commit()
        wid = conn.execute("SELECT id FROM workspaces WHERE name=?", (name,)).fetchone()[0]
        return {"id": wid, "name": name}
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()

def delete_workspace(wid):
    conn = get_db()
    conn.execute("UPDATE papers SET workspace_id=0 WHERE workspace_id=?", (wid,))
    conn.execute("DELETE FROM workspaces WHERE id=?", (wid,))
    conn.commit()
    conn.close()

def list_workspaces():
    conn = get_db()
    rows = conn.execute("""
        SELECT w.*, COUNT(p.id) as paper_count
        FROM workspaces w
        LEFT JOIN papers p ON w.id = p.workspace_id
        GROUP BY w.id
        ORDER BY w.name
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def upsert_paper(p):
    """Insert or update a paper."""
    conn = get_db()
    existing = conn.execute("""
        SELECT id FROM papers
        WHERE (doi!="" AND doi=?)
           OR (pmid!="" AND pmid=?)
           OR (arxiv_id!="" AND arxiv_id=?)
           OR (title=?)
    """, (p.get("doi",""), p.get("pmid",""), p.get("arxiv_id",""), p.get("title",""))).fetchone()
    if existing:
        conn.execute("""
            UPDATE papers SET
                authors=?, year=?, journal=?, abstract_text=?,
                keywords=?, source=?, if_value=?,
                updated_at=datetime('now','localtime')
            WHERE id=?
        """, (
            p.get("authors",""), p.get("year"), p.get("journal",""),
            p.get("abstract",""), p.get("keywords",""),
            p.get("source",""), p.get("if_value",0.0), existing[0],
        ))
        pid = existing[0]
    else:
        cur = conn.execute("""
            INSERT INTO papers (title, authors, year, doi, pmid, arxiv_id,
                journal, abstract_text, keywords, source, if_value)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
        """, (
            p.get("title",""), p.get("authors",""), p.get("year"),
            p.get("doi",""), p.get("pmid",""), p.get("arxiv_id",""),
            p.get("journal",""), p.get("abstract",""),
            p.get("keywords",""), p.get("source",""), p.get("if_value",0.0),
        ))
        pid = cur.lastrowid
    conn.commit()
    conn.close()
    return pid

def import_papers(papers):
    return [upsert_paper(p) for p in papers]

def get_all_papers(workspace_id=None, journal=None, limit=500):
    conn = get_db()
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
    rows = conn.execute(sql, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_paper(pid):
    conn = get_db()
    r = conn.execute("SELECT * FROM papers WHERE id=?", (pid,)).fetchone()
    conn.close()
    return dict(r) if r else None

def update_ai_result(pid, score, summary, tags):
    conn = get_db()
    conn.execute("""
        UPDATE papers SET
            ai_score=?, ai_summary=?, ai_tags=?,
            updated_at=datetime('now','localtime')
        WHERE id=?
    """, (score, summary, json.dumps(tags, ensure_ascii=False), pid))
    conn.commit()
    conn.close()

def update_translation(pid, zh_title, zh_abstract):
    conn = get_db()
    sql = "UPDATE papers SET zh_title=?, zh_abstract=?, updated_at=datetime('now','localtime') WHERE id=?"
    conn.execute(sql, (zh_title, zh_abstract, pid))
    conn.commit()
    conn.close()

def update_selection(pid, selected):
    conn = get_db()
    conn.execute("UPDATE papers SET is_selected=? WHERE id=?", (1 if selected else 0, pid))
    conn.commit()
    conn.close()

def move_to_workspace(pid, wid):
    conn = get_db()
    conn.execute("UPDATE papers SET workspace_id=? WHERE id=?", (wid, pid))
    conn.commit()
    conn.close()

def get_selected_papers():
    conn = get_db()
    rows = conn.execute("SELECT * FROM papers WHERE is_selected=1 ORDER BY ai_score DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def clear_all():
    conn = get_db()
    conn.execute("DELETE FROM papers")
    conn.execute("DELETE FROM workspaces")
    conn.commit()
    conn.close()

def get_stats():
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM papers").fetchone()[0]
    analyzed = conn.execute("SELECT COUNT(*) FROM papers WHERE ai_score>0").fetchone()[0]
    avg_if = conn.execute("SELECT AVG(if_value) FROM papers WHERE if_value>0").fetchone()[0] or 0
    avg_score = conn.execute("SELECT AVG(ai_score) FROM papers WHERE ai_score>0").fetchone()[0] or 0
    conn.close()
    return {"total": total, "analyzed": analyzed, "avg_if": round(float(avg_if), 2), "avg_score": round(float(avg_score), 2)}

def get_journal_distribution():
    conn = get_db()
    rows = conn.execute("""
        SELECT journal, COUNT(*) as count, AVG(if_value) as avg_if
        FROM papers WHERE journal!="" GROUP BY journal ORDER BY count DESC
    """).fetchall()
    conn.close()
    return [dict(r) for r in rows]

init_db()