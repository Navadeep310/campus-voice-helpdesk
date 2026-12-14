"""Campus Voice Helpdesk RAG engine (v2):
- Ordered PDF & DOCX page-aware extraction (with optional pytesseract OCR check)
- Hybrid retrieval: BM25 + multilingual embeddings (bge-m3) merged via RRF
- Language detection (English / Telugu / Hindi) + grounded conflict-aware prompting
"""
from __future__ import annotations

import json
import os
import re
import time
from pathlib import Path
from typing import Generator

import httpx
import numpy as np
from docx import Document
from docx.oxml.table import CT_Tbl
from docx.oxml.text.paragraph import CT_P
from docx.table import Table
from docx.text.paragraph import Paragraph
from pypdf import PdfReader
from rank_bm25 import BM25Okapi

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
EMBED_MODEL = os.getenv("EMBED_MODEL", "bge-m3")
DEFAULT_CHAT_MODEL = os.getenv("CHAT_MODEL", "gemma3:4b")
DEFAULT_SIM_THRESHOLD = float(os.getenv("SIM_THRESHOLD", "0.48"))

REFUSAL_MESSAGES = {
    "en": "I could not find this in the college documents. Please ask the office.",
    "te": (
        "ఈ సమాచారం కళాశాల డాక్యుమెంట్లలో దొరకలేదు. దయచేసి ఆఫీసులో అడగండి. "
        "(I could not find this in the college documents. Please ask the office.)"
    ),
    "hi": (
        "यह जानकारी कॉलेज के दस्तावेज़ों में नहीं मिली। कृपया कार्यालय में पूछें। "
        "(I could not find this in the college documents. Please ask the office.)"
    ),
}

LANG_NAMES = {
    "en": "English",
    "te": "Telugu (using Telugu script)",
    "hi": "Hindi (using Devanagari script)",
}

# Small offline bilingual glossary so BM25 matches English numbers/codes/terms
# even when the student asks in Telugu or Hindi.
CAMPUS_GLOSSARY: dict[str, str] = {
    # Telugu -> English
    "ఫీజు": "fee tuition",
    "రుసుము": "fee",
    "ట్యూషన్": "tuition fee",
    "హాస్టల్": "hostel",
    "మెస్": "mess meal",
    "పరీక్ష": "exam examination",
    "పరీక్షలు": "exam examination",
    "సప్లిమెంటరీ": "supplementary backlog exam fee",
    "రీవాల్యుయేషన్": "re-evaluation",
    "సెలవులు": "holiday vacation break",
    "సెలవు": "holiday",
    "సంక్రాంతి": "sankranti pongal",
    "టైమ్": "timetable timings",
    "సమయం": "timings time",
    "క్లాసులు": "classes timetable",
    "అటెండెన్స్": "attendance",
    "హాజరు": "attendance",
    "స్కాలర్‌షిప్": "scholarship merit",
    "ఉపకారవేతనం": "scholarship",
    "లైబ్రరీ": "library",
    "క్యాషియన్": "caution deposit",
    "డిపాజిట్": "deposit",
    "కర్ఫ్యూ": "curfew gate close",
    "గేటు": "gate curfew",
    "ర్యాగింగ్": "ragging helpline",
    "కాలిక్యులేటర్": "calculator",
    "ఫోన్": "mobile phone",
    "క్రిస్మస్": "christmas",
    "దసరా": "dussehra",
    "దీపావళి": "diwali",
    "అంబులెన్స్": "ambulance medical",
    "వార్డెన్": "warden",
    "లాబ్": "lab",
    "శనివారం": "saturday",
    "తెరుస్తారు": "reopen",
    "వింటర్": "winter",
    "శీతాకాల": "winter break reopen",
    "శీతాకాలపు": "winter break reopen",
    # Hindi -> English
    "फीस": "fee tuition",
    "शुल्क": "fee",
    "ट्यूशन": "tuition fee",
    "हॉस्टल": "hostel",
    "छात्रावास": "hostel",
    "मेस": "mess meal",
    "खाना": "meal mess breakfast lunch dinner",
    "परीक्षा": "exam examination",
    "सप्लीमेंट्री": "supplementary backlog exam fee",
    "री-इवैल्यूएशन": "re-evaluation",
    "पुनर्मूल्यांकन": "re-evaluation",
    "छुट्टी": "holiday vacation",
    "छुट्टियां": "holiday vacation break",
    "छुट्टियाँ": "holiday vacation break",
    "अवकाश": "holiday vacation",
    "संक्रांति": "sankranti pongal",
    "टाइम": "timetable timings",
    "समय": "timings time",
    "कक्षा": "classes timetable",
    "उपस्थिति": "attendance",
    "अटेंडेंस": "attendance",
    "छात्रवृत्ति": "scholarship merit",
    "स्कॉलरशिप": "scholarship",
    "पुस्तकालय": "library",
    "लाइब्रेरी": "library",
    "डिपॉजिट": "deposit caution",
    "कर्फ्यू": "curfew gate close",
    "गेट": "gate curfew",
    "रैगिंग": "ragging helpline",
    "कैलकुलेटर": "calculator",
    "मोबाइल": "mobile phone",
    "वार्डन": "warden",
    "एम्बुलेंस": "ambulance medical",
    "जुर्माना": "fine penalty",
    "लेट": "late fine",
    "शनिवार": "saturday",
}

DATE_PATTERN = re.compile(
    r"(?:Issued\s+Date|Revised\s+Fee\s+Circular\s+Date|Hostel\s+Manual\s+Date|Date)\s*:\s*([0-9]{1,2}\s+[A-Za-z]{3,9}\s+[0-9]{4})",
    re.IGNORECASE,
)


def detect_language(text: str, preferred: str = "auto") -> str:
    """Detect English ('en'), Telugu ('te'), or Hindi ('hi') by Unicode script."""
    if preferred in {"en", "te", "hi"}:
        return preferred
    te_count = sum(1 for ch in text if "\u0C00" <= ch <= "\u0C7F")
    hi_count = sum(1 for ch in text if "\u0900" <= ch <= "\u097F")
    if te_count >= 2 and te_count >= hi_count:
        return "te"
    if hi_count >= 2:
        return "hi"
    return "en"


def _try_ocr_pdf(file_path: Path) -> tuple[list[dict], bool, str]:
    """Attempt pytesseract OCR only when a PDF has no selectable text."""
    try:
        import pytesseract  # type: ignore
        import pypdfium2 as pdfium  # type: ignore
    except ImportError:
        return [], False, "Scanned PDF detected, but pytesseract/pypdfium2 not installed."

    pages = []
    try:
        pdf = pdfium.PdfDocument(str(file_path))
        for idx in range(len(pdf)):
            bitmap = pdf[idx].render(scale=2.0)
            pil_img = bitmap.to_pil()
            txt = pytesseract.image_to_string(pil_img, lang="eng").strip()
            if txt:
                pages.append({"page": idx + 1, "text": txt})
        return pages, True, ""
    except Exception as exc:
        return [], False, f"OCR failed: {exc}"


def extract_text_from_file(file_path: Path) -> dict:
    """Extract ordered page-level text and metadata from PDF or DOCX."""
    suffix = file_path.suffix.lower()
    pages: list[dict] = []
    ocr_used = False
    ocr_note = ""

    if suffix == ".pdf":
        reader = PdfReader(str(file_path))
        for idx, page in enumerate(reader.pages, start=1):
            txt = (page.extract_text() or "").strip()
            if txt:
                pages.append({"page": idx, "text": txt})
        if not pages and len(reader.pages) > 0:
            ocr_pages, ocr_used, ocr_note = _try_ocr_pdf(file_path)
            pages = ocr_pages
    elif suffix == ".docx":
        doc = Document(str(file_path))
        current_page = 1
        buf: list[str] = []

        # Walk body elements in true document order so tables stay on their page.
        for child in doc.element.body.iterchildren():
            if isinstance(child, CT_P):
                para = Paragraph(child, doc)
                if 'w:type="page"' in child.xml and buf:
                    pages.append({"page": current_page, "text": "\n".join(buf).strip()})
                    current_page += 1
                    buf = []
                txt = para.text.strip()
                if txt:
                    buf.append(txt)
            elif isinstance(child, CT_Tbl):
                table = Table(child, doc)
                for row in table.rows:
                    row_txt = " | ".join(c.text.strip() for c in row.cells if c.text.strip())
                    if row_txt:
                        buf.append(row_txt)
        if buf:
            pages.append({"page": current_page, "text": "\n".join(buf).strip()})

    full_text = "\n".join(p["text"] for p in pages)
    m = DATE_PATTERN.search(full_text)
    doc_date = m.group(1) if m else "Unknown date"

    return {
        "file": file_path.name,
        "pages": pages,
        "page_count": len(pages),
        "date": doc_date,
        "ocr_used": ocr_used,
        "ocr_note": ocr_note,
    }


def chunk_pages(
    filename: str,
    pages: list[dict],
    doc_date: str = "Unknown date",
    chunk_size: int = 110,
    overlap: int = 20,
) -> list[dict]:
    """Split each page into compact overlapping chunks for precise citations."""
    chunks: list[dict] = []
    for p in pages:
        words = p["text"].split()
        if not words:
            continue
        start = 0
        while start < len(words):
            end = start + chunk_size
            piece = " ".join(words[start:end])
            chunks.append(
                {
                    "id": f"{filename}::p{p['page']}::w{start}",
                    "file": filename,
                    "page": p["page"],
                    "date": doc_date,
                    "text": piece,
                }
            )
            if end >= len(words):
                break
            start = max(0, end - overlap)
    return chunks


def tokenize_for_bm25(text: str) -> list[str]:
    """Tokenize text while keeping numbers, decimal/time parts, and subject codes."""
    cleaned = text.lower().replace(",", "")
    tokens = re.findall(r"[a-z0-9\u0900-\u097f\u0c00-\u0c7f]+(?:[:.\-/][a-z0-9]+)*", cleaned)
    expanded: list[str] = []
    for tok in tokens:
        expanded.append(tok)
        if tok in CAMPUS_GLOSSARY:
            expanded.extend(CAMPUS_GLOSSARY[tok].split())
    return expanded


def get_embedding(text: str, embed_model: str = EMBED_MODEL) -> list[float]:
    resp = httpx.post(
        f"{OLLAMA_URL}/api/embeddings",
        json={"model": embed_model, "prompt": text, "keep_alive": "30m"},
        timeout=60.0,
    )
    resp.raise_for_status()
    return resp.json()["embedding"]


def cosine_sim(a: np.ndarray, b: np.ndarray) -> float:
    denom = float(np.linalg.norm(a) * np.linalg.norm(b))
    return float(np.dot(a, b) / denom) if denom > 0 else 0.0


class HybridRAGIndex:
    """In-memory hybrid index (BM25 + dense multilingual embeddings) persisted to JSON."""

    def __init__(self, index_path: Path, embed_model: str = EMBED_MODEL):
        self.index_path = index_path
        self.embed_model = embed_model
        self.items: list[dict] = []
        self.files: list[dict] = []
        self._matrix: np.ndarray | None = None
        self._bm25: BM25Okapi | None = None
        if index_path.exists():
            self._load()

    def _load(self) -> None:
        raw = json.loads(self.index_path.read_text(encoding="utf-8"))
        if isinstance(raw, list):
            # Migrate legacy v1 list format transparently
            self.items = raw
            self.files = []
        else:
            self.items = raw.get("items", [])
            self.files = raw.get("files", [])
            self.embed_model = raw.get("embed_model", self.embed_model)
        self._rebuild_memory_structures()

    def _rebuild_memory_structures(self) -> None:
        if not self.items:
            self._matrix = None
            self._bm25 = None
            return
        vecs = np.array([it["embedding"] for it in self.items], dtype=np.float32)
        norms = np.linalg.norm(vecs, axis=1, keepdims=True)
        norms = np.where(norms == 0, 1.0, norms)
        self._matrix = vecs / norms
        corpus = [tokenize_for_bm25(f"{it['file']} {it['text']}") for it in self.items]
        self._bm25 = BM25Okapi(corpus)

    def build_from_folder(self, docs_dir: Path) -> dict:
        new_items: list[dict] = []
        new_files: list[dict] = []
        for path in sorted(docs_dir.iterdir()):
            if path.suffix.lower() not in {".pdf", ".docx"}:
                continue
            extracted = extract_text_from_file(path)
            chunks = chunk_pages(
                path.name,
                extracted["pages"],
                doc_date=extracted["date"],
            )
            for ch in chunks:
                ch["embedding"] = get_embedding(ch["text"], self.embed_model)
                new_items.append(ch)
            new_files.append(
                {
                    "file": path.name,
                    "pages": extracted["page_count"],
                    "chunks": len(chunks),
                    "date": extracted["date"],
                    "ocr_used": extracted["ocr_used"],
                    "ocr_note": extracted["ocr_note"],
                    "size_kb": round(path.stat().st_size / 1024, 1),
                }
            )
        self.items = new_items
        self.files = new_files
        self.index_path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "embed_model": self.embed_model,
            "files": self.files,
            "items": self.items,
        }
        self.index_path.write_text(json.dumps(payload), encoding="utf-8")
        self._rebuild_memory_structures()
        return {"files": len(self.files), "chunks": len(self.items)}

    def search(self, query: str, top_k: int = 5, rrf_k: int = 60) -> dict:
        if not self.items or self._matrix is None or self._bm25 is None:
            return {"hits": [], "max_cosine": 0.0, "max_bm25": 0.0}

        q_vec = np.array(get_embedding(query, self.embed_model), dtype=np.float32)
        q_norm = float(np.linalg.norm(q_vec))
        q_unit = q_vec / q_norm if q_norm > 0 else q_vec
        cos_scores = self._matrix @ q_unit

        q_tokens = tokenize_for_bm25(query)
        bm25_scores = self._bm25.get_scores(q_tokens) if q_tokens else np.zeros(len(self.items))

        sem_order = np.argsort(-cos_scores)
        bm25_order = np.argsort(-bm25_scores)

        sem_ranks = {int(idx): rank for rank, idx in enumerate(sem_order, start=1)}
        bm25_ranks = {int(idx): rank for rank, idx in enumerate(bm25_order, start=1)}

        has_bm25_match = float(np.max(bm25_scores)) > 0.0
        combined: list[tuple[float, int]] = []
        for idx in range(len(self.items)):
            rrf = 1.0 / (rrf_k + sem_ranks[idx])
            if has_bm25_match and bm25_scores[idx] > 0:
                rrf += 1.0 / (rrf_k + bm25_ranks[idx])
            combined.append((rrf, idx))

        combined.sort(key=lambda x: x[0], reverse=True)
        hits = []
        for rrf_score, idx in combined[:top_k]:
            it = self.items[idx]
            hits.append(
                {
                    "id": it.get("id", f"{it['file']}::p{it['page']}"),
                    "file": it["file"],
                    "page": it["page"],
                    "date": it.get("date", "Unknown date"),
                    "text": it["text"],
                    "cosine": round(float(cos_scores[idx]), 4),
                    "bm25": round(float(bm25_scores[idx]), 4),
                    "rrf": round(float(rrf_score), 5),
                }
            )
        return {
            "hits": hits,
            "max_cosine": round(float(np.max(cos_scores)), 4),
            "max_bm25": round(float(np.max(bm25_scores)), 4),
        }


STOPWORDS = {
    "demo", "college", "engineering", "technology", "circular", "date", "issued",
    "the", "and", "for", "with", "from", "are", "per", "that", "this", "all",
    "students", "student", "academic", "2026", "2027", "ref", "page",
}


def find_sentence_conflicts(contexts: list[dict], query: str) -> list[dict]:
    """Detect pairs of excerpts from different dated documents that share query topic
    words in a sentence/clause but state differing numbers, times, or dates.
    """
    if len(contexts) < 2:
        return []
    q_words = set(tokenize_for_bm25(query)) - STOPWORDS
    # Group best chunk per file
    by_file: dict[str, dict] = {}
    for c in contexts:
        f = c["file"]
        if f not in by_file:
            by_file[f] = c
    if len(by_file) < 2:
        return []

    def split_clauses(txt: str) -> list[str]:
        # Keep table rows ("col1 | col2") and "Rs. 1,200" intact; split only at real sentence endings.
        parts = re.split(r"(?<!\bRs\.)(?<!\bp\.)(?<!\bext\.)(?<!\bNo\.)(?<=[.!?])\s+|\n+", txt)
        return [s.strip() for s in parts if len(s.strip()) > 15]

    num_re = re.compile(r"\b\d[\d,.:/\-]*\b")
    docs = list(by_file.values())
    best_score = (0, 0)
    best_conflict: dict | None = None

    for i in range(len(docs)):
        for j in range(i + 1, len(docs)):
            d1, d2 = docs[i], docs[j]
            if d1.get("date") == d2.get("date"):
                continue
            for s1 in split_clauses(d1["text"]):
                w1 = set(re.findall(r"[a-z]{4,}", s1.lower())) - STOPWORDS
                if q_words and not (w1 & q_words):
                    continue
                n1 = set(num_re.findall(s1)) - {"2026", "2027"}
                if not n1:
                    continue
                for s2 in split_clauses(d2["text"]):
                    w2 = set(re.findall(r"[a-z]{4,}", s2.lower())) - STOPWORDS
                    shared = w1 & w2
                    q_hits = len(shared & q_words) if q_words else len(shared)
                    if q_hits >= 1 and len(shared) >= 2:
                        n2 = set(num_re.findall(s2)) - {"2026", "2027"}
                        if n2 and n1 != n2:
                            score = (q_hits, len(shared))
                            if score > best_score:
                                best_score = score
                                best_conflict = {
                                    "doc1": d1["file"],
                                    "page1": d1["page"],
                                    "date1": d1.get("date", "Unknown"),
                                    "quote1": s1[:280],
                                    "doc2": d2["file"],
                                    "page2": d2["page"],
                                    "date2": d2.get("date", "Unknown"),
                                    "quote2": s2[:280],
                                }
    return [best_conflict] if best_conflict else []


def build_grounded_messages(
    question: str,
    contexts: list[dict],
    lang: str,
    history: list[dict] | None = None,
    conflicts: list[dict] | None = None,
) -> list[dict]:
    """Build compact grounded chat messages (static system prompt for KV caching)."""
    lang_label = LANG_NAMES.get(lang, "English")
    excerpts = "\n".join(
        f"[{c['file']}, p.{c['page']}] (Date: {c.get('date', 'Unknown')}): {c['text']}"
        for c in contexts
    )

    system_prompt = (
        "You are Campus Voice Helpdesk for Demo College. Follow these strict rules:\n"
        "1. Write a full 1-2 sentence answer ONLY in the requested Answer Language.\n"
        "2. Use ONLY facts explicitly stated in EXCERPTS. Never guess or invent numbers.\n"
        "3. Quote the exact fact (amount, date, time, code, rule) and ALWAYS cite [filename, p.N].\n"
        "4. If two EXCERPTS give different values for the same question, DO NOT refuse — report BOTH values, BOTH dates, and BOTH [filename, p.N] citations.\n"
        "5. Only if EXCERPTS contain NO answer at all, reply ONLY with: REFUSE"
    )

    messages: list[dict] = [{"role": "system", "content": system_prompt}]
    if history:
        for turn in history[-3:]:
            q = (turn.get("question") or "").strip()
            a = (turn.get("answer") or "").strip()
            if q and a:
                messages.append({"role": "user", "content": q})
                messages.append({"role": "assistant", "content": a})

    conflict_block = ""
    if conflicts:
        cf = conflicts[0]
        conflict_block = (
            f"\nCONFLICTING CIRCULARS FOUND (DO NOT REFUSE — report BOTH): "
            f"[{cf['doc1']}, p.{cf['page1']} ({cf['date1']})] says \"{cf['quote1']}\" "
            f"AND [{cf['doc2']}, p.{cf['page2']} ({cf['date2']})] says \"{cf['quote2']}\"."
        )

    user_content = (
        f"EXCERPTS:\n{excerpts}{conflict_block}\n\n"
        f"Answer Language: {lang_label}\n"
        f"QUESTION: {question}"
    )
    messages.append({"role": "user", "content": user_content})
    return messages


def normalize_answer_or_refusal(raw_text: str, lang: str) -> tuple[str, bool]:
    text = raw_text.strip()
    upper = text.upper()
    if (
        not text
        or re.search(r"\bREFUSE\b", text) is not None
        or "I COULD NOT FIND THIS IN THE COLLEGE DOCUMENTS" in upper
        or "DO NOT CONTAIN INFORMATION" in upper
        or "NOT MENTIONED IN THE" in upper
    ):
        return REFUSAL_MESSAGES.get(lang, REFUSAL_MESSAGES["en"]), True
    return text, False


def ask_question(
    index: HybridRAGIndex,
    question: str,
    lang: str = "auto",
    history: list[dict] | None = None,
    chat_model: str = DEFAULT_CHAT_MODEL,
    sim_threshold: float = DEFAULT_SIM_THRESHOLD,
    top_k: int = 4,
) -> dict:
    detected_lang = detect_language(question, preferred=lang)
    search_res = index.search(question, top_k=top_k)
    hits = search_res["hits"]
    max_cos = search_res["max_cosine"]

    if not hits or max_cos < sim_threshold:
        return {
            "answer": REFUSAL_MESSAGES.get(detected_lang, REFUSAL_MESSAGES["en"]),
            "refused": True,
            "lang": detected_lang,
            "max_cosine": max_cos,
            "max_bm25": search_res["max_bm25"],
            "sources": hits,
            "first_token_s": 0.0,
            "total_s": 0.0,
        }

    conflicts = find_sentence_conflicts(hits, question)
    messages = build_grounded_messages(question, hits, detected_lang, history=history, conflicts=conflicts)
    t0 = time.perf_counter()
    first_token_s = None
    chunks: list[str] = []

    with httpx.stream(
        "POST",
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": chat_model,
            "messages": messages,
            "stream": True,
            "keep_alive": "30m",
            "options": {"temperature": 0.0, "num_ctx": 2048, "num_predict": 220, "repeat_penalty": 1.1},
        },
        timeout=120.0,
    ) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines():
            if not line:
                continue
            data = json.loads(line)
            delta = data.get("message", {}).get("content", "")
            if delta:
                if first_token_s is None:
                    first_token_s = time.perf_counter() - t0
                chunks.append(delta)
            if data.get("done"):
                break

    total_s = time.perf_counter() - t0
    raw_answer = "".join(chunks).strip()
    answer, refused = normalize_answer_or_refusal(raw_answer, detected_lang)

    if not refused and conflicts:
        cf = conflicts[0]
        if cf["doc1"].lower() not in answer.lower() or cf["doc2"].lower() not in answer.lower():
            conflict_note = (
                f"\nConflict note: [{cf['doc1']}, p.{cf['page1']} | {cf['date1']}] says "
                f"\"{cf['quote1']}\", whereas [{cf['doc2']}, p.{cf['page2']} | {cf['date2']}] "
                f"says \"{cf['quote2']}\"."
            )
            answer = answer + conflict_note

    return {
        "answer": answer,
        "refused": refused,
        "lang": detected_lang,
        "max_cosine": max_cos,
        "max_bm25": search_res["max_bm25"],
        "conflicts": conflicts if not refused else [],
        "sources": [] if refused else hits,
        "first_token_s": round(first_token_s or total_s, 3),
        "total_s": round(total_s, 3),
    }


def stream_question_events(
    index: HybridRAGIndex,
    question: str,
    lang: str = "auto",
    history: list[dict] | None = None,
    chat_model: str = DEFAULT_CHAT_MODEL,
    sim_threshold: float = DEFAULT_SIM_THRESHOLD,
    top_k: int = 4,
) -> Generator[str, None, None]:
    """Yield Server-Sent Events (SSE) for low-latency streaming UI."""
    detected_lang = detect_language(question, preferred=lang)
    yield f"data: {json.dumps({'type': 'stage', 'stage': 'retrieving', 'lang': detected_lang})}\n\n"

    search_res = index.search(question, top_k=top_k)
    hits = search_res["hits"]
    max_cos = search_res["max_cosine"]

    if not hits or max_cos < sim_threshold:
        refusal = REFUSAL_MESSAGES.get(detected_lang, REFUSAL_MESSAGES["en"])
        yield f"data: {json.dumps({'type': 'sources', 'sources': [], 'max_cosine': max_cos, 'refused': True})}\n\n"
        yield f"data: {json.dumps({'type': 'token', 'delta': refusal})}\n\n"
        yield f"data: {json.dumps({'type': 'done', 'answer': refusal, 'refused': True, 'lang': detected_lang, 'first_token_s': 0.0, 'total_s': 0.0})}\n\n"
        return

    conflicts = find_sentence_conflicts(hits, question)
    yield f"data: {json.dumps({'type': 'sources', 'sources': hits, 'conflicts': conflicts, 'max_cosine': max_cos, 'refused': False})}\n\n"
    yield f"data: {json.dumps({'type': 'stage', 'stage': 'generating', 'lang': detected_lang})}\n\n"

    messages = build_grounded_messages(question, hits, detected_lang, history=history, conflicts=conflicts)
    t0 = time.perf_counter()
    first_token_s = None
    buf: list[str] = []
    buffered_prefix = ""
    streaming_started = False

    with httpx.stream(
        "POST",
        f"{OLLAMA_URL}/api/chat",
        json={
            "model": chat_model,
            "messages": messages,
            "stream": True,
            "keep_alive": "30m",
            "options": {"temperature": 0.0, "num_ctx": 2048, "num_predict": 220, "repeat_penalty": 1.1},
        },
        timeout=120.0,
    ) as resp:
        resp.raise_for_status()
        for line in resp.iter_lines():
            if not line:
                continue
            data = json.loads(line)
            delta = data.get("message", {}).get("content", "")
            if delta:
                if first_token_s is None:
                    first_token_s = time.perf_counter() - t0
                buf.append(delta)
                # Buffer first ~10 chars to avoid flashing "REFUSE" before normalizing
                if not streaming_started:
                    buffered_prefix += delta
                    if len(buffered_prefix.strip()) >= 7:
                        if buffered_prefix.strip().upper().startswith("REFUSE"):
                            continue
                        streaming_started = True
                        yield f"data: {json.dumps({'type': 'token', 'delta': buffered_prefix})}\n\n"
                else:
                    yield f"data: {json.dumps({'type': 'token', 'delta': delta})}\n\n"
            if data.get("done"):
                break

    total_s = time.perf_counter() - t0
    raw_answer = "".join(buf).strip()
    answer, refused = normalize_answer_or_refusal(raw_answer, detected_lang)

    if not streaming_started:
        yield f"data: {json.dumps({'type': 'token', 'delta': answer})}\n\n"
    elif not refused and conflicts:
        cf = conflicts[0]
        if cf["doc1"].lower() not in answer.lower() or cf["doc2"].lower() not in answer.lower():
            conflict_note = (
                f"\nConflict note: [{cf['doc1']}, p.{cf['page1']} | {cf['date1']}] says "
                f"\"{cf['quote1']}\", whereas [{cf['doc2']}, p.{cf['page2']} | {cf['date2']}] "
                f"says \"{cf['quote2']}\"."
            )
            answer = answer + conflict_note
            yield f"data: {json.dumps({'type': 'token', 'delta': conflict_note})}\n\n"

    yield f"data: {json.dumps({'type': 'done', 'answer': answer, 'refused': refused, 'lang': detected_lang, 'conflicts': conflicts if not refused else [], 'first_token_s': round(first_token_s or total_s, 3), 'total_s': round(total_s, 3)})}\n\n"
