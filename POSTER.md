# Campus Voice Helpdesk — Exhibition Poster (`[Jan 2027]`)

## Title
**Campus Voice Helpdesk: Truthful Multilingual AI for College Circulars**

## One-Line Pitch
Ask any question about timetables, exams, fees, holidays, or hostels in **English, Telugu, or Hindi** — and get a **100% offline, page-cited answer** that never guesses.

---

## How It Works in 3 Steps

1. **Hybrid Search (`BM25 + bge-m3` with RRF):**
   Combines exact keyword/code matching (`CS301`, `Rs. 1,500`) with cross-lingual semantic search (`bge-m3`) so Telugu and Hindi questions retrieve the right English circulars (`100% recall@4`).
2. **Truth Gate & Conflict Detector (`cos >= 0.48`):**
   Checks similarity and compares circular issue dates. If two circulars disagree (e.g., old vs. revised fee), it flags both; if the answer isn't in the docs, it refuses politely instead of hallucinating.
3. **Local Streaming Voice & Kiosk UI (`gemma3:4b`):**
   Streams cited `[filename, p.N]` answers locally via Ollama with zero cloud APIs, paired with an audio-reactive orb, live RAG trace, and 3-turn memory.

---

## Benchmark Numbers (45-Question Test Set · 16 GB RAM CPU Laptop)

| Metric | Score (`gemma3:4b`, `th=0.48`) |
| :--- | :---: |
| **Hybrid Retrieval Recall@4** | **100.0%** (35 / 35) |
| **Overall Answerable + Conflict Accuracy** | **94.3%** |
| **English Accuracy** | **100.0%** |
| **Telugu (`తెలుగు`) Accuracy** | **90.9%** |
| **Hindi (`हिन्दी`) Accuracy** | **90.0%** |
| **Citation Accuracy (`[file, p.N]` verified)** | **94.3%** |
| **Truthful Refusal Rate (Unanswerables)** | **90.0%** |
| **Cloud API Cost / Student Data Logged** | **\$0 / Zero** |
