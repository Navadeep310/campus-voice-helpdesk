import { AcousticNeuralOrb, HeroWaveBackground, MascotController, PipelineMotionController } from "./motion.js";

const SAMPLE_QUESTIONS = [
  { lang: "en", tag: "EN", kind: "", text: "What are the regular college timings and minimum attendance rule?" },
  { lang: "en", tag: "EN · Conflict", kind: "conflict", text: "What is the supplementary exam fee per subject?" },
  { lang: "en", tag: "EN · Refusal", kind: "refusal", text: "What is the campus Wi-Fi password for students?" },
  { lang: "te", tag: "TE", kind: "", text: "మొదటి సంవత్సరం బి.టెక్ క్లాసులు ఏ బ్లాక్‌లో జరుగుతాయి?" },
  { lang: "te", tag: "TE", kind: "", text: "హాస్టల్ మెస్‌లో లంచ్ సమయం మరియు మెడికల్ ఎమర్జెన్సీ నంబర్ ఏమిటి?" },
  { lang: "te", tag: "TE", kind: "", text: "బి.టెక్ ECE వార్షిక ట్యూషన్ ఫీజు ఎంత?" },
  { lang: "hi", tag: "HI", kind: "", text: "नीड-कम-मेरिट वित्तीय सहायता के लिए पारिवारिक आय सीमा और अनुदान राशि क्या है?" },
  { lang: "hi", tag: "HI · Conflict", kind: "conflict", text: "हॉस्टल का मुख्य गेट रात में किस समय बंद होता है?" },
];

const PLACEHOLDERS = {
  auto: "Ask in English, తెలుగు, or हिन्दी...",
  en: "Ask about timings, exams, fees, holidays, or hostel...",
  te: "టైమింగ్స్, ఫీజులు, పరీక్షలు లేదా హాస్టల్ గురించి అడగండి...",
  hi: "टाइमिंग, फीस, परीक्षा, हॉस्टल या छुट्टियों के बारे में पूछें...",
};

const state = {
  lang: "auto",
  history: [],
  isAsking: false,
  isListening: false,
  recognition: null,
  lastAnswer: "",
  lastLang: "en",
  voices: [],
};

const el = {
  statusDot: document.getElementById("statusDot"),
  statusText: document.getElementById("statusText"),
  modelSelect: document.getElementById("modelSelect"),
  voiceCapPill: document.getElementById("voiceCapPill"),
  orbCanvas: document.getElementById("voiceOrb"),
  heroWaveCanvas: document.getElementById("heroWaveBg"),
  orbBadge: document.getElementById("orbStateBadge"),
  pipeSvg: document.getElementById("pipelineSvg"),
  pipeStatus: document.getElementById("pipelineStatus"),
  langButtons: Array.from(document.querySelectorAll(".lang-btn")),
  questionInput: document.getElementById("questionInput"),
  micBtn: document.getElementById("micBtn"),
  askBtn: document.getElementById("askBtn"),
  autoSpeakToggle: document.getElementById("autoSpeakToggle"),
  speakBtn: document.getElementById("speakBtn"),
  stopSpeakBtn: document.getElementById("stopSpeakBtn"),
  voiceTranscriptNote: document.getElementById("voiceTranscriptNote"),
  answerCard: document.getElementById("answerCard"),
  answerBadges: document.getElementById("answerBadges"),
  answerLatency: document.getElementById("answerLatency"),
  answerText: document.getElementById("answerText"),
  conflictBanner: document.getElementById("conflictBanner"),
  sampleGrid: document.getElementById("sampleGrid"),
  sourcesList: document.getElementById("sourcesList"),
  sourcesCount: document.getElementById("sourcesCount"),
  historyList: document.getElementById("historyList"),
  clearHistoryBtn: document.getElementById("clearHistoryBtn"),
};

const orb = new AcousticNeuralOrb(el.orbCanvas, el.orbBadge);
const heroWave = new HeroWaveBackground(el.heroWaveCanvas);
const mascots = new MascotController();
const pipeline = new PipelineMotionController(el.pipeSvg, el.pipeStatus);

function setVisualState(s) {
  orb.setState(s);
  heroWave.setState(s);
  mascots.setState(s);
}

function escapeHtml(str) {
  return String(str)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function formatCitations(raw) {
  const safe = escapeHtml(raw);
  return safe.replace(/\[([^,\[\]]+?\.(?:pdf|docx)[^\]]*)\]/gi, '<span class="cite-chip">[$1]</span>');
}

function highlightKeywords(text, query) {
  let safe = escapeHtml(text);
  const terms = (query || "")
    .toLowerCase()
    .split(/\s+/)
    .map((t) => t.replace(/[^a-z0-9]/g, ""))
    .filter((t) => t.length >= 3)
    .slice(0, 6);
  for (const term of terms) {
    safe = safe.replace(new RegExp(`(${term})`, "gi"), "<mark>$1</mark>");
  }
  return safe;
}

async function loadHealth() {
  try {
    const res = await fetch("/health");
    const data = await res.json();
    if (data.ollama_ok) {
      el.statusDot.className = "status-dot ok";
      el.statusText.textContent = `Ready · ${data.indexed_files} docs (${data.indexed_chunks} chunks)`;
    } else {
      el.statusDot.className = "status-dot err";
      el.statusText.textContent = "Ollama offline";
    }
    const chatModels = (data.models || []).filter((m) => !m.includes("embed") && !m.includes("bge-m3"));
    if (chatModels.length > 0) {
      el.modelSelect.innerHTML = "";
      const ordered = [data.chat_model, ...chatModels.filter((m) => m !== data.chat_model)];
      for (const m of ordered) {
        const opt = document.createElement("option");
        opt.value = m;
        opt.textContent = m === data.chat_model ? `${m} ★` : m;
        el.modelSelect.appendChild(opt);
      }
    }
  } catch {
    el.statusDot.className = "status-dot err";
    el.statusText.textContent = "Offline";
  }
}

function auditVoices() {
  if (!("speechSynthesis" in window)) {
    el.voiceCapPill.textContent = "TTS: N/A";
    return;
  }
  state.voices = window.speechSynthesis.getVoices();
  const hasTe = state.voices.some((v) => v.lang.toLowerCase().startsWith("te"));
  const hasHi = state.voices.some((v) => v.lang.toLowerCase().startsWith("hi"));
  const hasEn = state.voices.some((v) => v.lang.toLowerCase().startsWith("en"));
  el.voiceCapPill.textContent = `Voices: EN ${hasEn ? "✓" : "–"} · TE ${hasTe ? "✓" : "⚠"} · HI ${hasHi ? "✓" : "⚠"}`;
}

function speakText(text, lang) {
  if (!("speechSynthesis" in window) || !text) return;
  window.speechSynthesis.cancel();
  const clean = text.replace(/\[([^,\[\]]+?\.(?:pdf|docx)[^\]]*)\]/gi, "").trim();
  const utter = new SpeechSynthesisUtterance(clean);
  const targetPrefix = lang === "te" ? "te" : lang === "hi" ? "hi" : "en";
  const match =
    state.voices.find((v) => v.lang.toLowerCase() === `${targetPrefix}-in`) ||
    state.voices.find((v) => v.lang.toLowerCase().startsWith(targetPrefix));
  if (match) utter.voice = match;
  utter.lang = lang === "te" ? "te-IN" : lang === "hi" ? "hi-IN" : "en-IN";
  utter.rate = 0.98;
  utter.onstart = () => setVisualState("speaking");
  utter.onend = () => setVisualState("idle");
  utter.onerror = () => setVisualState("idle");
  window.speechSynthesis.speak(utter);
}

function renderSamples() {
  el.sampleGrid.innerHTML = "";
  for (const s of SAMPLE_QUESTIONS) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "sample-chip";
    btn.innerHTML = `<span class="sample-tag ${s.kind}">${escapeHtml(s.tag)}</span>${escapeHtml(s.text)}`;
    btn.addEventListener("click", () => {
      el.questionInput.value = s.text;
      setLanguage(s.lang);
      submitQuestion(s.text);
    });
    el.sampleGrid.appendChild(btn);
  }
}

function setLanguage(lang) {
  state.lang = lang;
  el.langButtons.forEach((b) => b.classList.toggle("active", b.dataset.lang === lang));
  el.questionInput.placeholder = PLACEHOLDERS[lang] || PLACEHOLDERS.auto;
}

function renderSources(sources, query, refused) {
  el.sourcesList.innerHTML = "";
  if (refused || !sources || sources.length === 0) {
    el.sourcesCount.textContent = "0";
    el.sourcesList.innerHTML = `<div class="turn-item" style="color:var(--ink-muted)">No matching excerpts above threshold.</div>`;
    return;
  }
  el.sourcesCount.textContent = `${sources.length}`;
  sources.forEach((src, i) => {
    const card = document.createElement("div");
    card.className = "source-card";
    card.style.setProperty("--i", String(i));
    card.innerHTML = `
      <div class="source-top">
        <span class="source-title">[${escapeHtml(src.file)}, p.${src.page}]</span>
        <div class="source-scores">
          <span>${escapeHtml(src.date || "")}</span>
          <span>cos ${Number(src.cosine || 0).toFixed(2)}</span>
          <span>BM25 ${Number(src.bm25 || 0).toFixed(1)}</span>
        </div>
      </div>
      <div class="source-excerpt">${highlightKeywords(src.text, query)}</div>
    `;
    el.sourcesList.appendChild(card);
  });
}

function renderHistory() {
  if (state.history.length === 0) {
    el.historyList.innerHTML = `<div style="font-size:0.84rem;color:var(--ink-muted)">Empty</div>`;
    return;
  }
  el.historyList.innerHTML = state.history
    .map(
      (t, idx) => `
      <div class="turn-item">
        <div class="turn-q">${idx + 1}. ${escapeHtml(t.question)}</div>
        <div class="turn-a">${escapeHtml(t.answer)}</div>
      </div>
    `
    )
    .join("");
}

function renderConflicts(conflicts) {
  if (!conflicts || conflicts.length === 0) {
    el.conflictBanner.hidden = true;
    el.conflictBanner.innerHTML = "";
    el.answerCard.classList.remove("conflict");
    return;
  }
  const cf = conflicts[0];
  el.answerCard.classList.add("conflict");
  el.conflictBanner.hidden = false;
  el.conflictBanner.innerHTML = `
    <strong>⚠ Conflict Detected:</strong><br/>
    • <code>${escapeHtml(cf.doc1)}, p.${cf.page1}</code> (${escapeHtml(cf.date1)}): "${escapeHtml(cf.quote1)}"<br/>
    • <code>${escapeHtml(cf.doc2)}, p.${cf.page2}</code> (${escapeHtml(cf.date2)}): "${escapeHtml(cf.quote2)}"
  `;
}

async function submitQuestion(rawQuestion) {
  const question = (rawQuestion ?? el.questionInput.value).trim();
  if (!question || state.isAsking) return;

  state.isAsking = true;
  el.askBtn.disabled = true;
  el.answerCard.className = "answer-card streaming";
  el.conflictBanner.hidden = true;
  el.answerBadges.innerHTML = `<span class="badge teal">Searching</span>`;
  el.answerLatency.textContent = "";
  el.answerText.classList.remove("placeholder");
  el.answerText.innerHTML = `<span class="typing-cursor"></span>`;
  el.sourcesList.innerHTML = `<div class="shimmer"></div><div class="shimmer"></div>`;
  el.sourcesCount.textContent = "...";

  setVisualState("retrieving");
  pipeline.setStage("retrieving", "Searching...");

  let streamedRaw = "";
  let currentLang = state.lang === "auto" ? "en" : state.lang;

  try {
    const resp = await fetch("/ask/stream", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        lang: state.lang,
        history: state.history.slice(-3),
        model: el.modelSelect.value || undefined,
      }),
    });
    if (!resp.ok || !resp.body) throw new Error(`HTTP ${resp.status}`);

    const reader = resp.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const events = buffer.split("\n\n");
      buffer = events.pop() || "";

      for (const evt of events) {
        const line = evt.split("\n").find((l) => l.startsWith("data: "));
        if (!line) continue;
        const payload = JSON.parse(line.slice(6));

        if (payload.type === "stage") {
          currentLang = payload.lang || currentLang;
          if (payload.stage === "generating") {
            setVisualState("speaking");
            pipeline.setStage("generating", `Streaming (${currentLang.toUpperCase()})`);
          }
        } else if (payload.type === "sources") {
          renderSources(payload.sources, question, payload.refused);
          renderConflicts(payload.conflicts);
          const cosPill = `<span class="badge">cos ${Number(payload.max_cosine || 0).toFixed(2)}</span>`;
          if (payload.refused) {
            el.answerBadges.innerHTML = `<span class="badge rose">Not In Docs</span>${cosPill}`;
            pipeline.setStage("refused", `cos ${Number(payload.max_cosine || 0).toFixed(2)}`);
            setVisualState("refused");
          } else {
            const confBadge = payload.conflicts?.length
              ? `<span class="badge amber">Conflict</span>`
              : `<span class="badge teal">Cited</span>`;
            el.answerBadges.innerHTML = `${confBadge}<span class="badge">${currentLang.toUpperCase()}</span>${cosPill}`;
          }
        } else if (payload.type === "token") {
          streamedRaw += payload.delta;
          orb.pulseToken();
          el.answerText.innerHTML = `${formatCitations(streamedRaw)}<span class="typing-cursor"></span>`;
        } else if (payload.type === "done") {
          state.lastAnswer = payload.answer;
          state.lastLang = payload.lang || currentLang;
          el.answerCard.classList.remove("streaming");
          if (payload.refused) {
            el.answerCard.classList.add("refused");
            el.answerBadges.innerHTML = `<span class="badge rose">Refused</span><span class="badge">${state.lastLang.toUpperCase()}</span>`;
            pipeline.setStage("refused", "Truth Gate");
            setVisualState("refused");
          } else {
            pipeline.setStage("done", `${payload.first_token_s}s TTFB`);
            mascots.setState("done");
            orb.setState("idle");
            heroWave.setState("idle");
            state.history.push({ question, answer: payload.answer });
            if (state.history.length > 3) state.history = state.history.slice(-3);
            renderHistory();
          }
          el.answerLatency.textContent = `TTFB ${payload.first_token_s}s · ${payload.total_s}s`;
          el.answerText.innerHTML = formatCitations(payload.answer);
          if (el.autoSpeakToggle.checked) {
            speakText(payload.answer, state.lastLang);
          }
        }
      }
    }
  } catch (err) {
    el.answerCard.className = "answer-card refused";
    el.answerText.textContent = `Error: ${err.message}`;
    pipeline.setStage("refused", "Offline / Error");
    setVisualState("refused");
  } finally {
    state.isAsking = false;
    el.askBtn.disabled = false;
  }
}

function toggleMic() {
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SpeechRec) {
    el.voiceTranscriptNote.textContent = "SpeechRecognition unsupported — type below.";
    return;
  }
  if (state.isListening && state.recognition) {
    state.recognition.stop();
    return;
  }
  const rec = new SpeechRec();
  const langMap = { auto: "en-IN", en: "en-IN", te: "te-IN", hi: "hi-IN" };
  rec.lang = langMap[state.lang] || "en-IN";
  rec.interimResults = true;
  rec.maxAlternatives = 1;

  state.recognition = rec;
  state.isListening = true;
  el.micBtn.classList.add("listening");
  el.micBtn.textContent = "⏹ Stop";
  el.voiceTranscriptNote.textContent = `Listening (${rec.lang})...`;
  setVisualState("listening");

  rec.onresult = (event) => {
    const transcript = Array.from(event.results)
      .map((r) => r[0].transcript)
      .join(" ");
    el.questionInput.value = transcript;
    el.voiceTranscriptNote.textContent = `"${transcript}"`;
    if (event.results[event.results.length - 1].isFinal) {
      rec.stop();
      submitQuestion(transcript);
    }
  };

  rec.onerror = (event) => {
    const msgs = {
      "no-speech": "No voice heard — check Windows mic input or type below.",
      "audio-capture": "Microphone unavailable.",
      "not-allowed": "Allow microphone permission in browser.",
      "network": "Browser mic needs internet; typing works offline.",
    };
    el.voiceTranscriptNote.textContent = msgs[event.error] || `Mic: ${event.error}`;
  };

  rec.onend = () => {
    state.isListening = false;
    el.micBtn.classList.remove("listening");
    el.micBtn.textContent = "🎙 Speak";
    if (!state.isAsking) setVisualState("idle");
  };

  rec.start();
}

el.langButtons.forEach((btn) => btn.addEventListener("click", () => setLanguage(btn.dataset.lang)));
el.askBtn.addEventListener("click", () => submitQuestion());
el.micBtn.addEventListener("click", toggleMic);
el.orbCanvas.addEventListener("click", toggleMic);
el.speakBtn.addEventListener("click", () => speakText(state.lastAnswer, state.lastLang));
el.stopSpeakBtn.addEventListener("click", () => {
  if ("speechSynthesis" in window) window.speechSynthesis.cancel();
  setVisualState("idle");
});
el.clearHistoryBtn.addEventListener("click", () => {
  state.history = [];
  renderHistory();
});
el.questionInput.addEventListener("keydown", (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    submitQuestion();
  }
});

renderSamples();
renderHistory();
loadHealth();
auditVoices();
if ("speechSynthesis" in window) {
  window.speechSynthesis.onvoiceschanged = auditVoices;
}
