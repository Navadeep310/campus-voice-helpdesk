"""Campus Voice Helpdesk FastAPI server (v2)."""
from __future__ import annotations

import shutil
from pathlib import Path

import httpx
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from rag import (
    DEFAULT_CHAT_MODEL,
    DEFAULT_SIM_THRESHOLD,
    EMBED_MODEL,
    OLLAMA_URL,
    HybridRAGIndex,
    ask_question,
    stream_question_events,
)

BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "documents"
INDEX_PATH = BASE_DIR / "data" / "index.json"
STATIC_DIR = BASE_DIR / "static"

DOCS_DIR.mkdir(parents=True, exist_ok=True)
app = FastAPI(title="Campus Voice Helpdesk")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
index = HybridRAGIndex(INDEX_PATH)


@app.on_event("startup")
def ensure_index_ready():
    if not index.items and any(p.suffix.lower() in {".pdf", ".docx"} for p in DOCS_DIR.iterdir()):
        try:
            index.build_from_folder(DOCS_DIR)
        except Exception:
            pass


class AskRequest(BaseModel):
    question: str
    lang: str = "auto"
    history: list[dict] = Field(default_factory=list)
    model: str = DEFAULT_CHAT_MODEL
    sim_threshold: float = DEFAULT_SIM_THRESHOLD


@app.get("/")
def home():
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/admin")
def admin_page():
    admin_html = STATIC_DIR / "admin.html"
    if admin_html.exists():
        return FileResponse(str(admin_html))
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.get("/health")
def health():
    ollama_ok = False
    models: list[str] = []
    try:
        r = httpx.get(f"{OLLAMA_URL}/api/tags", timeout=3.0)
        if r.status_code == 200:
            ollama_ok = True
            models = [m["name"] for m in r.json().get("models", [])]
    except Exception:
        pass
    return {
        "status": "ok",
        "ollama_ok": ollama_ok,
        "models": models,
        "embed_model": EMBED_MODEL,
        "chat_model": DEFAULT_CHAT_MODEL,
        "sim_threshold": DEFAULT_SIM_THRESHOLD,
        "indexed_files": len(index.files),
        "indexed_chunks": len(index.items),
    }


@app.get("/documents")
def list_documents():
    return {
        "files": index.files,
        "total_chunks": len(index.items),
        "embed_model": index.embed_model,
    }


@app.post("/reindex")
def reindex():
    stats = index.build_from_folder(DOCS_DIR)
    return {"reindexed": True, **stats, "files_detail": index.files}


@app.post("/upload")
async def upload_doc(file: UploadFile = File(...)):
    filename = Path(file.filename or "").name
    if Path(filename).suffix.lower() not in {".pdf", ".docx"}:
        raise HTTPException(status_code=400, detail="Only .pdf and .docx files are supported.")
    dest = DOCS_DIR / filename
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    stats = index.build_from_folder(DOCS_DIR)
    return {"uploaded": filename, **stats, "files_detail": index.files}


@app.delete("/documents/{filename}")
def delete_doc(filename: str):
    safe_name = Path(filename).name
    if safe_name != filename or Path(safe_name).suffix.lower() not in {".pdf", ".docx"}:
        raise HTTPException(status_code=400, detail="Invalid filename.")
    target = DOCS_DIR / safe_name
    if not target.exists():
        raise HTTPException(status_code=404, detail="Document not found.")
    target.unlink()
    stats = index.build_from_folder(DOCS_DIR)
    return {"deleted": safe_name, **stats, "files_detail": index.files}


@app.post("/ask")
def ask(req: AskRequest):
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    return ask_question(
        index=index,
        question=req.question.strip(),
        lang=req.lang,
        history=req.history,
        chat_model=req.model,
        sim_threshold=req.sim_threshold,
    )


@app.post("/ask/stream")
def ask_stream(req: AskRequest):
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="Question cannot be empty.")
    return StreamingResponse(
        stream_question_events(
            index=index,
            question=req.question.strip(),
            lang=req.lang,
            history=req.history,
            chat_model=req.model,
            sim_threshold=req.sim_threshold,
        ),
        media_type="text/event-stream",
    )
