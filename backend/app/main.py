"""FastAPI application entry point for LiteratureTracker."""
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from app.api.search import router as search_router
from app.api.analyze import router as analyze_router
from app.api.library import router as library_router
from app.core.config import CORS_ORIGINS

app = FastAPI(title="LiteratureTracker - AI Academic Literature Platform", version="2.0.0", docs_url="/docs", redoc_url="/redoc")

app.add_middleware(CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

app.include_router(search_router, prefix="/api", tags=["Search"])
app.include_router(analyze_router, prefix="/api", tags=["Analysis"])
app.include_router(library_router, prefix="/api", tags=["Library"])

# Serve frontend at root
BASE_DIR = Path(__file__).resolve().parent.parent
frontend_path = BASE_DIR / "frontend"

@app.get("/")
def root():
    return FileResponse(frontend_path / "index.html")

app.mount("/", StaticFiles(directory=str(frontend_path), html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn
    from app.core.config import HOST, PORT
    uvicorn.run("app.main:app", host=HOST, port=PORT, reload=True)
