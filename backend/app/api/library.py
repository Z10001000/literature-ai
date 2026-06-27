"""Library API router."""
from fastapi import APIRouter, HTTPException, Response
from typing import Optional

from app.models.paper import (
    PaperBase, AddPaperRequest, WorkspaceCreate,
    SelectRequest, MoveRequest, ExportRequest,
    GraphRequest, ImportBibtexRequest,
)
from app.core.db import (
    query, execute, upsert_paper, get_all_papers, get_paper,
    delete_paper, clear_all_papers, get_selected_papers,
    list_workspaces, create_workspace, delete_workspace,
    update_selection, move_to_workspace, batch_analyze,
    get_stats, get_journal_distribution, list_journals,
)
from app.services.search_service import (
    parse_bibtex, generate_ris, generate_bibtex, build_network_graph,
)

router = APIRouter()


@router.post("/papers/add")
def add_paper(req: AddPaperRequest):
    if not req.paper.title:
        raise HTTPException(status_code=400, detail="Paper title is required")
    pid = upsert_paper(req.paper.model_dump(by_alias=True))
    if req.workspace_id:
        execute("UPDATE papers SET workspace_id=? WHERE id=?", (req.workspace_id, pid))
    return {"id": pid, "status": "imported"}


@router.get("/papers")
def list_papers(ws: Optional[int] = None, jn: Optional[str] = None):
    return get_all_papers(workspace_id=ws, journal=jn)


@router.get("/papers/{paper_id}")
def get_paper_by_id(paper_id: int):
    paper = get_paper(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    return paper


@router.delete("/papers/{paper_id}")
def remove_paper(paper_id: int):
    delete_paper(paper_id)
    return {"status": "deleted"}


@router.delete("/papers/clear")
def clear_all():
    clear_all_papers()
    return {"status": "ok"}


@router.post("/papers/{paper_id}/select")
def select_paper(paper_id: int, req: SelectRequest):
    update_selection(paper_id, req.selected)
    return {"status": "ok"}


@router.post("/papers/{paper_id}/workspace")
def assign_paper_workspace(paper_id: int, req: MoveRequest):
    move_to_workspace(paper_id, req.workspace_id)
    return {"status": "ok"}


@router.post("/papers/import-bibtex")
def import_bibtex(req: ImportBibtexRequest):
    papers = parse_bibtex(req.bibtex)
    ids = [upsert_paper(p) for p in papers]
    return {"imported": len(ids), "ids": ids}


@router.post("/papers/export")
def export_papers(req: ExportRequest):
    papers = get_selected_papers()
    if not papers:
        papers = get_all_papers()[:50]
    if req.format == "ris":
        content = generate_ris(papers)
        media_type = "application/x-research-info-systems"
        filename = "papers.ris"
    else:
        content = generate_bibtex(papers)
        media_type = "application/x-bibtex"
        filename = "papers.bib"
    return Response(
        content=content,
        media_type=media_type,
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@router.get("/workspaces")
def get_workspaces():
    return list_workspaces()


@router.post("/workspaces")
def create_workspace_ep(req: WorkspaceCreate):
    ws = create_workspace(req.name)
    if ws is None:
        raise HTTPException(status_code=400, detail="Workspace already exists")
    return ws


@router.delete("/workspaces/{workspace_id}")
def remove_workspace(workspace_id: int):
    delete_workspace(workspace_id)
    return {"status": "ok"}


@router.get("/workspaces/{workspace_id}/papers")
def get_workspace_papers(workspace_id: int):
    return get_all_papers(workspace_id=workspace_id)


@router.get("/journals")
def get_journals():
    return list_journals()


@router.get("/journals/distribution")
def get_journal_dist():
    return get_journal_distribution()


@router.get("/journals/papers/{journal_name}")
def get_journal_papers(journal_name: str):
    return get_all_papers(journal=journal_name)


@router.post("/network/graph")
def generate_graph(req: GraphRequest):
    papers = get_all_papers()
    return build_network_graph(papers, req.threshold, req.min_score)
