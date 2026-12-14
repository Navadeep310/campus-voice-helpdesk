# Campus Voice Helpdesk (Demo College)

A truthful, offline-capable multilingual campus helpdesk built with **FastAPI**, **Ollama**, **BM25 + `bge-m3` Hybrid Search**, and a **vanilla HTML/CSS/JS UI** with custom Canvas/SVG motion graphics.

- Answers student questions in **English, Telugu (`తెలుగు`), and Hindi (`हिन्दी`)** using **only** uploaded college PDF/DOCX circulars.
- Every fact is quoted with `[filename, p.N]` citations; conflicting circulars report **both** dates and values; out-of-scope questions refuse politely (`"I could not find this in the college documents. Please ask the office."`).
- Original baseline v1 app is preserved untouched in `original_backup/`.

---

## Setup (6 Commands or Fewer)

### Windows (PowerShell)
```powershell
ollama pull bge-m3 && ollama pull gemma3:4b
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts\generate_demo_docs.py
uvicorn main:app --host 127.0.0.1 --port 8000
```
*(Or simply run `.\run.ps1` after installing dependencies to auto-warm models and start the server. If using `uv`, replace `python -m venv`/`pip` with `uv venv --python 3.12` and `uv pip install -r requirements.txt`.)*

### Linux / macOS
```bash
ollama pull bge-m3 && ollama pull gemma3:4b
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python scripts/generate_demo_docs.py
uvicorn main:app --host 127.0.0.1 --port 8000
```
*(Or run `chmod +x run.sh && ./run.sh`.)*

Open **`http://127.0.0.1:8000`** for the helpdesk and **`http://127.0.0.1:8000/admin`** to upload circulars, inspect OCR status, or re-index.

---

## One-Command Verification

Run all offline & local-Ollama checks in one command:
```powershell
.\.venv\Scripts\python.exe run_checks.py
```
Add `--full-eval` to run the entire 45-question accuracy/latency benchmark (`eval_rag.py`).

---

## Key Project Files

- `main.py` — FastAPI server (`/`, `/admin`, `/health`, `/documents`, `/upload`, `/reindex`, `/ask`, `/ask/stream`).
- `rag.py` — Page-aware PDF/DOCX extractor, BM25 + `bge-m3` RRF hybrid search, language detection, conflict detector, and grounded prompting.
- `static/index.html`, `static/style.css`, `static/motion.js`, `static/app.js` — Exhibition UI with `AcousticNeuralOrb` audio visualizer, SVG RAG pipeline trace, 8 EN/TE/HI sample buttons, voice input/output, and 3-turn memory.
- `static/admin.html` — Drag-and-drop circular upload, re-indexing, and OCR status viewer.
- `eval_rag.py` & `tests/eval_questions.json` — 45-question EN/TE/HI benchmark (answerables, conflicts, unanswerables).
- `run_checks.py` — Single-command verification runner.
- `original_backup/` — Untouched baseline "Chat with Documents" v1 app.

---

## Offline & Voice Notes

- **100% Offline:** Typed questions, hybrid search (`BM25` + `bge-m3`), `gemma3:4b`, and `/admin` re-indexing work with **Wi-Fi turned completely off**.
- **Microphone (`Web Speech API`):** Chrome/Edge speech-to-text typically requires internet access; in a noisy or offline exhibition hall, use typing or the 8 clickable sample questions.
- **Text-to-Speech (`speechSynthesis`):** Works offline for any voice installed in Windows/Linux (check the `Voices:` badge in the top bar; install Windows Telugu/Hindi Language Speech Packs if offline Telugu/Hindi audio is needed).
