"""Pydantic models for request/response validation."""
from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field


class PaperBase(BaseModel):
    title: str = ""
    authors: str = ""
    year: Optional[int] = None
    doi: str = ""
    pmid: str = ""
    arxiv_id: str = ""
    journal: str = ""
    abstract: str = Field(default="", alias="abstract_text")
    keywords: str = ""
    source: str = ""
    if_value: float = 0.0
    model_config = {"populate_by_name": True}


class SearchRequest(BaseModel):
    query: str = ""
    rows: int = 20
    year_from: Optional[int] = None
    year_to: Optional[int] = None
    if_min: Optional[float] = None
    if_max: Optional[float] = None
    sources: Optional[list[str]] = None
    translate_cn: bool = False


class SearchResult(BaseModel):
    title: str = ""
    authors: str = ""
    year: Optional[int] = None
    doi: str = ""
    pmid: str = ""
    arxiv_id: str = ""
    journal: str = ""
    abstract: str = ""
    keywords: str = ""
    source: str = ""
    if_value: float = 0.0


class SearchResponse(BaseModel):
    total: int = 0
    results: list[SearchResult] = []
    source_status: dict = {}


class BatchAnalyzeRequest(BaseModel):
    paper_ids: Optional[list[int]] = None


class ExportRequest(BaseModel):
    format: str = "ris"


class GraphRequest(BaseModel):
    threshold: float = 0.3
    min_score: float = 0.0


class ImportBibtexRequest(BaseModel):
    bibtex: str = ""


class AddPaperRequest(BaseModel):
    paper: PaperBase
    workspace_id: Optional[int] = None


class WorkspaceCreate(BaseModel):
    name: str


class SelectRequest(BaseModel):
    selected: bool = True


class MoveRequest(BaseModel):
    workspace_id: int = 0
