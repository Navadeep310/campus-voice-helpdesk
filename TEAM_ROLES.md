# Team Roles & Exhibition Readiness Checklist (4 Members)

## Role 1: Build & Backend Lead
**Owns:** Python environment, Ollama models (`bge-m3`, `gemma3:4b`), `rag.py`, `main.py`, `run.ps1`, `run_checks.py`.
- [ ] Verify `ollama list` has `bge-m3` and `gemma3:4b` pre-pulled on the exhibition laptop.
- [ ] Run `.\.venv\Scripts\python.exe run_checks.py` cleanly before leaving for the venue.
- [ ] Launch via `.\run.ps1` 15 minutes before judges arrive so models stay warm in RAM.
- [ ] Test full Airplane Mode / Wi-Fi OFF operation.
- **Number to hit:** **100% pass** on `run_checks.py` and **0 crashes** during exhibition hours.

## Role 2: Documents & Test Questions Lead
**Owns:** `documents/`, `scripts/generate_demo_docs.py`, `tests/eval_questions.json`, `eval_rag.py`.
- [ ] Confirm only approved circulars (or fictional Demo College docs) are loaded—zero student PII.
- [ ] Verify all 6 PDF/DOCX documents show clean page numbers and dates in `/admin`.
- [ ] Prepare 2–3 live "judge challenge" questions (one answerable, one conflict, one unanswerable).
- [ ] Know the exact page & date for every Demo College conflict (`Rs. 1,200` vs `1,500`; `9:30 PM` vs `9:00 PM`; `Jan 04` vs `Jan 06`).
- **Number to hit:** **94.3%+** answerable accuracy and **90%+** refusal rate on the 45-question test set.

## Role 3: UI & Voice Lead
**Owns:** `static/index.html`, `static/admin.html`, `static/style.css`, `static/motion.js`, `static/app.js`.
- [ ] Test browser zoom (`100%` / `110%`) in full-screen (`F11`) so visitors read answers from 3 feet away.
- [ ] Check the `Voices:` indicator pill and test Windows TTS volume on laptop speakers.
- [ ] Verify the `AcousticNeuralOrb`, pipeline SVG trace, and 8 sample buttons work smoothly.
- [ ] Keep the 60-second offline backup MP4 video ready on Desktop + USB drive.
- **Number to hit:** **< 0.5 seconds** for matched Sources & Pipeline trace to appear after clicking Ask.

## Role 4: Pitch & Poster Lead
**Owns:** `DEMO_SCRIPT.md`, `POSTER.md`, `SLIDES.md`, visitor handoff & Q&A.
- [ ] Print/mount the poster from `POSTER.md` and rehearse the 60-second script 5 times with a timer.
- [ ] Memorize the 3 backup lines in `DEMO_SCRIPT.md` in case Wi-Fi/mic/CPU hiccups.
- [ ] Practice explaining *Hybrid Search (BM25 + embeddings)* and *Truth Gate* in 2 simple sentences for judges.
- [ ] Greet walk-up visitors and let them click a sample question within 10 seconds of arriving.
- **Number to hit:** **60 seconds** end-to-end live demo (EN conflict + TE + HI + refusal).
