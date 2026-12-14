"""Baseline Chat with Documents RAG module (v1)."""
from pathlib import Path
import json
import httpx
import numpy as np
from pypdf import PdfReader
from docx import Document

OLLAMA_URL = "http://127.0.0.1:11434"
EMBED_MODEL = "nomic-embed-text"
CHAT_MODEL = "qwen2.5:latest"


def extract_text_from_file(file_path: Path) -> list[dict]:
    """Return list of {page, text} from PDF or DOCX."""
    suffix = file_path.suffix.lower()
    pages = []
    if suffix == ".pdf":
        reader = PdfReader(str(file_path))
        for idx, page in enumerate(reader.pages, start=1):
            txt = (page.extract_text() or "").strip()
            if txt:
                pages.append({"page": idx, "text": txt})
    elif suffix == ".docx":
        doc = Document(str(file_path))
        current_page = 1
        buf = []
        for para in doc.paragraphs:
            xml = para._element.xml
            if 'w:type="page"' in xml and buf:
                pages.append({"page": current_page, "text": "\n".join(buf).strip()})
                current_page += 1
                buf = []
            if para.text.strip():
                buf.append(para.text.strip())
        for table in doc.tables:
            for row in table.rows:
                row_txt = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
                if row_txt:
                    buf.append(row_txt)
        if buf:
            pages.append({"page": current_page, "text": "\n".join(buf).strip()})
    return pages


def chunk_pages(filename: str, pages: list[dict], chunk_size: int = 500, overlap: int = 80) -> list[dict]:
    chunks = []
    for p in pages:
        words = p["text"].split()
        start = 0
        while start < len(words):
            end = start + chunk_size
            piece = " ".join(words[start:end])
            chunks.append({"file": filename, "page": p["page"], "text": piece})
            if end >= len(words):
                break
            start = max(0, end - overlap)
    return chunks


def get_embedding(text: str) -> list[float]:
    resp = httpx.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": EMBED_MODEL, "prompt": text},
        timeout=60.0,
    )
    resp.raise_for_status()
    return resp.json()["embedding"]


def cosine_sim(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.dot(a, b) / denom) if denom > 0 else 0.0


class SimpleVectorIndex:
    def __init__(self, index_path: Path):
        self.index_path = index_path
        self.items: list[dict] = []
        if index_path.exists():
            self.items = json.loads(index_path.read_text(encoding="utf-8"))

    def build_from_folder(self, docs_dir: Path) -> int:
        new_items = []
        for path in sorted(docs_dir.iterdir()):
            if path.suffix.lower() not in {".pdf", ".docx"}:
                continue
            pages = extract_text_from_file(path)
            for ch in chunk_pages(path.name, pages):
                ch["embedding"] = get_embedding(ch["text"])
                new_items.append(ch)
        self.items = new_items
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        self.index_path.write_text(json.dumps(self.items), encoding="utf-8")
        return len(self.items)

    def search(self, query: str, top_k: int = 4) -> list[dict]:
        if not self.items:
            return []
        q_vec = np.array(get_embedding(query), dtype=np.float32)
        scored = []
        for item in self.items:
            score = cosine_sim(q_vec, np.array(item["embedding"], dtype=np.float32))
            scored.append((score, item))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {"file": it["file"], "page": it["page"], "text": it["text"], "score": round(sc, 4)}
            for sc, it in scored[:top_k]
        ]


def generate_answer(question: str, contexts: list[dict]) -> str:
    context_block = "\n\n".join(
        f"[{c['file']}, p.{c['page']}]\n{c['text']}" for c in contexts
    )
    prompt = (
        f"Answer the question using the excerpts below.\n\n"
        f"Excerpts:\n{context_block}\n\nQuestion: {question}\nAnswer:"
    )
    resp = httpx.post(
        f"{OLLAMA_URL}/api/generate",
        json={"model": CHAT_MODEL, "prompt": prompt, "stream": False},
        timeout=120.0,
    )
    resp.raise_for_status()
    return resp.json().get("response", "").strip()
