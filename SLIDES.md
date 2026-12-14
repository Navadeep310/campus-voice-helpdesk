# Campus Voice Helpdesk — 5-Slide Exhibition Outline

## Slide 1: The Campus Problem
- Students constantly ask repetitive questions: exam fees, passing marks, hostel curfew, holiday reopening, scholarship criteria.
- Circulars are scattered across multi-page PDFs and DOCX notices—often updated by newer circulars.
- **Goal:** Give any visitor an accurate, cited answer in **English, Telugu, or Hindi** in under a minute, **100% offline**.

## Slide 2: Demo & Truthfulness First
- Live walk-up kiosk: speak or click a sample question (`EN / తెలుగు / हिन्दी`).
- **Zero Guessing Rule:** Every answer quotes the fact and cites `[filename, p.N]`.
- **Conflict Awareness:** Shows both circular dates when rules change (`Rs. 1,200` on `05 Sep` vs `Rs. 1,500` on `12 Oct`).
- **Safe Refusal:** Unanswerable questions (e.g., Wi-Fi password) trigger *"I could not find this in the college documents. Please ask the office."*

## Slide 3: How It Works (Simple Architecture)
- **Step 1 — Ingest (`/admin`):** Extract page-accurate text from PDFs (`pypdf` + optional `pytesseract` OCR) and DOCXs (`python-docx`).
- **Step 2 — Hybrid Retrieval:** Combine **BM25** (exact codes/fees like `CS301`, `1,500`) + **`bge-m3`** (cross-lingual meaning for Telugu/Hindi) via **Reciprocal Rank Fusion (RRF)**.
- **Step 3 — Truth Gate & Local LLM:** Reject queries below `cosine 0.48`; stream grounded answers from local **`gemma3:4b`** via Ollama with 3-turn memory.

## Slide 4: Model Comparison & Benchmark Results (45 Questions)
- Tested 4 local models on our 16 GB RAM CPU laptop (`18 EN / 14 TE / 13 HI`, `5` conflicts, `10` unanswerables):
  - `gemma3:1b`: 48.6% overall, 9.1% Telugu (8.49s TTFB)
  - `qwen2.5:1.5b`: 71.4% overall, 45.5% Telugu, 17.1% citations (**4.70s** TTFB)
  - `qwen2.5:3b`: 68.6% overall, 45.5% Telugu, 65.7% citations (9.14s TTFB)
  - **`gemma3:4b` (Winner, `th=0.48`):** **94.3% overall** (**100% EN / 90.9% TE / 90.0% HI**), **94.3% citations**, **90.0% refusals** (15.36s TTFB; Sources appear in **< 0.4s**).

## Slide 5: Privacy, Offline Readiness & Next Steps
- **Privacy by Design:** Zero student personal data, zero query logging, zero cloud API keys.
- **Offline Ready:** Typing, hybrid search, and Ollama run with Wi-Fi turned off.
- **Next Steps:** Teacher/office sign-off to swap Demo College PDFs for real college circulars, plus installing Windows Telugu/Hindi offline TTS packs.
