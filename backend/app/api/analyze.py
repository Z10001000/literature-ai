"""Analysis API router."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Optional

from app.models.paper import BatchAnalyzeRequest
from app.core.db import get_paper, update_ai_result, update_translation, batch_analyze
from app.services.ai_service import ai_service

router = APIRouter()


class AnalyzeInput(BaseModel):
    title: str = ""
    abstract: str = ""


@router.post("/analyze")
def analyze_paper(req: AnalyzeInput):
    return ai_service.analyze(req.title, req.abstract)


@router.post("/papers/batch-analyze")
def batch_analyze_papers(req: BatchAnalyzeRequest):
    results = batch_analyze(req.paper_ids, limit=20)
    return {"analyzed": len(results), "results": results}


@router.post("/papers/{paper_id}/translate")
def translate_paper(paper_id: int):
    paper = get_paper(paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="Paper not found")
    result = ai_service.translate(paper.get("title", ""), paper.get("abstract_text", ""))
    if result.get("zh_title") or result.get("zh_abstract"):
        update_translation(paper_id, result.get("zh_title", ""), result.get("zh_abstract", ""))
    return result
