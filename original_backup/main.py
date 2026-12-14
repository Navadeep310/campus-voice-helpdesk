"""Baseline Chat with Documents FastAPI server (v1)."""
from pathlib import Path
import shutil
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from rag import SimpleVectorIndex, generate_answer

BASE_DIR = Path(__file__).resolve().parent
DOCS_DIR = BASE_DIR / "documents"
INDEX_PATH = BASE_DIR / "data" / "index.json"
STATIC_DIR = BASE_DIR / "static"

DOCS_DIR.mkdir(parents=True, exist_ok=True)
app = FastAPI(title="Chat with Documents (Baseline)")
app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")
index = SimpleVectorIndex(INDEX_PATH)


class AskRequest(BaseModel):
    question: str


@app.get("/")
def home():
    return FileResponse(str(STATIC_DIR / "index.html"))


@app.post("/upload")
async def upload_doc(file: UploadFile = File(...)):
    dest = DOCS_DIR / Path(file.filename).name
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    count = index.build_from_folder(DOCS_DIR)
    return {"uploaded": dest.name, "chunks": count}


@app.post("/ask")
def ask(req: AskRequest):
    hits = index.search(req.question, top_k=4)
    answer = generate_answer(req.question, hits) if hits else "No documents indexed yet."
    return {"answer": answer, "sources": hits}
