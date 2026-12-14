/**
 * Kinetic Concentric-Wave Hero Canvas + Electric Lime Acoustic Orb + Mascots
 * Inspired by layered matte-charcoal stepped arcs & electric lime (#D9F53B) highlights.
 */

export class HeroWaveBackground {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.state = "idle";
    this.time = 0;
    this.speedMul = 1;
    this.resize();
    window.addEventListener("resize", () => this.resize());
    this._loop = this._loop.bind(this);
    requestAnimationFrame(this._loop);
  }

  resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = this.canvas.getBoundingClientRect();
    const w = rect.width || 600;
    const h = rect.height || 260;
    this.canvas.width = Math.round(w * dpr);
    this.canvas.height = Math.round(h * dpr);
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.w = w;
    this.h = h;
  }

  setState(newState) {
    this.state = newState;
  }

  _loop(ts) {
    this.time = ts * 0.001;
    const targetSpeed =
      this.state === "retrieving" ? 2.8 : this.state === "listening" ? 2.2 : this.state === "speaking" ? 1.8 : 0.7;
    this.speedMul += (targetSpeed - this.speedMul) * 0.08;

    const ctx = this.ctx;
    const w = this.w;
    const h = this.h;
    ctx.clearRect(0, 0, w, h);

    // Concentric stepped dark arc relief from top-right corner
    const ox = w * 0.92;
    const oy = h * 0.14;
    const rings = 9;
    const maxR = Math.hypot(w, h) * 0.98;

    for (let i = rings; i >= 1; i--) {
      const breath = Math.sin(this.time * 1.4 * this.speedMul - i * 0.45) * 6;
      const r = (i / rings) * maxR + breath;
      ctx.beginPath();
      ctx.arc(ox, oy, Math.max(10, r), 0, Math.PI * 2);
      ctx.fillStyle = i % 2 === 0 ? "#1f232a" : "#181b21";
      ctx.fill();

      // Subtle lime kinetic highlight on active pulse wave
      const wavePhase = ((this.time * 0.55 * this.speedMul) % 1) * rings;
      const dist = Math.abs(i - wavePhase);
      if (dist < 1.2) {
        const alpha = (1 - dist / 1.2) * (this.state === "idle" ? 0.14 : 0.36);
        ctx.strokeStyle =
          this.state === "refused"
            ? `rgba(225, 29, 72, ${alpha})`
            : `rgba(217, 245, 59, ${alpha})`;
        ctx.lineWidth = 1.6;
        ctx.stroke();
      } else {
        ctx.strokeStyle = "rgba(255, 255, 255, 0.035)";
        ctx.lineWidth = 1;
        ctx.stroke();
      }
    }

    requestAnimationFrame(this._loop);
  }
}

export class AcousticNeuralOrb {
  constructor(canvas, badgeEl) {
    this.canvas = canvas;
    this.ctx = canvas.getContext("2d");
    this.badgeEl = badgeEl;
    this.state = "idle";
    this.energy = 0;
    this.targetEnergy = 0;
    this.shockwave = 0;
    this.time = 0;

    this.particles = Array.from({ length: 40 }, (_, i) => ({
      angle: (i / 40) * Math.PI * 2,
      radiusOffset: 0.84 + (i % 5) * 0.08,
      speed: (i % 2 === 0 ? 1 : -1) * (0.28 + (i % 7) * 0.06),
      size: 1.4 + (i % 3) * 0.7,
      phase: i * 0.75,
    }));

    this.resize();
    window.addEventListener("resize", () => this.resize());
    this._loop = this._loop.bind(this);
    requestAnimationFrame(this._loop);
  }

  resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const rect = this.canvas.getBoundingClientRect();
    const w = rect.width || 152;
    const h = rect.height || 152;
    this.canvas.width = Math.round(w * dpr);
    this.canvas.height = Math.round(h * dpr);
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    this.size = Math.min(w, h);
  }

  setState(newState) {
    this.state = newState;
    if (this.badgeEl) {
      const labels = {
        idle: "Ready",
        listening: "Listening",
        retrieving: "Searching",
        speaking: "Streaming",
        refused: "Refused",
      };
      this.badgeEl.textContent = labels[newState] || "Ready";
    }
  }

  pulseToken() {
    this.targetEnergy = Math.min(1.0, this.targetEnergy + 0.45);
    this.shockwave = 1.0;
  }

  _palette() {
    switch (this.state) {
      case "listening":
        return { c1: "#d9f53b", c2: "#fb7185", core: "rgba(225, 29, 72, 0.32)" };
      case "retrieving":
        return { c1: "#d9f53b", c2: "#ffffff", core: "rgba(217, 245, 59, 0.36)" };
      case "speaking":
        return { c1: "#e4ff47", c2: "#ffffff", core: "rgba(217, 245, 59, 0.38)" };
      case "refused":
        return { c1: "#fb7185", c2: "#e11d48", core: "rgba(225, 29, 72, 0.3)" };
      default:
        return { c1: "#d9f53b", c2: "#e2e8f0", core: "rgba(217, 245, 59, 0.24)" };
    }
  }

  _loop(ts) {
    this.time = ts * 0.001;
    const ctx = this.ctx;
    const s = this.size || 152;
    const cx = s / 2;
    const cy = s / 2;
    const baseR = s * 0.29;
    const pal = this._palette();

    if (this.state === "listening") {
      this.targetEnergy = 0.55 + 0.32 * Math.sin(this.time * 7.5) + 0.14 * Math.cos(this.time * 13);
    } else if (this.state === "retrieving") {
      this.targetEnergy = 0.6;
    } else if (this.state === "speaking") {
      this.targetEnergy = Math.max(0.32, this.targetEnergy * 0.9 + 0.1 * Math.abs(Math.sin(this.time * 8.2)));
    } else {
      this.targetEnergy *= 0.9;
    }
    this.energy += (this.targetEnergy - this.energy) * 0.14;
    this.shockwave *= 0.88;

    ctx.clearRect(0, 0, s, s);

    // Core glow
    const glow = ctx.createRadialGradient(cx, cy, baseR * 0.1, cx, cy, baseR * 1.9);
    glow.addColorStop(0, pal.core);
    glow.addColorStop(0.55, "rgba(217, 245, 59, 0.08)");
    glow.addColorStop(1, "rgba(27, 30, 36, 0)");
    ctx.fillStyle = glow;
    ctx.beginPath();
    ctx.arc(cx, cy, baseR * 1.9, 0, Math.PI * 2);
    ctx.fill();

    // Expanding shockwave ring on streamed tokens
    if (this.shockwave > 0.06) {
      ctx.strokeStyle = `rgba(217, 245, 59, ${this.shockwave * 0.55})`;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(cx, cy, baseR * (1.05 + (1 - this.shockwave) * 0.65), 0, Math.PI * 2);
      ctx.stroke();
    }

    // Dual counter-rotating radar arcs while retrieving
    if (this.state === "retrieving") {
      ctx.save();
      ctx.translate(cx, cy);
      ctx.rotate(this.time * 3.8);
      ctx.strokeStyle = "#d9f53b";
      ctx.lineWidth = 2.4;
      ctx.beginPath();
      ctx.arc(0, 0, baseR * 1.48, 0, Math.PI * 0.68);
      ctx.stroke();
      ctx.rotate(Math.PI);
      ctx.strokeStyle = "#ffffff";
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(0, 0, baseR * 1.32, 0, Math.PI * 0.52);
      ctx.stroke();
      ctx.restore();
    }

    // 3 Harmonic wave rings
    for (let rIdx = 0; rIdx < 3; rIdx++) {
      const pts = 64;
      const freq = 3 + rIdx * 2;
      const amp = (2.4 + this.energy * 11.5) * (1 - rIdx * 0.18);
      const speed = this.state === "retrieving" ? 4.0 : 1.85 + rIdx * 0.45;
      const ringR = baseR * (0.88 + rIdx * 0.14);

      ctx.beginPath();
      for (let i = 0; i <= pts; i++) {
        const theta = (i / pts) * Math.PI * 2;
        const wave =
          Math.sin(theta * freq + this.time * speed + rIdx * 1.4) * amp +
          Math.cos(theta * (freq - 1) - this.time * (speed * 0.7)) * (amp * 0.45);
        const rad = ringR + wave;
        const x = cx + Math.cos(theta) * rad;
        const y = cy + Math.sin(theta) * rad;
        if (i === 0) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
      }
      ctx.closePath();

      const grad = ctx.createLinearGradient(cx - ringR, cy - ringR, cx + ringR, cy + ringR);
      grad.addColorStop(0, pal.c1);
      grad.addColorStop(1, pal.c2);
      ctx.strokeStyle = grad;
      ctx.globalAlpha = 0.92 - rIdx * 0.22;
      ctx.lineWidth = rIdx === 0 ? 2.4 : 1.35;
      ctx.stroke();
    }
    ctx.globalAlpha = 1;

    // Orbiting lime & white particles
    for (const p of this.particles) {
      const rate = this.state === "retrieving" ? 2.6 : this.state === "idle" ? 0.55 : 1.35;
      const a = p.angle + this.time * p.speed * rate;
      const wobble = Math.sin(this.time * 2.4 + p.phase) * (2 + this.energy * 5.5);
      const pr = baseR * 1.24 * p.radiusOffset + wobble;
      const px = cx + Math.cos(a) * pr;
      const py = cy + Math.sin(a) * pr;
      ctx.fillStyle = p.speed > 0 ? pal.c1 : pal.c2;
      ctx.globalAlpha = 0.38 + 0.5 * (0.5 + 0.5 * Math.sin(this.time * 3 + p.phase));
      ctx.beginPath();
      ctx.arc(px, py, p.size, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;

    requestAnimationFrame(this._loop);
  }
}

export class MascotController {
  constructor() {
    this.elephant = document.getElementById("mascotElephant");
    this.panda = document.getElementById("mascotPanda");
    this.bear = document.getElementById("mascotBear");
  }

  setState(state) {
    [this.elephant, this.panda, this.bear].forEach((m) => m && m.classList.remove("active"));
    if (state === "listening" || state === "speaking") {
      if (this.panda) this.panda.classList.add("active");
    } else if (state === "retrieving") {
      if (this.elephant) this.elephant.classList.add("active");
    } else if (state === "done" || state === "refused") {
      if (this.bear) this.bear.classList.add("active");
    }
  }
}

export class PipelineMotionController {
  constructor(svgEl, statusTextEl) {
    this.svg = svgEl;
    this.statusEl = statusTextEl;
    this.nodes = [1, 2, 3, 4].map((n) => svgEl.querySelector(`#pipeNode${n}`));
    this.tracks = [1, 2, 3].map((n) => svgEl.querySelector(`#pipeTrack${n}`));
  }

  reset() {
    this.nodes.forEach((n) => n && n.classList.remove("active", "done", "refused"));
    this.tracks.forEach((t) => t && t.classList.remove("active"));
    if (this.statusEl) this.statusEl.textContent = "Standby";
  }

  setStage(stage, detail = "") {
    this.reset();
    if (stage === "retrieving") {
      this._mark(0, "done");
      this._mark(1, "active");
      if (this.tracks[0]) this.tracks[0].classList.add("active");
      if (this.statusEl) this.statusEl.textContent = detail || "Searching...";
    } else if (stage === "generating") {
      this._mark(0, "done");
      this._mark(1, "done");
      this._mark(2, "done");
      this._mark(3, "active");
      this.tracks.forEach((t) => t && t.classList.add("active"));
      if (this.statusEl) this.statusEl.textContent = detail || "Streaming...";
    } else if (stage === "done") {
      this.nodes.forEach((_, i) => this._mark(i, "done"));
      if (this.statusEl) this.statusEl.textContent = detail || "Cited";
    } else if (stage === "refused") {
      this._mark(0, "done");
      this._mark(1, "done");
      this._mark(2, "refused");
      this._mark(3, "refused");
      if (this.statusEl) this.statusEl.textContent = detail || "Refused";
    }
  }

  _mark(idx, cls) {
    if (this.nodes[idx]) this.nodes[idx].classList.add(cls);
  }
}
