"""Application configuration."""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"
DB_PATH = BASE_DIR / "literature.db"
JOURNALS_PATH = BASE_DIR / "journals.json"

HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "8000"))
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*")

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")

SEARCH_DEFAULT_ROWS = 20
SEARCH_MAX_ROWS = 50
SEARCH_TIMEOUT = 20

SOURCE_NAMES = {"crossref": "CrossRef", "pubmed": "PubMed", "openalex": "OpenAlex"}


def get_settings() -> dict:
    return {
        "deepseek_configured": bool(DEEPSEEK_API_KEY),
        "deepseek_model": DEEPSEEK_MODEL,
        "sources": list(SOURCE_NAMES.values()),
    }
