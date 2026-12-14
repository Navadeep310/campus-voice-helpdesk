# 60-Second Stage Demo Script — Campus Voice Helpdesk

**Setup before judges arrive:** Run `.\run.ps1` (pre-warms `bge-m3` and `gemma3:4b` in RAM), open `http://127.0.0.1:8000` in full-screen browser, and keep Wi-Fi **OFF** to prove local execution.

---

## Minute-by-Minute Script (60 Seconds)

- **0:00 – 0:10 | Hook (10s):**
  > "Students waste hours hunting through PDFs and notice boards for exam fees, hostel timings, and holidays. Meet **Campus Voice Helpdesk**: an offline AI assistant that answers in **English, Telugu, or Hindi** — strictly from official college circulars, with exact page citations, and **never guesses**."

- **0:10 – 0:24 | Demo 1 — English Conflict Check (14s):**
  *Click sample button:* **"What is the supplementary exam fee per subject?"**
  > "Watch the pipeline: BM25 plus multilingual `bge-m3` retrieve matching pages in 0.4 seconds. Notice the amber **Conflict Alert** — Exam Rules (05 Sep) says **Rs. 1,200**, while the revised Finance Circular (12 Oct) says **Rs. 1,500**. Instead of guessing one, it shows **both** circulars and dates."

- **0:24 – 0:36 | Demo 2 — Telugu Question (12s):**
  *Click sample button:* **"మొదటి సంవత్సరం బి.టెక్ క్లాసులు ఏ బ్లాక్‌లో జరుగుతాయి?"**
  > "A student asks in Telugu — even though our circulars are in English, `bge-m3` bridges the language gap and answers in Telugu with `[01_Academic_Timetable_2026_27.pdf, p.1]`."

- **0:36 – 0:48 | Demo 3 — Hindi Question (12s):**
  *Click sample button:* **"नीड-कम-मेरिट वित्तीय सहायता के लिए पारिवारिक आय सीमा और अनुदान राशि क्या है?"**
  > "In Hindi too, it quotes the exact income cap (`Rs. 3,00,000`) and grant (`Rs. 20,000`) directly from the Scholarship Notice."

- **0:48 – 1:00 | Demo 4 — Truthful Refusal & Close (12s):**
  *Click sample button:* **"What is the campus Wi-Fi password for students?"**
  > "Finally, if the fact isn't in any circular, our Truth Gate (`cos >= 0.48`) blocks hallucination and replies: *'I could not find this in the college documents. Please ask the office.'* Everything you saw ran locally on this laptop with zero internet."

---

## 3 Backup Lines If Something Fails Live

1. **If the microphone fails in a noisy hall or without Wi-Fi:**
   > "Browser speech dictation needs internet in Chrome/Edge, so for noisy offline exhibition halls we built one-tap multilingual typing and sample buttons that hit the exact same local AI pipeline."
2. **If `gemma3:4b` pauses ~15 seconds before streaming:**
   > "Notice the **Sources panel** and **Pipeline trace** already verified the exact `[file, page]` excerpts in under half a second while our local 4B model generates the response purely on laptop CPU."
3. **If Ollama or the laptop freezes:**
   > "Let me switch to our 60-second offline screen recording captured on this exact laptop with Wi-Fi disabled, while the service restarts."

---

## Offline 60-Second Screen-Recording Backup Checklist

Run this **at least 1 day before the exhibition (`[Jan 2027]`)**:

1. **Turn Wi-Fi OFF / enable Airplane Mode** on the demo laptop so the recording proves 100% offline execution.
2. Start the app with `.\run.ps1` and wait until `"Pre-warming bge-m3 and gemma3:4b..."` finishes.
3. Open `http://127.0.0.1:8000` in full-screen browser (`F11`) and clear conversation history.
4. Open **Windows Xbox Game Bar (`Win + G`)** or **OBS Studio**, select the browser window, and verify microphone/system audio if narrating.
5. Record a single clean **60-second run** clicking:
   - Conflict question (`supplementary exam fee`)
   - Telugu question (`Block A`)
   - Hindi question (`scholarship`)
   - Unanswerable refusal (`Wi-Fi password`)
   - Brief 5-second glance at `/admin` showing the 6 indexed circulars.
6. Play back the `.mp4` with sound to verify text/citations are sharp and readable.
7. Save two copies: `Desktop\CampusHelpdesk_Backup.mp4` **and** on a **USB flash drive**.
