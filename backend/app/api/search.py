"""Search API router."""
from fastapi import APIRouter
from app.models.paper import SearchRequest, SearchResponse
from app.services.search_service import search_all, today_discover, lookup_if
from app.core.db import get_stats

router = APIRouter()


@router.post("/search", response_model=SearchResponse)
def search_papers(req: SearchRequest):
    result = search_all(req.query, req.rows, req.sources)
    papers = result["results"]
    if req.year_from is not None:
        papers = [p for p in papers if p.get("year") and p["year"] >= req.year_from]
    if req.year_to is not None:
        papers = [p for p in papers if p.get("year") and p["year"] <= req.year_to]
    if req.if_min is not None:
        papers = [p for p in papers if p.get("if_value", 0) >= req.if_min]
    if req.if_max is not None:
        papers = [p for p in papers if p.get("if_value", 0) <= req.if_max]
    return SearchResponse(total=len(papers), results=papers, source_status=result["source_status"])


@router.post("/today")
def today_papers():
    result = today_discover(10)
    for p in result["results"]:
        if not p.get("if_value") and p.get("journal"):
            p["if_value"] = lookup_if(p["journal"])
    return result


@router.get("/stats")
def get_library_stats():
    return get_stats()


@router.get("/settings")
def get_service_settings():
    from app.core.config import get_settings
    return get_settings()
