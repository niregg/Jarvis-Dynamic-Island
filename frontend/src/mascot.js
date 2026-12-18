/**
 * Smooth HiDPI Vector Astro-Bot / Cyber-Cat Pet living INSIDE the Dynamic Notch.
 * Features cursor-tracking LED eyes, blinks, squish-happy reaction, headphones + rhythm,
 * cooling breeze on high temp, holographic thinking scanner, and TTS voice waveform.
 */

class VectorCyberPet {
  constructor(canvas) {
    this.canvas = canvas;
    this.ctx = canvas.getContext('2d');
    this.cssW = 152;
    this.cssH = 128;

    this.state = 'idle'; // idle | music | singing | thinking | speaking | hot | sleep | happy
    this.skin = 'cyber'; // cyber | sakura | emerald | solar
    this.accessory = 'none'; // none | visor_glasses | beanie | crown | halo
    this.albumAccent = null; // { hex, rgb, lightHex } | null
    this.fftBands = new Array(16).fill(0);
    this.headphoneAnim = 0;
    this.micAnim = 0;
    this.lowBattery = false;
    this.typingActive = false;
    this.audioLevel = 0;
    this.singingText = '';
    this.singingProgress = 0;
    this.lineDurationSec = 3.0;
    this.syncedAt = performance.now();
    this.isSingingLine = false;
    this.audioPeak = 0;
    this.smoothPeak = 0;
    this.mouthOpen = 0;
    this.mouthWidth = 0.5;
    this.mouthRound = 0.3;
    this.mouthShape = 'closed';
    this.singExpr = 'groove'; // groove | soulful | wink
    this.exprHoldUntil = 0;
    this.targetLookX = 0;
    this.targetLookY = 0;
    this.lookX = 0;
    this.lookY = 0;
    this.happyUntil = 0;
    this.pettedUntil = 0;
    this.excitedUntil = 0;
    this.blinkUntil = 0;
    this.nextBlinkAt = performance.now() + 2600;
    this.particles = [];
    this.lastTs = performance.now();
    this.paused = true;
    this._rafId = null;

    this._resize();
    this._loop = this._loop.bind(this);
  }

  setPaused(paused) {
    const next = Boolean(paused);
    if (next === this.paused) return;
    this.paused = next;
    if (this.paused) {
      if (this._rafId !== null) {
        cancelAnimationFrame(this._rafId);
        this._rafId = null;
      }
    } else {
      this.lastTs = performance.now();
      if (this._rafId === null) {
        this._rafId = requestAnimationFrame(this._loop);
      }
    }
  }

  _resize() {
    const dpr = window.devicePixelRatio || 1;
    this.cssW = this.canvas.clientWidth || 152;
    this.cssH = this.canvas.clientHeight || 128;
    const w = Math.round(this.cssW * dpr);
    const h = Math.round(this.cssH * dpr);
    if (this.canvas.width !== w || this.canvas.height !== h) {
      this.canvas.width = w;
      this.canvas.height = h;
    }
    this.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }

  setState(nextState) {
    this.state = nextState || 'idle';
  }

  setAudioLevel(level) {
    this.audioLevel = Math.max(0, Math.min(1, Number(level) || 0));
  }

  setSkin(skin) {
    if (skin && ['cyber', 'sakura', 'emerald', 'solar'].includes(skin)) {
      this.skin = skin;
    }
  }

  setAccessory(accessory) {
    if (accessory && ['none', 'visor_glasses', 'beanie', 'crown', 'halo'].includes(accessory)) {
      this.accessory = accessory;
    }
  }

  setAccentColor(accent) {
    if (accent && accent.hex && accent.rgb) {
      this.albumAccent = {
        hex: String(accent.hex),
        rgb: String(accent.rgb),
        lightHex: String(accent.lightHex || accent.hex),
      };
    } else {
      this.albumAccent = null;
    }
  }

  setSpectrum(bands) {
    if (Array.isArray(bands) && bands.length >= 16) {
      for (let i = 0; i < 16; i++) {
        this.fftBands[i] = Math.max(0, Math.min(1, Number(bands[i]) || 0));
      }
    }
  }

  setPetFlags({ lowBattery = false, typingActive = false } = {}) {
    this.lowBattery = Boolean(lowBattery);
    this.typingActive = Boolean(typingActive);
  }

  setSingingData({ text = '', progress = 0, durationSec = 3.0, isSingingLine = false, audioPeak = 0 } = {}) {
    this.singingText = String(text || '');
    this.singingProgress = Math.max(0, Math.min(1, Number(progress) || 0));
    this.lineDurationSec = Math.max(1.2, Number(durationSec) || 3.0);
    this.syncedAt = performance.now();
    this.isSingingLine = Boolean(isSingingLine);
    this.audioPeak = Math.max(0, Math.min(1, Number(audioPeak) || 0));
  }

  onNewLyricLine(now = performance.now()) {
    this.syncedAt = now;
    if (now >= this.exprHoldUntil) {
      this._pickNextSingExpr(now);
    }
  }

  _pickNextSingExpr(now) {
    const r = Math.random();
    const candidates = r < 0.55 ? 'groove' : r < 0.85 ? 'soulful' : 'wink';
    this.singExpr = candidates === this.singExpr && candidates === 'wink' ? 'groove' : candidates;
    this.exprHoldUntil = now + 1800 + Math.random() * 1200;
  }

  getLiveLyricProgress(now = performance.now()) {
    if (!this.isSingingLine) return this.singingProgress;
    const elapsedSec = Math.max(0, (now - this.syncedAt) / 1000);
    return Math.max(0, Math.min(1, this.singingProgress + elapsedSec / this.lineDurationSec));
  }

  _sampleViseme(now) {
    const peak = this.smoothPeak;
    if (!this.isSingingLine && peak < 0.02) {
      return { openY: 0.04, openX: 0.42, round: 0.15 };
    }

    // Smooth 60fps progress interpolation shared with karaoke highlight
    const liveProgress = this.getLiveLyricProgress(now);

    // Maintain a steady vocal energy floor during active lyric lines so low-volume phrases never freeze shut
    const energy = this.isSingingLine
      ? Math.max(0.48, Math.min(1, 0.42 + peak * 0.95))
      : Math.min(1, peak * 1.25);

    const chars = Array.from(this.singingText.trim());
    let base = { openY: 0.72, openX: 0.65, round: 0.35 };

    if (this.isSingingLine && chars.length > 0) {
      const idx = Math.min(chars.length - 1, Math.floor(liveProgress * chars.length));
      const ch = chars[idx];
      const phraseWave = 0.72 + 0.28 * Math.sin(now / 125 + idx * 0.85);
      if (/[.,!?…♪♫\-~()「」『』]/.test(ch)) {
        base = { openY: 0.34, openX: 0.48, round: 0.2 };
      } else if (/\s/.test(ch) || /[mbpんン]/i.test(ch)) {
        base = { openY: 0.36 * phraseWave, openX: 0.5, round: 0.22 };
      } else if (/[ouおこそとのほもよろをうくすつぬふむゆるオコソトノホモヨロヲウクスツヌフムユル]/i.test(ch)) {
        base = { openY: 0.78 * phraseWave, openX: 0.46, round: 0.9 };
      } else if (/[ieいキシチニヒミリえけせてねへめれイキシチニヒミリエケセテネヘメレ]/i.test(ch)) {
        base = { openY: 0.64 * phraseWave, openX: 0.92, round: 0.22 };
      } else {
        base = { openY: 0.92 * phraseWave, openX: 0.74, round: 0.38 };
      }
    } else {
      const wave = 0.5 + 0.5 * Math.sin(now / 120);
      base = {
        openY: 0.36 + 0.56 * wave,
        openX: 0.52 + 0.3 * Math.cos(now / 170),
        round: 0.35 + 0.45 * Math.sin(now / 210),
      };
    }

    const minOpen = this.isSingingLine ? 0.16 : 0.06;
    return {
      openY: Math.max(minOpen, Math.min(1, base.openY * energy)),
      openX: Math.max(0.38, Math.min(1, base.openX)),
      round: base.round,
    };
  }

  setLookTarget(nx, ny) {
    this.targetLookX = Math.max(-1, Math.min(1, Number(nx) || 0));
    this.targetLookY = Math.max(-1, Math.min(1, Number(ny) || 0));
  }

  triggerHappy() {
    this.happyUntil = performance.now() + 1400;
    for (let i = 0; i < 6; i++) {
      const angle = (Math.PI * 2 * i) / 6 + Math.random() * 0.4;
      this.particles.push({
        x: this.cssW / 2 + Math.cos(angle) * 26,
        y: this.cssH / 2 - 12 + Math.sin(angle) * 14,
        vx: Math.cos(angle) * 16,
        vy: -18 - Math.random() * 14,
        alpha: 1,
        kind: i % 2 === 0 ? 'spark' : 'heart',
        color: i % 2 === 0 ? '#38bdf8' : '#f472b6',
      });
    }
  }

  triggerPetted(now = performance.now()) {
    this.pettedUntil = now + 2200;
    for (let i = 0; i < 5; i++) {
      this.particles.push({
        x: this.cssW / 2 + (i - 2) * 10 + (Math.random() - 0.5) * 4,
        y: this.cssH / 2 - 22 - Math.random() * 6,
        vx: (i - 2) * 4,
        vy: -20 - Math.random() * 10,
        alpha: 1,
        kind: 'heart',
        color: i % 2 === 0 ? '#f472b6' : '#fb7185',
      });
    }
  }

  triggerExcited(now = performance.now()) {
    this.excitedUntil = now + 1800;
    for (let i = 0; i < 10; i++) {
      const angle = (Math.PI * 2 * i) / 10 + Math.random() * 0.25;
      this.particles.push({
        x: this.cssW / 2 + Math.cos(angle) * 24,
        y: this.cssH / 2 - 8 + Math.sin(angle) * 16,
        vx: Math.cos(angle) * 24,
        vy: -16 - Math.random() * 18,
        alpha: 1,
        kind: i % 2 === 0 ? 'spark' : 'heart',
        color: i % 2 === 0 ? '#67e8f9' : '#f472b6',
      });
    }
  }

  triggerTrackSparkle() {
    for (let i = 0; i < 4; i++) {
      const side = i % 2 === 0 ? -1 : 1;
      this.particles.push({
        x: this.cssW / 2 + side * (22 + i * 4),
        y: this.cssH / 2 - 12 - i * 3,
        vx: side * (10 + i * 2),
        vy: -22 - Math.random() * 8,
        alpha: 1,
        kind: i % 2 === 0 ? 'double_note' : 'note',
        color: '#67e8f9',
      });
    }
  }

  _spawnAmbient(type, now) {
    if (this.particles.length > 14) return;
    if (type === 'sleep' && Math.random() < 0.035) {
      this.particles.push({
        x: this.cssW / 2 + 22,
        y: this.cssH / 2 - 22,
        vx: 7,
        vy: -16,
        alpha: 0.95,
        kind: 'z',
        color: '#a5b4fc',
      });
    } else if (type === 'music' && Math.random() < 0.05) {
      const side = Math.random() > 0.5 ? 1 : -1;
      this.particles.push({
        x: this.cssW / 2 + side * 34,
        y: this.cssH / 2 - 16,
        vx: side * 8,
        vy: -22,
        alpha: 1,
        kind: 'note',
        color: '#22d3ee',
      });
    } else if (type === 'singing' && Math.random() < (0.04 + this.smoothPeak * 0.09)) {
      const side = Math.random() > 0.35 ? -1 : 1;
      this.particles.push({
        x: this.cssW / 2 + side * 30,
        y: this.cssH / 2 - 14,
        vx: side * (9 + Math.random() * 8),
        vy: -24 - Math.random() * 10,
        alpha: 1,
        kind: Math.random() > 0.45 ? 'double_note' : 'note',
        color: this.smoothPeak > 0.45 ? '#67e8f9' : '#22d3ee',
      });
    } else if (type === 'thinking' && Math.random() < 0.06) {
      const a = (now / 450) % (Math.PI * 2);
      this.particles.push({
        x: this.cssW / 2 + Math.cos(a) * 38,
        y: this.cssH / 2 - 6 + Math.sin(a) * 18,
        vx: 0,
        vy: -8,
        alpha: 0.9,
        kind: 'spark',
        color: '#818cf8',
      });
    }
  }

  _roundRect(ctx, x, y, w, h, r) {
    ctx.beginPath();
    ctx.roundRect(x, y, w, h, r);
  }

  _loop(now) {
    this._rafId = null;
    if (this.paused) return;
    const dt = Math.min((now - this.lastTs) / 1000, 0.05);
    this.lastTs = now;
    this._resize();

    // Smooth cursor-tracking & singing viseme interpolation
    this.lookX += (this.targetLookX - this.lookX) * Math.min(1, dt * 10);
    this.lookY += (this.targetLookY - this.lookY) * Math.min(1, dt * 10);
    const peakRate = this.audioPeak > this.smoothPeak ? dt * 7 : dt * 4;
    this.smoothPeak += (this.audioPeak - this.smoothPeak) * Math.min(1, peakRate);

    if (now >= this.nextBlinkAt) {
      this.blinkUntil = now + 135;
      this.nextBlinkAt = now + 2600 + Math.random() * 2600;
    }

    const eff =
      now < this.excitedUntil
        ? 'excited'
        : now < this.pettedUntil
          ? 'petted'
          : now < this.happyUntil
            ? 'happy'
            : this.state;
    if (eff === 'singing') {
      if (now >= this.exprHoldUntil) {
        this._pickNextSingExpr(now);
      }
      const v = this._sampleViseme(now);
      const rate = Math.min(1, dt * 14);
      this.mouthOpen += (v.openY - this.mouthOpen) * rate;
      this.mouthWidth += (v.openX - this.mouthWidth) * rate;
      this.mouthRound += (v.round - this.mouthRound) * rate;
      this.mouthShape =
        this.mouthOpen < 0.22 ? 'closed' : this.mouthRound > 0.65 ? 'round_o' : 'open_d';
    } else {
      this.mouthOpen += (0 - this.mouthOpen) * Math.min(1, dt * 12);
      this.mouthShape = 'closed';
    }

    const wantHeadphone = eff === 'music' || eff === 'singing' ? 1 : 0;
    const wantMic = eff === 'singing' ? 1 : 0;
    this.headphoneAnim += (wantHeadphone - this.headphoneAnim) * Math.min(1, dt * 10);
    this.micAnim += (wantMic - this.micAnim) * Math.min(1, dt * 11);

    this._spawnAmbient(eff, now);

    for (let i = this.particles.length - 1; i >= 0; i -= 1) {
      const p = this.particles[i];
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.alpha -= dt * 0.78;
      if (p.alpha <= 0) {
        this.particles.splice(i, 1);
      }
    }

    this._draw(now, eff);
    this._rafId = requestAnimationFrame(this._loop);
  }

  _draw(now, eff) {
    const ctx = this.ctx;
    const w = this.cssW;
    const h = this.cssH;
    ctx.clearRect(0, 0, w, h);

    const cx = w / 2;
    let hoverOffset = Math.sin(now / 520) * 3.5;
    let tilt = Math.sin(now / 950) * 0.03;
    let scaleX = 1;
    let scaleY = 1;

    if (eff === 'music') {
      hoverOffset = Math.sin(now / 150) * 4.5 - 1;
      tilt = Math.sin(now / 300) * 0.09;
    } else if (eff === 'singing') {
      // Relaxed, musical head sway without high-frequency peak jitter
      hoverOffset = Math.sin(now / 420) * 2.6;
      tilt = Math.sin(now / 680) * 0.055;
    } else if (eff === 'petted') {
      hoverOffset = 1 + Math.sin(now / 260) * 1.4;
      tilt = Math.sin(now / 260) * 0.08;
      scaleX = 1.04;
      scaleY = 0.96;
    } else if (eff === 'excited') {
      const jump = Math.abs(Math.sin(now / 100));
      hoverOffset = -jump * 11;
      tilt = Math.sin(now / 140) * 0.12;
      scaleX = 1 + (1 - jump) * 0.09;
      scaleY = 1 - (1 - jump) * 0.09;
    } else if (eff === 'happy') {
      const jump = Math.abs(Math.sin(now / 120));
      hoverOffset = -jump * 10;
      scaleX = 1 + (1 - jump) * 0.08;
      scaleY = 1 - (1 - jump) * 0.08;
    } else if (eff === 'sleep') {
      hoverOffset = 4 + Math.sin(now / 1100) * 1.5;
      tilt = -0.05;
    } else if (eff === 'watching') {
      hoverOffset = Math.sin(now / 720) * 2.0;
      tilt = Math.sin(now / 1200) * 0.025;
    } else if (eff === 'speaking') {
      hoverOffset = -this.audioLevel * 5 + Math.sin(now / 260) * 2;
    }

    const skinPalettes = {
      cyber: { eye: '#38bdf8', singEye: '#22d3ee', ear: '#38bdf8', glowRgb: '56, 189, 248' },
      sakura: { eye: '#f472b6', singEye: '#fb7185', ear: '#f472b6', glowRgb: '244, 114, 182' },
      emerald: { eye: '#34d399', singEye: '#10b981', ear: '#34d399', glowRgb: '52, 211, 153' },
      solar: { eye: '#fbbf24', singEye: '#f59e0b', ear: '#fbbf24', glowRgb: '251, 191, 36' },
    };
    const sk = skinPalettes[this.skin] || skinPalettes.cyber;
    const useAlbum = Boolean((eff === 'singing' || eff === 'music') && this.albumAccent);
    const activeHex = useAlbum ? this.albumAccent.hex : sk.singEye;
    const activeRgb = useAlbum ? this.albumAccent.rgb : sk.glowRgb;
    const activeLight = useAlbum ? this.albumAccent.lightHex : sk.eye;

    const themeMap = {
      idle: { glow: `rgba(${sk.glowRgb}, 0.24)`, eye: sk.eye, ear: sk.ear },
      music: { glow: `rgba(${activeRgb}, 0.34)`, eye: activeHex, ear: activeHex },
      singing: { glow: `rgba(${activeRgb}, 0.42)`, eye: activeHex, ear: activeLight },
      watching: { glow: 'rgba(129, 140, 248, 0.28)', eye: '#a5b4fc', ear: '#818cf8' },
      thinking: { glow: 'rgba(129, 140, 248, 0.34)', eye: '#a5b4fc', ear: '#818cf8' },
      speaking: { glow: 'rgba(45, 212, 191, 0.36)', eye: '#5eead4', ear: '#2dd4bf' },
      hot: { glow: 'rgba(251, 113, 133, 0.32)', eye: '#fb7185', ear: '#f97316' },
      sleep: { glow: 'rgba(148, 163, 184, 0.14)', eye: '#94a3b8', ear: '#64748b' },
      happy: { glow: 'rgba(244, 114, 182, 0.36)', eye: sk.eye, ear: '#f472b6' },
      petted: { glow: 'rgba(244, 114, 182, 0.34)', eye: '#f9a8d4', ear: '#f472b6' },
      excited: { glow: 'rgba(103, 232, 249, 0.44)', eye: activeLight, ear: '#f472b6' },
    };
    const theme = themeMap[eff] || themeMap.idle;

    // 1. Ambient aura backdrop
    const aura = ctx.createRadialGradient(cx, h * 0.52, 6, cx, h * 0.52, 62);
    aura.addColorStop(0, theme.glow);
    aura.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = aura;
    ctx.fillRect(0, 0, w, h);

    // 1b. 16-bar circular stage equalizer halo behind pet while singing (real FFT + smooth fallback)
    if (eff === 'singing') {
      const bars = 16;
      const baseR = 36;
      ctx.save();
      ctx.lineCap = 'round';
      ctx.lineWidth = 2.2;
      for (let i = 0; i < bars; i++) {
        const angle = (Math.PI * 2 * i) / bars - Math.PI / 2;
        const fftVal = this.fftBands[i] || 0;
        const energy = Math.max(fftVal, Math.max(0.24, this.smoothPeak) * (0.5 + 0.5 * Math.sin(now / 240 + i * 0.65)));
        const len = 3 + energy * 12;
        ctx.strokeStyle =
          i % 2 === 0 ? `rgba(${activeRgb}, 0.48)` : 'rgba(129, 140, 248, 0.34)';
        ctx.beginPath();
        ctx.moveTo(cx + Math.cos(angle) * baseR, h * 0.50 + Math.sin(angle) * baseR);
        ctx.lineTo(cx + Math.cos(angle) * (baseR + len), h * 0.50 + Math.sin(angle) * (baseR + len));
        ctx.stroke();
      }
      ctx.restore();
    }

    // 2. Ground hover shadow
    const shadowScale = Math.max(0.6, 1 - (10 - hoverOffset) * 0.02);
    ctx.fillStyle = 'rgba(0, 0, 0, 0.48)';
    ctx.beginPath();
    ctx.ellipse(cx, h - 13, 24 * shadowScale, 4.5 * shadowScale, 0, 0, Math.PI * 2);
    ctx.fill();

    // 3. Pet Body Transform
    const bodyCy = h * 0.54 + hoverOffset;
    ctx.save();
    ctx.translate(cx, bodyCy);
    ctx.rotate(tilt);
    ctx.scale(scaleX, scaleY);

    // Subtle floating mini torso
    const torsoGrad = ctx.createLinearGradient(0, 14, 0, 34);
    torsoGrad.addColorStop(0, '#e2e8f0');
    torsoGrad.addColorStop(1, '#94a3b8');
    ctx.fillStyle = torsoGrad;
    this._roundRect(ctx, -17, 15, 34, 17, 10);
    ctx.fill();

    // Chest core LED dot
    ctx.fillStyle = theme.eye;
    ctx.shadowColor = theme.eye;
    ctx.shadowBlur = 8;
    ctx.beginPath();
    ctx.arc(0, 24, 2.7, 0, Math.PI * 2);
    ctx.fill();
    ctx.shadowBlur = 0;

    // Floating side hands (right hand holds mic when singing; playful tap when typing)
    const handBob = Math.sin(now / 360) * 2;
    ctx.fillStyle = '#cbd5e1';
    if (eff === 'singing') {
      ctx.save();
      ctx.translate(-22, 19 + Math.sin(now / 340) * 3.2);
      ctx.rotate(Math.sin(now / 340) * 0.16);
      this._roundRect(ctx, -3, -3, 6, 11, 3);
      ctx.fill();
      ctx.restore();
    } else if (this.typingActive && eff === 'idle') {
      const tapL = Math.sin(now / 70) * 3.5;
      const tapR = Math.cos(now / 70) * 3.5;
      this._roundRect(ctx, -23, 17 + tapL, 6, 10, 3);
      ctx.fill();
      this._roundRect(ctx, 17, 17 + tapR, 6, 10, 3);
      ctx.fill();
    } else {
      this._roundRect(ctx, -24, 17 + handBob, 6, 11, 3);
      ctx.fill();
      this._roundRect(ctx, 18, 17 - handBob, 6, 11, 3);
      ctx.fill();
    }

    // Cyber-Cat Ears
    const drawEar = (sign) => {
      ctx.save();
      ctx.translate(sign * 18, -22);
      ctx.rotate(sign * 0.18);
      ctx.fillStyle = '#e2e8f0';
      ctx.beginPath();
      ctx.moveTo(-7, 6);
      ctx.quadraticCurveTo(0, -11, 7, 6);
      ctx.closePath();
      ctx.fill();
      ctx.fillStyle = theme.ear;
      ctx.beginPath();
      ctx.moveTo(-3.5, 4);
      ctx.quadraticCurveTo(0, -5, 3.5, 4);
      ctx.closePath();
      ctx.fill();
      ctx.restore();
    };
    drawEar(-1);
    drawEar(1);

    // Sleek Pearl-White Rounded Head Shell
    const headGrad = ctx.createLinearGradient(0, -26, 0, 18);
    headGrad.addColorStop(0, '#ffffff');
    headGrad.addColorStop(0.65, '#e2e8f0');
    headGrad.addColorStop(1, '#cbd5e1');
    ctx.fillStyle = headGrad;
    this._roundRect(ctx, -28, -24, 56, 42, 19);
    ctx.fill();

    // Specular top-edge highlight
    ctx.strokeStyle = 'rgba(255, 255, 255, 0.85)';
    ctx.lineWidth = 1.2;
    this._roundRect(ctx, -27.2, -23.2, 54.4, 40.4, 18.2);
    ctx.stroke();

    // Curved Deep-Obsidian Visor
    const visorGrad = ctx.createLinearGradient(0, -17, 0, 12);
    visorGrad.addColorStop(0, '#090d16');
    visorGrad.addColorStop(1, '#111827');
    ctx.fillStyle = visorGrad;
    this._roundRect(ctx, -22, -16, 44, 28, 12);
    ctx.fill();

    // Subtle glass sheen across visor
    ctx.fillStyle = 'rgba(255, 255, 255, 0.06)';
    ctx.beginPath();
    ctx.moveTo(-18, -14);
    ctx.lineTo(4, -14);
    ctx.lineTo(-8, 10);
    ctx.lineTo(-19, 10);
    ctx.closePath();
    ctx.fill();

    // Visor Expressions
    const ex = this.lookX * 3.2;
    const ey = this.lookY * 2.2;
    const isBlinking = now < this.blinkUntil;

    ctx.strokeStyle = theme.eye;
    ctx.fillStyle = theme.eye;
    ctx.shadowColor = theme.eye;
    ctx.shadowBlur = eff === 'sleep' ? 2 : 10;
    ctx.lineCap = 'round';

    if (eff === 'petted') {
      // Cozy nuzzle ^ ^ eyes, rosy blush & cat 'w' smile
      ctx.lineWidth = 2.5;
      for (const sx of [-9.5, 9.5]) {
        ctx.beginPath();
        ctx.arc(sx, -2, 4.4, Math.PI * 1.15, Math.PI * 1.85);
        ctx.stroke();
      }
      ctx.lineWidth = 1.8;
      ctx.beginPath();
      ctx.moveTo(-4.8, 5.0);
      ctx.quadraticCurveTo(-2.4, 7.8, 0, 5.0);
      ctx.quadraticCurveTo(2.4, 7.8, 4.8, 5.0);
      ctx.stroke();
      ctx.shadowBlur = 0;
      ctx.fillStyle = 'rgba(244, 114, 182, 0.5)';
      ctx.beginPath();
      ctx.ellipse(-14, 4.5, 3.4, 1.9, 0, 0, Math.PI * 2);
      ctx.ellipse(14, 4.5, 3.4, 1.9, 0, 0, Math.PI * 2);
      ctx.fill();
    } else if (eff === 'excited') {
      // Sparkling bright turbo eyes & joyful open smile
      for (const sx of [-9.5, 9.5]) {
        ctx.beginPath();
        ctx.arc(sx, -4, 3.8, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = '#ffffff';
        ctx.beginPath();
        ctx.arc(sx - 1.2, -5.2, 1.3, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = theme.eye;
      }
      ctx.beginPath();
      ctx.moveTo(-5.5, 3.2);
      ctx.quadraticCurveTo(0, 9.6, 5.5, 3.2);
      ctx.closePath();
      ctx.fill();
    } else if (eff === 'happy') {
      // Joyful ^ ^ curved eyes
      ctx.lineWidth = 2.6;
      for (const sx of [-9.5, 9.5]) {
        ctx.beginPath();
        ctx.arc(sx, 0, 4.5, Math.PI * 1.15, Math.PI * 1.85);
        ctx.stroke();
      }
      // Rosy blush
      ctx.shadowBlur = 0;
      ctx.fillStyle = 'rgba(244, 114, 182, 0.45)';
      ctx.beginPath();
      ctx.ellipse(-14, 6, 3.2, 1.8, 0, 0, Math.PI * 2);
      ctx.ellipse(14, 6, 3.2, 1.8, 0, 0, Math.PI * 2);
      ctx.fill();
    } else if (eff === 'sleep' || isBlinking) {
      ctx.lineWidth = 2.2;
      for (const sx of [-9.5, 9.5]) {
        ctx.beginPath();
        ctx.arc(sx, -2, 4.2, 0.25, Math.PI - 0.25);
        ctx.stroke();
      }
    } else if (eff === 'singing') {
      // Stable expression state machine (groove | soulful | wink) held 1.8-3.0s to prevent flicker
      if (this.singExpr === 'soulful') {
        ctx.lineWidth = 2.4;
        for (const sx of [-9.5, 9.5]) {
          ctx.beginPath();
          ctx.arc(sx, -4, 4.3, Math.PI * 1.15, Math.PI * 1.85);
          ctx.stroke();
        }
        ctx.shadowBlur = 0;
        ctx.fillStyle = 'rgba(244, 114, 182, 0.34)';
        ctx.beginPath();
        ctx.ellipse(-15, 1.5, 3, 1.6, 0, 0, Math.PI * 2);
        ctx.ellipse(15, 1.5, 3, 1.6, 0, 0, Math.PI * 2);
        ctx.fill();
      } else if (this.singExpr === 'wink') {
        this._roundRect(ctx, -12.5 + ex * 0.3, -10.5 + ey * 0.25, 5.5, 6.2, 2.7);
        ctx.fill();
        ctx.lineWidth = 2.4;
        ctx.beginPath();
        ctx.arc(9.8, -5.2, 4.1, Math.PI * 1.15, Math.PI * 1.85);
        ctx.stroke();
        ctx.shadowBlur = 0;
        ctx.fillStyle = 'rgba(244, 114, 182, 0.32)';
        ctx.beginPath();
        ctx.ellipse(-15, 1.5, 2.8, 1.5, 0, 0, Math.PI * 2);
        ctx.ellipse(15, 1.5, 2.8, 1.5, 0, 0, Math.PI * 2);
        ctx.fill();
      } else {
        // Relaxed groove eyes with subtle expressive tilt
        for (const side of [-1, 1]) {
          ctx.save();
          ctx.translate(side * 9.8 + ex * 0.3, -7.2 + ey * 0.25);
          ctx.rotate(side * -0.06);
          this._roundRect(ctx, -2.8, -3.2, 5.6, 6.4, 2.8);
          ctx.fill();
          ctx.restore();
        }
      }

      // Organic Bezier singing mouth shapes (closed | open_d | round_o)
      ctx.fillStyle = theme.eye;
      ctx.strokeStyle = theme.eye;
      ctx.shadowColor = theme.eye;
      ctx.shadowBlur = 8;

      if (this.mouthShape === 'closed') {
        ctx.lineWidth = 2.0;
        ctx.beginPath();
        ctx.moveTo(-4.8, 3.6);
        ctx.quadraticCurveTo(0, 7.0, 4.8, 3.6);
        ctx.stroke();
      } else if (this.mouthShape === 'round_o') {
        const rx = 2.6 + this.mouthWidth * 1.9;
        const ry = 2.8 + this.mouthOpen * 3.4;
        ctx.fillStyle = '#082f49';
        ctx.lineWidth = 1.9;
        ctx.beginPath();
        ctx.ellipse(0, 5.0, rx, ry, 0, 0, Math.PI * 2);
        ctx.fill();
        ctx.stroke();

        ctx.shadowBlur = 0;
        ctx.fillStyle = 'rgba(244, 114, 182, 0.65)';
        ctx.beginPath();
        ctx.ellipse(0, 5.0 + ry * 0.28, rx * 0.55, ry * 0.34, 0, 0, Math.PI * 2);
        ctx.fill();
      } else {
        // Smiling 'D' Bezier jaw + soft pink tongue arc
        const mw = 6.2 + this.mouthWidth * 4.8;
        const mh = 3.6 + this.mouthOpen * 6.0;
        const topY = 2.4;
        ctx.fillStyle = '#082f49';
        ctx.lineWidth = 1.8;
        ctx.beginPath();
        ctx.moveTo(-mw / 2, topY);
        ctx.quadraticCurveTo(0, topY + 1.2, mw / 2, topY);
        ctx.bezierCurveTo(mw / 2, topY + mh, -mw / 2, topY + mh, -mw / 2, topY);
        ctx.closePath();
        ctx.fill();
        ctx.stroke();

        ctx.shadowBlur = 0;
        ctx.fillStyle = 'rgba(244, 114, 182, 0.78)';
        ctx.beginPath();
        ctx.moveTo(-mw * 0.3, topY + mh * 0.68);
        ctx.quadraticCurveTo(0, topY + mh * 0.34, mw * 0.3, topY + mh * 0.68);
        ctx.quadraticCurveTo(0, topY + mh * 0.88, -mw * 0.3, topY + mh * 0.68);
        ctx.fill();
      }
    } else if (eff === 'speaking') {
      // Compact attentive eyes + live 5-bar holographic waveform
      this._roundRect(ctx, -12 + ex * 0.5, -10 + ey * 0.5, 5, 5.5, 2.5);
      ctx.fill();
      this._roundRect(ctx, 7 + ex * 0.5, -10 + ey * 0.5, 5, 5.5, 2.5);
      ctx.fill();
      const baseAmp = 0.28 + this.audioLevel * 0.72;
      for (let i = -2; i <= 2; i++) {
        const barH = 3 + Math.abs(Math.sin(now / 90 + i * 1.2)) * 8 * baseAmp;
        this._roundRect(ctx, i * 5 - 1.3, 5 - barH / 2, 2.6, barH, 1.3);
        ctx.fill();
      }
    } else if (eff === 'thinking') {
      // Scanning digital bar inside visor
      const scanX = Math.sin(now / 190) * 10;
      this._roundRect(ctx, scanX - 8, -4, 16, 4.5, 2.2);
      ctx.fill();
      ctx.globalAlpha = 0.35;
      this._roundRect(ctx, -16, 4, 32, 1.5, 1);
      ctx.fill();
      ctx.globalAlpha = 1;
    } else if (eff === 'watching') {
      // Cozy attentive eyes gazing slightly right toward video screen + gentle reflection & smile
      for (const sx of [-10.5, 10.5]) {
        const px = sx - 3.4 + 2.2;
        this._roundRect(ctx, px, -6.5, 6.8, 9.2, 3.4);
        ctx.fill();
        ctx.shadowBlur = 0;
        ctx.fillStyle = '#e0e7ff';
        ctx.beginPath();
        ctx.arc(px + 4.4, -4.2, 1.15, 0, Math.PI * 2);
        ctx.fill();
        ctx.fillStyle = theme.eye;
        ctx.shadowColor = theme.eye;
        ctx.shadowBlur = 8;
      }
      ctx.shadowBlur = 0;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(0, 5.2, 3.0, 0.25, Math.PI - 0.25);
      ctx.stroke();
    } else {
      // Expressive glowing capsule LED eyes
      const eyeW = eff === 'hot' ? 6.2 : 6.8;
      const eyeH = eff === 'hot' ? 7.5 : 10.5;
      this._roundRect(ctx, -10.5 - eyeW / 2 + ex, -2 - eyeH / 2 + ey, eyeW, eyeH, 3.4);
      ctx.fill();
      this._roundRect(ctx, 10.5 - eyeW / 2 + ex, -2 - eyeH / 2 + ey, eyeW, eyeH, 3.4);
      ctx.fill();

      // Tiny friendly LED mouth arc
      ctx.shadowBlur = 0;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      if (eff === 'hot') {
        ctx.arc(0, 7.5, 3.2, Math.PI * 1.15, Math.PI * 1.85);
      } else {
        ctx.arc(0, 4.5, 3.2, 0.2, Math.PI - 0.2);
      }
      ctx.stroke();
    }
    ctx.shadowBlur = 0;

    // Music Headphones with spring transition
    if (this.headphoneAnim > 0.04) {
      ctx.save();
      ctx.globalAlpha = this.headphoneAnim;
      ctx.scale(0.86 + 0.14 * this.headphoneAnim, 0.86 + 0.14 * this.headphoneAnim);
      ctx.strokeStyle = activeHex;
      ctx.lineWidth = 3.2;
      ctx.beginPath();
      ctx.arc(0, -3, 30, Math.PI * 1.06, Math.PI * 1.94);
      ctx.stroke();

      ctx.fillStyle = '#0f172a';
      ctx.strokeStyle = activeHex;
      ctx.lineWidth = 1.8;
      for (const side of [-1, 1]) {
        this._roundRect(ctx, side * 29 - 4.5, -10, 9, 17, 4.5);
        ctx.fill();
        ctx.stroke();
      }
      ctx.restore();
    }

    // Handheld Cyber Microphone with smooth pop-in animation
    if (this.micAnim > 0.04) {
      const micBob = Math.sin(now / 420) * 1.8 + (1 - this.micAnim) * 10;
      const micRot = -0.52 + Math.sin(now / 680) * 0.04;
      ctx.save();
      ctx.globalAlpha = this.micAnim;
      ctx.translate(18, 13 + micBob);
      ctx.rotate(micRot);

      // Mic handle shaft
      ctx.fillStyle = '#1e293b';
      ctx.strokeStyle = '#64748b';
      ctx.lineWidth = 1;
      this._roundRect(ctx, -2.5, -2, 5, 13, 2.5);
      ctx.fill();
      ctx.stroke();

      // Right floating paw gripping mic
      ctx.fillStyle = '#e2e8f0';
      this._roundRect(ctx, -4, 3, 8, 6.5, 3.2);
      ctx.fill();

      // Glowing cyber mic capsule head
      ctx.fillStyle = '#0f172a';
      ctx.strokeStyle = activeHex;
      ctx.shadowColor = activeHex;
      ctx.shadowBlur = 6 + this.smoothPeak * 8;
      ctx.lineWidth = 1.6;
      ctx.beginPath();
      ctx.arc(0, -5, 4.8, 0, Math.PI * 2);
      ctx.fill();
      ctx.stroke();
      ctx.shadowBlur = 0;

      // Live audio wave arcs radiating from mic head
      if (this.smoothPeak > 0.1) {
        ctx.strokeStyle = `rgba(${activeRgb}, ${Math.min(0.85, this.smoothPeak + 0.25)})`;
        ctx.lineWidth = 1.3;
        ctx.beginPath();
        ctx.arc(0, -5, 7.5 + this.smoothPeak * 2, Math.PI * 1.1, Math.PI * 1.85);
        ctx.stroke();
      }
      ctx.restore();
    }

    // Low Battery Amber Indicator
    if (this.lowBattery && eff === 'idle') {
      ctx.save();
      ctx.fillStyle = '#f59e0b';
      this._roundRect(ctx, -26, -28, 10, 5.5, 1.5);
      ctx.fill();
      ctx.restore();
    }

    // Custom Pet Accessories
    if (this.accessory === 'visor_glasses') {
      ctx.save();
      ctx.fillStyle = 'rgba(15, 23, 42, 0.72)';
      ctx.strokeStyle = activeLight;
      ctx.lineWidth = 1.5;
      this._roundRect(ctx, -17, -10.5, 14, 7.5, 2.5);
      ctx.fill();
      ctx.stroke();
      this._roundRect(ctx, 3, -10.5, 14, 7.5, 2.5);
      ctx.fill();
      ctx.stroke();
      ctx.beginPath();
      ctx.moveTo(-3, -7);
      ctx.lineTo(3, -7);
      ctx.stroke();
      ctx.restore();
    } else if (this.accessory === 'beanie') {
      ctx.save();
      ctx.fillStyle = '#1e293b';
      ctx.strokeStyle = activeHex;
      ctx.lineWidth = 1.4;
      ctx.beginPath();
      ctx.arc(0, -19, 17, Math.PI, 0);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      this._roundRect(ctx, -18, -21, 36, 5.5, 2.6);
      ctx.fillStyle = '#334155';
      ctx.fill();
      ctx.stroke();
      ctx.restore();
    } else if (this.accessory === 'crown') {
      const floatY = Math.sin(now / 380) * 1.4;
      ctx.save();
      ctx.translate(0, -31 + floatY);
      ctx.fillStyle = '#fbbf24';
      ctx.strokeStyle = '#fef08a';
      ctx.shadowColor = '#fbbf24';
      ctx.shadowBlur = 8;
      ctx.lineWidth = 1.1;
      ctx.beginPath();
      ctx.moveTo(-9, 5);
      ctx.lineTo(-10, -4);
      ctx.lineTo(-4, 0);
      ctx.lineTo(0, -6);
      ctx.lineTo(4, 0);
      ctx.lineTo(10, -4);
      ctx.lineTo(9, 5);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
      ctx.shadowBlur = 0;
      ctx.restore();
    } else if (this.accessory === 'halo') {
      const floatY = Math.sin(now / 420) * 1.5;
      ctx.save();
      ctx.strokeStyle = activeLight;
      ctx.shadowColor = activeHex;
      ctx.shadowBlur = 9;
      ctx.lineWidth = 2.2;
      ctx.beginPath();
      ctx.ellipse(0, -33 + floatY, 13, 3.8, 0, 0, Math.PI * 2);
      ctx.stroke();
      ctx.shadowBlur = 0;
      ctx.restore();
    }

    // Hot GPU Drop & Breeze
    if (eff === 'hot') {
      ctx.fillStyle = '#38bdf8';
      ctx.beginPath();
      ctx.moveTo(21, -18);
      ctx.quadraticCurveTo(25, -11, 21, -8);
      ctx.quadraticCurveTo(17, -11, 21, -18);
      ctx.fill();
    }

    ctx.restore();

    // 4. Particles (hearts, sparkles, music notes, Zzz)
    ctx.font = '600 11px "Segoe UI", sans-serif';
    ctx.textAlign = 'center';
    for (const p of this.particles) {
      ctx.globalAlpha = Math.max(0, p.alpha);
      ctx.fillStyle = p.color;
      const label =
        p.kind === 'heart'
          ? '♥'
          : p.kind === 'double_note'
            ? '♫'
            : p.kind === 'note'
              ? '♪'
              : p.kind === 'z'
                ? 'z'
                : '✦';
      ctx.fillText(label, p.x, p.y);
    }
    ctx.globalAlpha = 1;
  }
}

window.VectorCyberPet = VectorCyberPet;
