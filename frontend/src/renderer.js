const { ipcRenderer, webUtils } = require('electron');

const API_BASE = 'http://127.0.0.1:8765';
const WS_URL = 'ws://127.0.0.1:8765/ws';

const shell = document.getElementById('notch-shell');
const handleBar = document.getElementById('handle-bar');
const handlePill = handleBar.querySelector('.handle-pill');
const handleGlow = document.getElementById('handle-glow');
const handlePrivacyMic = document.getElementById('handle-privacy-mic');
const handlePrivacyCam = document.getElementById('handle-privacy-cam');
const handleAmbient = document.getElementById('handle-ambient');
const handleShieldDot = document.getElementById('handle-shield-dot');
const peekView = document.getElementById('peek-view');
const peekCover = document.getElementById('peek-cover');
const peekIcon = document.getElementById('peek-icon');
const peekTitle = document.getElementById('peek-title');
const peekSub = document.getElementById('peek-sub');
const miniLyricBar = document.getElementById('mini-lyric-bar');
const miniLyricText = document.getElementById('mini-lyric-text');
const miniPlayBtn = document.getElementById('mini-play-btn');
const miniIconPlay = document.getElementById('mini-icon-play');
const miniIconPause = document.getElementById('mini-icon-pause');
const miniEqBars = Array.from(document.querySelectorAll('#mini-eq span'));
const openView = document.getElementById('open-view');
const closeHandle = document.getElementById('close-handle');
const ambientTint = document.getElementById('ambient-tint');

const petStage = document.getElementById('pet-stage');
const petCanvas = document.getElementById('pet-canvas');
const petMood = document.getElementById('pet-mood');
const petCaption = document.getElementById('pet-caption');
const btnPetWardrobe = document.getElementById('btn-pet-wardrobe');
const petWardrobe = document.getElementById('pet-wardrobe');
const petLevelBadge = document.getElementById('pet-level-badge');
const petXpFill = document.getElementById('pet-xp-fill');
const vitalCpu = document.getElementById('vital-cpu');
const vitalGpu = document.getElementById('vital-gpu');
const vitalNet = document.getElementById('vital-net');

const headerTimer = document.getElementById('header-timer');
const headerTimerText = document.getElementById('header-timer-text');

const expandedCover = document.getElementById('expanded-cover');
const expandedCoverFallback = document.getElementById('expanded-cover-fallback');
const expandedTitle = document.getElementById('expanded-title');
const expandedArtist = document.getElementById('expanded-artist');
const musicPos = document.getElementById('music-pos');
const musicDur = document.getElementById('music-dur');
const musicSeekTrack = document.getElementById('music-seek-track');
const musicProgressFill = document.getElementById('music-progress-fill');
const musicSeekThumb = document.getElementById('music-seek-thumb');
const btnMiniLyric = document.getElementById('btn-mini-lyric');
const iconPlay = document.getElementById('icon-play');
const iconPause = document.getElementById('icon-pause');
const lyricsSyncBadge = document.getElementById('lyrics-sync-badge');
const mediaSessionSelect = document.getElementById('media-session-select');
const btnOffsetMinus = document.getElementById('btn-offset-minus');
const lyricOffsetVal = document.getElementById('lyric-offset-val');
const btnOffsetPlus = document.getElementById('btn-offset-plus');
const btnMediaKind = document.getElementById('btn-media-kind');
const lyricPrev = document.getElementById('lyric-prev');
const lyricCurr = document.getElementById('lyric-curr');
const lyricRomaji = document.getElementById('lyric-romaji');
const lyricNext = document.getElementById('lyric-next');

const metricCpu = document.getElementById('metric-cpu');
const metricNet = document.getElementById('metric-net');
const metricRam = document.getElementById('metric-ram');
const barRam = document.getElementById('bar-ram');
const gpuLabel = document.getElementById('gpu-label');
const metricGpu = document.getElementById('metric-gpu');
const barGpu = document.getElementById('bar-gpu');
const metricNetTotal = document.getElementById('metric-net-total');
const sparkCpu = document.getElementById('spark-cpu');
const sparkNet = document.getElementById('spark-net');
const volumeSlider = document.getElementById('volume-slider');
const volIconOn = document.getElementById('vol-icon-on');
const volIconOff = document.getElementById('vol-icon-off');
const btnMute = document.getElementById('btn-mute');
const volumeLabel = document.getElementById('volume-label');

const appsList = document.getElementById('apps-list');
const clipboardList = document.getElementById('clipboard-list');
const shelfList = document.getElementById('shelf-list');
const appMixerList = document.getElementById('app-mixer-list');
const btnStopTimer = document.getElementById('btn-stop-timer');
const todoInput = document.getElementById('todo-input');
const todoAddBtn = document.getElementById('todo-add-btn');
const todoList = document.getElementById('todo-list');

const memCount = document.getElementById('mem-count');
const ollamaBadge = document.getElementById('ollama-badge');
const aiResponse = document.getElementById('ai-response');
const aiInput = document.getElementById('ai-input');
const aiSendBtn = document.getElementById('ai-send-btn');
const aiMicBtn = document.getElementById('ai-mic-btn');
const btnTtsToggle = document.getElementById('btn-tts-toggle');
const ttsWave = document.getElementById('tts-wave');

const btnPresMode = document.getElementById('btn-pres-mode');
const btnSettings = document.getElementById('btn-settings');
const settingsDrawer = document.getElementById('settings-drawer');
const btnCloseSettings = document.getElementById('btn-close-settings');
const setLang = document.getElementById('set-lang');
const setMonitor = document.getElementById('set-monitor');
const setAmbient = document.getElementById('set-ambient');
const setAutohide = document.getElementById('set-autohide');
const setPres = document.getElementById('set-pres');
const setDiagStats = document.getElementById('set-diag-stats');
const btnExportDiag = document.getElementById('btn-export-diag');

const brightSlider = document.getElementById('bright-slider');
const brightLabel = document.getElementById('bright-label');
const audioDeviceSelect = document.getElementById('audio-device-select');
const disksStrip = document.getElementById('disks-strip');
const usbStrip = document.getElementById('usb-strip');
const btnCleanTemp = document.getElementById('btn-clean-temp');
const culpritsList = document.getElementById('culprits-list');
const btnLoadStartup = document.getElementById('btn-load-startup');
const startupList = document.getElementById('startup-list');
const totpList = document.getElementById('totp-list');
const totpLabel = document.getElementById('totp-label');
const totpSecret = document.getElementById('totp-secret');
const btnAddTotp = document.getElementById('btn-add-totp');
const btnMicGate = document.getElementById('btn-mic-gate');
const ragDocsStrip = document.getElementById('rag-docs-strip');
const aiPersonaSelect = document.getElementById('ai-persona-select');
const btnVisionOcr = document.getElementById('btn-vision-ocr');
const btnAiBriefing = document.getElementById('btn-ai-briefing');
const setTtsEngine = document.getElementById('set-tts-engine');
const setFollowup = document.getElementById('set-followup');
const setWakeword = document.getElementById('set-wakeword');
const setRoaming = document.getElementById('set-roaming');

const btnOmni = document.getElementById('btn-omni');
const omniPalette = document.getElementById('omni-palette');
const btnCloseOmni = document.getElementById('btn-close-omni');
const btnEyedropper = document.getElementById('btn-eyedropper');
const omniInput = document.getElementById('omni-input');
const omniColorChip = document.getElementById('omni-color-chip');
const omniResults = document.getElementById('omni-results');
const contextHudBar = document.getElementById('context-hud-bar');
const contextHudBadge = document.getElementById('context-hud-badge');
const contextHudDetail = document.getElementById('context-hud-detail');
const contextHudActions = document.getElementById('context-hud-actions');
const layoutNameInput = document.getElementById('layout-name-input');
const btnSaveLayout = document.getElementById('btn-save-layout');
const layoutsStrip = document.getElementById('layouts-strip');
const dropzoneActionsBar = document.getElementById('dropzone-actions-bar');
const dropzoneTargetName = document.getElementById('dropzone-target-name');
const btnCloseDropzone = document.getElementById('btn-close-dropzone');
const dropzoneActionBtns = document.getElementById('dropzone-action-btns');
const dropzoneResult = document.getElementById('dropzone-result');
const qrTextInput = document.getElementById('qr-text-input');
const btnMakeQr = document.getElementById('btn-make-qr');
const btnBridgeQr = document.getElementById('btn-bridge-qr');
const btnBridgeCopy = document.getElementById('btn-bridge-copy');
const btnBridgeRotate = document.getElementById('btn-bridge-rotate');
const bridgeUrlLabel = document.getElementById('bridge-url-label');
const bridgeQrImg = document.getElementById('bridge-qr-img');
const focusScoreBadge = document.getElementById('focus-score-badge');
const btnFocusBreakAck = document.getElementById('btn-focus-break-ack');
const focusAppsList = document.getElementById('focus-apps-list');
const cdTitleInput = document.getElementById('cd-title-input');
const cdDateInput = document.getElementById('cd-date-input');
const btnAddCd = document.getElementById('btn-add-cd');
const countdownsList = document.getElementById('countdowns-list');
const macrosStrip = document.getElementById('macros-strip');
const btnAddRuleToggle = document.getElementById('btn-add-rule-toggle');
const autoRuleForm = document.getElementById('auto-rule-form');
const ruleNameInput = document.getElementById('rule-name-input');
const ruleTriggerSelect = document.getElementById('rule-trigger-select');
const ruleTvalInput = document.getElementById('rule-tval-input');
const ruleActionSelect = document.getElementById('rule-action-select');
const ruleAvalInput = document.getElementById('rule-aval-input');
const btnSaveRule = document.getElementById('btn-save-rule');
const automationsList = document.getElementById('automations-list');
const btnReloadPlugins = document.getElementById('btn-reload-plugins');
const pluginsList = document.getElementById('plugins-list');
const uiToast = document.getElementById('ui-toast');
const handleAmbientProgress = document.getElementById('handle-ambient-progress');
const musicEqStrip = document.getElementById('music-eq-strip');
const habitatCard = document.querySelector('.habitat-card');
const setWeatherCity = document.getElementById('set-weather-city');
const aiQuickPrompts = document.getElementById('ai-quick-prompts');

const musicEqBars = [];
if (musicEqStrip) {
  for (let i = 0; i < 16; i += 1) {
    const bar = document.createElement('span');
    musicEqStrip.appendChild(bar);
    musicEqBars.push(bar);
  }
}

const pet = new window.VectorCyberPet(petCanvas);

let mode = 'bar'; // 'bar' | 'peek' | 'open'
let peekTimer = null;
let captionOverrideUntil = 0;
let captionOverrideText = '';
let openedAt = 0;
let lastMouseInteractive = false;
let idleSinceMs = performance.now();
let isThinking = false;
let isSpeaking = false;
let ttsEnabled = true;
let isDraggingVolume = false;
let lastTrackSignature = null;
let lastVocalLyric = '';
let lastCoverVersion = '';
let lastState = null;
let activeTimerId = '';
let availableOllamaModels = [];
let lastAppsSignature = '';
let lastClipSignature = '';
let lastShelfSignature = '';
let mediaRecorder = null;
let recordedChunks = [];
let activeAudio = null;
let activeAudioCtx = null;
let activeAudioUrl = '';
let miniLyricEnabled = true;
let karaokeRafId = null;
let petClickCombo = 0;
let lastPetClickMs = 0;
const petRubState = { lastX: null, lastDir: 0, flips: 0, windowStart: 0 };
let isSeeking = false;
let isDraggingAppVol = false;
let lastMixerSignature = '';
let lastPetProfileSig = '';
let lastTodosSignature = '';
let lastExtractedCover = '';
let currentAlbumAccent = null;
let currentLang = 'id';
let fullscreenRevealTimer = null;
let isDraggingBright = false;
let lastBright = 80;
let lastVolLevel = 50;
let lastDiskSig = '';
let lastUsbSig = '';
let lastCulpritSig = '';
let lastTotpSig = '';
let lastAudioDevRefreshAt = 0;
let lastSettingsSig = '';
let lastRagSig = '';
let lastSessionsSig = '';
let currentLyricOffset = 0;
let currentKindOverride = 'auto';
let lastRoamingFlag = null;
let lastLayoutsSig = '';
let lastFocusSig = '';
let lastHudSig = '';
let lastAutoSig = '';
let lastPluginSig = '';
let lastBridgeUrl = '';
let isDraggingWinOpacity = false;

function tKey(key) {
  return window.CyberI18n ? window.CyberI18n.t(currentLang, key) : key;
}

function applyLanguage(lang) {
  currentLang = lang || 'id';
  const tabMap = {
    'tab-music': 'tab_music',
    'tab-sys': 'tab_sys',
    'tab-apps': 'tab_apps',
    'tab-clip': 'tab_clip',
    'tab-shelf': 'tab_shelf',
    'tab-tasks': 'tab_tasks',
    'tab-ai': 'tab_ai',
  };
  document.querySelectorAll('.seg-btn').forEach((btn) => {
    const k = tabMap[btn.dataset.tab];
    const span = btn.querySelector('span');
    if (k && span) span.textContent = tKey(k);
  });
  const setPairs = [
    ['settings-title-text', 'settings_title'],
    ['lbl-set-lang', 'lang_label'],
    ['lbl-set-monitor', 'monitor_label'],
    ['lbl-set-autohide', 'autohide_label'],
    ['lbl-set-ambient', 'ambient_label'],
    ['lbl-set-pres', 'pres_label'],
    ['btn-export-diag', 'export_diag'],
  ];
  for (const [id, key] of setPairs) {
    const el = document.getElementById(id);
    if (el) el.textContent = tKey(key);
  }
  todoInput.placeholder = tKey('todo_placeholder');
  aiInput.placeholder = tKey('ai_placeholder');
}

async function saveSettingsPatch(patch) {
  const res = await fetch(`${API_BASE}/api/settings`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ patch }),
  });
  if (res.ok) {
    const out = await res.json();
    if (out.settings) {
      renderSettings(out.settings);
    }
  }
}

function _rgbToHsl(r, g, b) {
  const rn = r / 255;
  const gn = g / 255;
  const bn = b / 255;
  const max = Math.max(rn, gn, bn);
  const min = Math.min(rn, gn, bn);
  const l = (max + min) / 2;
  if (max === min) return [0, 0, l];
  const d = max - min;
  const s = l > 0.5 ? d / (2 - max - min) : d / (max + min);
  let h = 0;
  if (max === rn) h = (gn - bn) / d + (gn < bn ? 6 : 0);
  else if (max === gn) h = (bn - rn) / d + 2;
  else h = (rn - gn) / d + 4;
  return [h / 6, s, l];
}

function _hslToRgb(h, s, l) {
  const hue2rgb = (p, q, t) => {
    let tt = t;
    if (tt < 0) tt += 1;
    if (tt > 1) tt -= 1;
    if (tt < 1 / 6) return p + (q - p) * 6 * tt;
    if (tt < 1 / 2) return q;
    if (tt < 2 / 3) return p + (q - p) * (2 / 3 - tt) * 6;
    return p;
  };
  const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
  const p = 2 * l - q;
  return [
    Math.round(hue2rgb(p, q, h + 1 / 3) * 255),
    Math.round(hue2rgb(p, q, h) * 255),
    Math.round(hue2rgb(p, q, h - 1 / 3) * 255),
  ];
}

function _toHex(r, g, b) {
  return `#${[r, g, b].map((v) => v.toString(16).padStart(2, '0')).join('')}`;
}

function extractDominantColor(imgEl) {
  try {
    const c = document.createElement('canvas');
    c.width = 24;
    c.height = 24;
    const ctx = c.getContext('2d');
    ctx.drawImage(imgEl, 0, 0, 24, 24);
    const pixels = ctx.getImageData(0, 0, 24, 24).data;
    const bins = Array.from({ length: 12 }, () => ({ score: 0, r: 0, g: 0, b: 0, count: 0 }));

    for (let i = 0; i < pixels.length; i += 4) {
      const r = pixels[i];
      const g = pixels[i + 1];
      const b = pixels[i + 2];
      const a = pixels[i + 3];
      if (a < 180 || Math.max(r, g, b) < 35) continue;
      const [h, s, l] = _rgbToHsl(r, g, b);
      if (s < 0.14) continue;
      const idx = Math.min(11, Math.floor(h * 12));
      const w = s * (1.2 - Math.abs(l - 0.5));
      bins[idx].score += w;
      bins[idx].r += r;
      bins[idx].g += g;
      bins[idx].b += b;
      bins[idx].count += 1;
    }

    bins.sort((a, b) => b.score - a.score);
    const best = bins[0];
    if (!best || best.count === 0) return null;

    const avgR = best.r / best.count;
    const avgG = best.g / best.count;
    const avgB = best.b / best.count;
    const [h, s, l] = _rgbToHsl(avgR, avgG, avgB);
    const calS = Math.max(0.62, Math.min(0.90, s));
    const calL = Math.max(0.55, Math.min(0.70, l));
    const [mr, mg, mb] = _hslToRgb(h, calS, calL);
    const [lr, lg, lb] = _hslToRgb(h, Math.min(0.95, calS + 0.05), Math.min(0.84, calL + 0.14));

    return {
      hex: _toHex(mr, mg, mb),
      rgb: `${mr}, ${mg}, ${mb}`,
      lightHex: _toHex(lr, lg, lb),
    };
  } catch {
    return null;
  }
}

function applyAlbumTheme(accent) {
  currentAlbumAccent = accent;
  const root = document.documentElement;
  if (!accent) {
    resetAlbumTheme();
    return;
  }
  root.style.setProperty('--album-accent', accent.hex);
  root.style.setProperty('--album-accent-rgb', accent.rgb);
  root.style.setProperty('--album-accent-light', accent.lightHex);
  pet.setAccentColor(accent);
  ambientTint.style.background = `radial-gradient(circle at 32% 15%, rgba(${accent.rgb}, 0.24), rgba(129, 140, 248, 0.08) 48%, transparent 74%)`;
}

function resetAlbumTheme() {
  currentAlbumAccent = null;
  lastExtractedCover = '';
  const root = document.documentElement;
  root.style.setProperty('--album-accent', '#22d3ee');
  root.style.setProperty('--album-accent-rgb', '34, 211, 238');
  root.style.setProperty('--album-accent-light', '#67e8f9');
  pet.setAccentColor(null);
  ambientTint.style.background = '';
}

async function awardPetXp(amount, reason = '') {
  try {
    const res = await fetch(`${API_BASE}/api/pet/xp`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ amount, reason }),
    });
    const out = await res.json();
    if (out.profile) {
      renderPetProfile(out.profile);
    }
    if (out.leveled_up && out.profile) {
      pet.triggerExcited();
      setCaptionOverride(`Level Up! Lv.${out.profile.level} ★`, 3400);
    }
  } catch {
    // Ignore transient XP network failures
  }
}

function formatSec(sec) {
  const s = Math.max(0, Math.floor(sec || 0));
  const mins = Math.floor(s / 60);
  const rem = s % 60;
  return `${mins}:${rem.toString().padStart(2, '0')}`;
}

function setInteractive(interactive) {
  if (interactive !== lastMouseInteractive) {
    lastMouseInteractive = interactive;
    ipcRenderer.send('set-ignore-mouse-events', !interactive, { forward: true });
  }
}

let uiToastTimer = null;
function showToast(text, ms = 2400) {
  if (!uiToast || !text) return;
  uiToast.textContent = text;
  uiToast.classList.remove('hidden');
  if (uiToastTimer) clearTimeout(uiToastTimer);
  uiToastTimer = setTimeout(() => {
    uiToast.classList.add('hidden');
  }, ms);
}

function setCaptionOverride(text, ms = 3200) {
  captionOverrideText = text;
  captionOverrideUntil = performance.now() + ms;
  petCaption.textContent = text;
  if (mode === 'open') showToast(text, Math.min(2600, ms));
}

function renderEmptyState(container, msg, ctaLabel = '', onCta = null) {
  const wrap = document.createElement('div');
  wrap.className = 'empty-state';
  const svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', '0 0 24 24');
  svg.setAttribute('width', '24');
  svg.setAttribute('height', '24');
  svg.setAttribute('fill', 'none');
  svg.setAttribute('stroke', 'currentColor');
  svg.setAttribute('stroke-width', '1.6');
  const rect = document.createElementNS('http://www.w3.org/2000/svg', 'rect');
  rect.setAttribute('x', '3');
  rect.setAttribute('y', '4');
  rect.setAttribute('width', '18');
  rect.setAttribute('height', '16');
  rect.setAttribute('rx', '3');
  svg.appendChild(rect);
  const txt = document.createElement('span');
  txt.textContent = msg;
  wrap.append(svg, txt);
  if (ctaLabel && typeof onCta === 'function') {
    const btn = document.createElement('button');
    btn.className = 'mini-btn active';
    btn.textContent = ctaLabel;
    btn.onclick = onCta;
    wrap.appendChild(btn);
  }
  container.appendChild(wrap);
}

function appendInlineFormatted(parent, line) {
  const parts = String(line || '').split(/(`[^`]+`|\*\*[^*]+\*\*)/g);
  for (const part of parts) {
    if (!part) continue;
    if (part.startsWith('`') && part.endsWith('`') && part.length > 2) {
      const code = document.createElement('code');
      code.className = 'md-inline';
      code.textContent = part.slice(1, -1);
      parent.appendChild(code);
    } else if (part.startsWith('**') && part.endsWith('**') && part.length > 4) {
      const strong = document.createElement('strong');
      strong.textContent = part.slice(2, -2);
      parent.appendChild(strong);
    } else {
      parent.appendChild(document.createTextNode(part));
    }
  }
}

function formatMarkdownSafe(container, text) {
  container.replaceChildren();
  const segments = String(text || '').split(/```(?:[a-zA-Z0-9_-]+)?\n?([\s\S]*?)```/g);
  for (let i = 0; i < segments.length; i += 1) {
    const seg = segments[i];
    if (i % 2 === 1) {
      const wrap = document.createElement('div');
      wrap.className = 'md-code-wrap';
      const pre = document.createElement('pre');
      pre.textContent = seg.trim();
      const copyBtn = document.createElement('button');
      copyBtn.className = 'mini-btn md-code-copy';
      copyBtn.textContent = 'Copy';
      copyBtn.onclick = () => copyTextFeedback(seg.trim(), 'Kode disalin.');
      wrap.append(copyBtn, pre);
      container.appendChild(wrap);
      continue;
    }
    const lines = seg.split('\n');
    let listEl = null;
    for (const rawLine of lines) {
      const trimmed = rawLine.trim();
      if (!trimmed) {
        listEl = null;
        continue;
      }
      if (/^#{1,3}\s+/.test(trimmed)) {
        listEl = null;
        const h = document.createElement('div');
        h.className = 'md-h';
        appendInlineFormatted(h, trimmed.replace(/^#{1,3}\s+/, ''));
        container.appendChild(h);
      } else if (/^[-*]\s+/.test(trimmed)) {
        if (!listEl) {
          listEl = document.createElement('ul');
          listEl.className = 'md-list';
          container.appendChild(listEl);
        }
        const li = document.createElement('li');
        appendInlineFormatted(li, trimmed.replace(/^[-*]\s+/, ''));
        listEl.appendChild(li);
      } else {
        listEl = null;
        const p = document.createElement('div');
        p.className = 'md-p';
        appendInlineFormatted(p, trimmed);
        container.appendChild(p);
      }
    }
  }
}

function shouldRunKaraokeLoop() {
  return (
    (mode === 'open' || mode === 'lyric') &&
    Boolean(lastState?.media?.active && lastState.media.is_playing && lastState.media.has_synced_lyrics)
  );
}

function stopKaraokeLoop() {
  if (karaokeRafId !== null) {
    cancelAnimationFrame(karaokeRafId);
    karaokeRafId = null;
  }
}

function karaokeFrame(now) {
  karaokeRafId = null;
  if (!shouldRunKaraokeLoop()) return;
  const pct = lastState?.media?.is_singing_line
    ? Math.round(pet.getLiveLyricProgress(now) * 1000) / 10
    : 100;
  lyricCurr.style.setProperty('--karaoke-pct', `${pct}%`);
  miniLyricText.style.setProperty('--karaoke-pct', `${pct}%`);

  if (mode === 'lyric' && miniEqBars.length > 0) {
    const peak = Math.max(0.22, Number(lastState?.audio_peak) || 0.25);
    miniEqBars.forEach((bar, idx) => {
      const h = 3 + Math.round((0.45 + 0.55 * Math.abs(Math.sin(now / 150 + idx * 1.1))) * peak * 9);
      bar.style.height = `${Math.min(12, Math.max(3, h))}px`;
    });
  }
  karaokeRafId = requestAnimationFrame(karaokeFrame);
}

function ensureKaraokeLoop() {
  if (karaokeRafId === null && shouldRunKaraokeLoop()) {
    karaokeRafId = requestAnimationFrame(karaokeFrame);
  }
}

function enterBar() {
  mode = 'bar';
  if (peekTimer) {
    clearTimeout(peekTimer);
    peekTimer = null;
  }
  stopKaraokeLoop();
  pet.setPaused(true);
  shell.setAttribute('data-state', 'bar');
  handlePill.style.height = '';
  setInteractive(false);
}

function enterLyricBar() {
  if (mode === 'open') return;
  mode = 'lyric';
  if (peekTimer) {
    clearTimeout(peekTimer);
    peekTimer = null;
  }
  pet.setPaused(true);
  shell.setAttribute('data-state', 'lyric');
  handlePill.style.height = '';
  ensureKaraokeLoop();
}

function enterPeek(title, sub, coverUrl = '', durationMs = 3600) {
  if (mode === 'open') return;
  mode = 'peek';
  stopKaraokeLoop();
  peekTitle.textContent = title;
  peekSub.textContent = sub;
  if (coverUrl) {
    peekCover.src = coverUrl;
    peekCover.classList.remove('hidden');
    peekIcon.classList.add('hidden');
  } else {
    peekCover.classList.add('hidden');
    peekIcon.classList.remove('hidden');
  }
  shell.setAttribute('data-state', 'peek');
  if (peekTimer) clearTimeout(peekTimer);
  peekTimer = setTimeout(() => {
    if (mode === 'peek') {
      if (
        miniLyricEnabled &&
        lastState?.media?.active &&
        lastState.media.is_playing &&
        lastState.media.has_synced_lyrics
      ) {
        enterLyricBar();
      } else {
        enterBar();
      }
    }
  }, durationMs);
}

function enterOpen(tabId = null) {
  mode = 'open';
  openedAt = performance.now();
  idleSinceMs = openedAt;
  if (peekTimer) {
    clearTimeout(peekTimer);
    peekTimer = null;
  }
  handlePill.style.height = '';
  shell.setAttribute('data-state', 'open');
  pet.setPaused(false);
  ensureKaraokeLoop();
  setInteractive(true);
  ipcRenderer.send('focus-window');
  if (tabId) activateTab(tabId);
  if (lastState) {
    requestAnimationFrame(() => {
      window.drawSparkline(sparkCpu, lastState.system.cpu.history || [], '#38bdf8', 100);
      window.drawSparkline(sparkNet, lastState.system.network.down_history || [], '#22d3ee', null);
    });
  }
}

function activateTab(tabId) {
  document.querySelectorAll('.seg-btn').forEach((b) => {
    b.classList.toggle('active', b.dataset.tab === tabId);
  });
  document.querySelectorAll('.tab-panel').forEach((p) => {
    p.classList.toggle('active', p.id === tabId);
  });
  if (tabId === 'tab-sys' && lastState) {
    requestAnimationFrame(() => {
      window.drawSparkline(sparkCpu, lastState.system.cpu.history || [], '#38bdf8', 100);
      window.drawSparkline(sparkNet, lastState.system.network.down_history || [], '#22d3ee', null);
    });
  }
}

// ==================== CLICK & PULL-DOWN / PULL-UP GESTURES ====================
let handleDrag = null;

handleBar.addEventListener('click', (e) => {
  e.stopPropagation();
});

handleBar.addEventListener('pointerdown', (e) => {
  if (e.button === 1) {
    e.preventDefault();
    sendMediaAction('play_pause');
    return;
  }
  e.preventDefault();
  e.stopPropagation();
  handleDrag = { startX: e.clientX, startY: e.clientY, pulled: false };
  handleBar.setPointerCapture(e.pointerId);
});

handleBar.addEventListener('pointermove', (e) => {
  if (!handleDrag) return;
  const dx = e.clientX - handleDrag.startX;
  const dy = e.clientY - handleDrag.startY;
  if (dy > 2 && Math.abs(dy) > Math.abs(dx)) {
    const stretch = Math.min(18, 6 + dy * 0.65);
    handlePill.style.height = `${stretch}px`;
  }
  if (dy >= 16) {
    handleDrag.pulled = true;
    handleDrag = null;
    try {
      handleBar.releasePointerCapture(e.pointerId);
    } catch {
      // Ignore if capture already released
    }
    enterOpen();
  }
});

handleBar.addEventListener('pointerup', (e) => {
  if (!handleDrag) return;
  const dx = e.clientX - handleDrag.startX;
  const dy = Math.abs(e.clientY - handleDrag.startY);
  handleDrag = null;
  handlePill.style.height = '';
  try {
    handleBar.releasePointerCapture(e.pointerId);
  } catch {
    // Ignore if capture already released
  }
  if (Math.abs(dx) >= 28 && dy < 16) {
    sendMediaAction(dx > 0 ? 'next' : 'prev');
    return;
  }
  if (dy < 8 && Math.abs(dx) < 12) {
    enterOpen();
  }
});

[handleBar, miniLyricBar].forEach((el) => {
  el.addEventListener(
    'wheel',
    async (e) => {
      e.preventDefault();
      const step = e.deltaY < 0 ? 1 : -1;
      if (e.shiftKey) {
        lastBright = Math.max(10, Math.min(100, lastBright + step * 6));
        await fetch(`${API_BASE}/api/hardware/brightness`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ level: lastBright }),
        });
      } else {
        lastVolLevel = Math.max(0, Math.min(100, lastVolLevel + step * 5));
        await fetch(`${API_BASE}/api/system/volume`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ level: lastVolLevel }),
        });
      }
    },
    { passive: false },
  );
  el.addEventListener('auxclick', (e) => {
    if (e.button === 1) {
      e.preventDefault();
      sendMediaAction('play_pause');
    }
  });
});

handleBar.addEventListener('pointercancel', () => {
  handleDrag = null;
  handlePill.style.height = '';
});

peekView.addEventListener('click', (e) => {
  e.stopPropagation();
  enterOpen('tab-music');
});

miniLyricBar.addEventListener('click', (e) => {
  e.stopPropagation();
  enterOpen('tab-music');
});

miniPlayBtn.addEventListener('click', (e) => {
  e.stopPropagation();
  sendMediaAction('play_pause');
});

let closeDragStartY = null;
closeHandle.addEventListener('pointerdown', (e) => {
  closeDragStartY = e.clientY;
  closeHandle.setPointerCapture(e.pointerId);
});
closeHandle.addEventListener('pointermove', (e) => {
  if (closeDragStartY === null) return;
  if (closeDragStartY - e.clientY >= 14) {
    closeDragStartY = null;
    enterBar();
  }
});
closeHandle.addEventListener('pointerup', (e) => {
  if (closeDragStartY !== null && Math.abs(e.clientY - closeDragStartY) < 8) {
    enterBar();
  }
  closeDragStartY = null;
});

// ==================== STRICT CLICK-THROUGH & EYE TRACKING ====================
window.addEventListener('mousemove', (e) => {
  if (mode === 'open') {
    setInteractive(true);
    const rect = petCanvas.getBoundingClientRect();
    const nx = ((e.clientX - (rect.left + rect.width / 2)) / 220);
    const ny = ((e.clientY - (rect.top + rect.height / 2)) / 140);
    pet.setLookTarget(nx, ny);
    return;
  }

  const activeEl = mode === 'peek' ? peekView : mode === 'lyric' ? miniLyricBar : handleBar;
  const rect = activeEl.getBoundingClientRect();
  if (shell.classList.contains('fs-hidden')) {
    if (e.clientY <= 3) {
      setInteractive(true);
      if (!fullscreenRevealTimer && !shell.classList.contains('fs-reveal')) {
        fullscreenRevealTimer = setTimeout(() => {
          fullscreenRevealTimer = null;
          shell.classList.add('fs-reveal');
        }, 400);
      }
      return;
    }
    if (e.clientY > 34) {
      if (fullscreenRevealTimer) {
        clearTimeout(fullscreenRevealTimer);
        fullscreenRevealTimer = null;
      }
      shell.classList.remove('fs-reveal');
    }
  }
  const inside =
    e.clientX >= rect.left - 4 &&
    e.clientX <= rect.right + 4 &&
    e.clientY >= 0 &&
    e.clientY <= rect.bottom + 2;
  setInteractive(inside);
});

window.addEventListener('mouseleave', () => {
  if (mode !== 'open') setInteractive(false);
});

window.addEventListener('mousedown', (e) => {
  if (
    mode === 'open' &&
    performance.now() - openedAt > 260 &&
    !openView.contains(e.target)
  ) {
    enterBar();
  }
});

window.addEventListener('blur', () => {
  if (
    mode === 'open' &&
    performance.now() - openedAt > 350 &&
    (!mediaRecorder || mediaRecorder.state !== 'recording')
  ) {
    enterBar();
  }
});

window.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && mode === 'open') {
    enterBar();
  }
});

document.getElementById('collapse-btn').addEventListener('click', (e) => {
  e.stopPropagation();
  enterBar();
});

document.querySelectorAll('.seg-btn').forEach((btn) => {
  btn.addEventListener('click', (e) => {
    e.stopPropagation();
    activateTab(btn.dataset.tab);
  });
});

petStage.addEventListener('mousemove', (e) => {
  if (mode !== 'open') return;
  const rect = petStage.getBoundingClientRect();
  const relY = e.clientY - rect.top;
  if (relY > rect.height * 0.58) return;

  const now = performance.now();
  if (now - petRubState.windowStart > 950) {
    petRubState.flips = 0;
    petRubState.lastDir = 0;
    petRubState.windowStart = now;
  }
  if (petRubState.lastX !== null) {
    const dx = e.clientX - petRubState.lastX;
    if (Math.abs(dx) >= 14) {
      const dir = dx > 0 ? 1 : -1;
      if (petRubState.lastDir !== 0 && dir !== petRubState.lastDir) {
        petRubState.flips += 1;
        if (petRubState.flips >= 3) {
          petRubState.flips = 0;
          petRubState.lastDir = 0;
          petRubState.windowStart = 0;
          pet.triggerPetted(now);
          awardPetXp(8, 'petting');
          const cozyMsgs = [
            'Hehe, enak banget dielus~ ♥',
            'Purr... mood langsung naik!',
            'Lagi dong, nyaman banget!',
          ];
          const msg = cozyMsgs[Math.floor(Math.random() * cozyMsgs.length)];
          setCaptionOverride(msg, 2400);
        }
      }
      petRubState.lastDir = dir;
      petRubState.lastX = e.clientX;
    }
  } else {
    petRubState.lastX = e.clientX;
  }
});

petStage.addEventListener('mouseleave', () => {
  petRubState.lastX = null;
  petRubState.lastDir = 0;
  petRubState.flips = 0;
});

petStage.addEventListener('click', () => {
  const now = performance.now();
  if (now - lastPetClickMs < 1300) {
    petClickCombo += 1;
  } else {
    petClickCombo = 1;
  }
  lastPetClickMs = now;

  if (petClickCombo >= 3) {
    pet.triggerExcited(now);
    awardPetXp(12, 'combo');
    setCaptionOverride(`Combo x${petClickCombo}! Jarvis mode turbo!`);
  } else {
    pet.triggerHappy();
    setCaptionOverride('Hehe, Jarvis siap bantu!');
  }
});

btnPetWardrobe.addEventListener('click', (e) => {
  e.stopPropagation();
  const hidden = petWardrobe.classList.toggle('hidden');
  btnPetWardrobe.classList.toggle('active', !hidden);
});

document.querySelectorAll('[data-skin]').forEach((btn) => {
  btn.addEventListener('click', async (e) => {
    e.stopPropagation();
    const skin = btn.dataset.skin;
    const res = await fetch(`${API_BASE}/api/pet/style`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ skin }),
    });
    const out = await res.json();
    if (out.ok && out.profile) {
      renderPetProfile(out.profile);
      pet.triggerHappy();
      setCaptionOverride(`Skin: ${skin}`);
    }
  });
});

document.querySelectorAll('[data-acc]').forEach((btn) => {
  btn.addEventListener('click', async (e) => {
    e.stopPropagation();
    const accessory = btn.dataset.acc;
    const res = await fetch(`${API_BASE}/api/pet/style`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ accessory }),
    });
    const out = await res.json();
    if (out.ok && out.profile) {
      renderPetProfile(out.profile);
      pet.triggerHappy();
    } else if (out.error) {
      setCaptionOverride(out.error, 2600);
    }
  });
});

expandedCover.addEventListener('load', () => {
  if (!lastState?.media?.active || !lastState.media.has_cover) return;
  const ver = lastState.media.cover_version || '1';
  if (ver === lastExtractedCover) return;
  lastExtractedCover = ver;
  const accent = extractDominantColor(expandedCover);
  if (accent) {
    applyAlbumTheme(accent);
  }
});

// ==================== GLOBAL SHORTCUT IPC ====================
ipcRenderer.on('open-jarvis', () => {
  enterOpen('tab-ai');
  setTimeout(() => aiInput.focus(), 80);
});

ipcRenderer.on('open-jarvis-voice', () => {
  enterOpen('tab-ai');
  if (!mediaRecorder || mediaRecorder.state !== 'recording') {
    startVoiceRecording();
  }
});

ipcRenderer.on('toggle-island', () => {
  if (mode === 'open') enterBar();
  else enterOpen();
});

ipcRenderer.on('open-omni', () => {
  enterOpen();
  openOmniPalette();
});

// ==================== DRAG & DROP FILE SHELF ====================
function extractDroppedPaths(fileList) {
  const paths = [];
  for (const file of fileList) {
    try {
      const resolved = webUtils ? webUtils.getPathForFile(file) : file.path;
      if (resolved) paths.push(resolved);
    } catch {
      if (file.path) paths.push(file.path);
    }
  }
  return paths;
}

['dragenter', 'dragover'].forEach((evtName) => {
  window.addEventListener(evtName, (e) => {
    e.preventDefault();
    setInteractive(true);
    if (mode !== 'open') enterOpen('tab-shelf');
    else activateTab('tab-shelf');
    openView.classList.add('drag-over');
  });
});

window.addEventListener('dragleave', (e) => {
  if (e.relatedTarget === null) {
    openView.classList.remove('drag-over');
  }
});

window.addEventListener('drop', async (e) => {
  e.preventDefault();
  openView.classList.remove('drag-over');
  const paths = extractDroppedPaths(e.dataTransfer.files);
  if (paths.length === 0) return;

  await fetch(`${API_BASE}/api/shelf/add`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ paths }),
  });
  pet.triggerHappy();
  setCaptionOverride(`${paths.length} file disimpan ke Shelf.`);
  inspectDropZone(paths[0], '');
});

// ==================== MEDIA, SEEK & VOLUME CONTROLS ====================
document.getElementById('btn-prev').addEventListener('click', () => sendMediaAction('prev'));
document.getElementById('btn-play-pause').addEventListener('click', () => sendMediaAction('play_pause'));
document.getElementById('btn-next').addEventListener('click', () => sendMediaAction('next'));

btnMiniLyric.addEventListener('click', (e) => {
  e.stopPropagation();
  miniLyricEnabled = !miniLyricEnabled;
  btnMiniLyric.classList.toggle('active', miniLyricEnabled);
  setCaptionOverride(miniLyricEnabled ? 'Mini Lirik aktif saat ditutup.' : 'Mini Lirik dimatikan.');
});

function getSeekRatio(clientX) {
  const rect = musicSeekTrack.getBoundingClientRect();
  if (!rect.width) return 0;
  return Math.max(0, Math.min(1, (clientX - rect.left) / rect.width));
}

function previewSeekRatio(ratio) {
  const pct = Math.round(ratio * 1000) / 10;
  musicProgressFill.style.width = `${pct}%`;
  musicSeekThumb.style.left = `${pct}%`;
  const dur = Number(lastState?.media?.duration_sec) || 0;
  if (dur > 0) {
    musicPos.textContent = formatSec(ratio * dur);
  }
}

musicSeekTrack.addEventListener('pointerdown', (e) => {
  if (!lastState?.media?.active || !(lastState.media.duration_sec > 0)) return;
  e.preventDefault();
  isSeeking = true;
  musicSeekTrack.setPointerCapture(e.pointerId);
  previewSeekRatio(getSeekRatio(e.clientX));
});

musicSeekTrack.addEventListener('pointermove', (e) => {
  if (!isSeeking) return;
  previewSeekRatio(getSeekRatio(e.clientX));
});

musicSeekTrack.addEventListener('pointerup', async (e) => {
  if (!isSeeking) return;
  isSeeking = false;
  try {
    musicSeekTrack.releasePointerCapture(e.pointerId);
  } catch {
    // Ignore if capture already released
  }
  const dur = Number(lastState?.media?.duration_sec) || 0;
  if (dur <= 0) return;
  const ratio = getSeekRatio(e.clientX);
  previewSeekRatio(ratio);
  await fetch(`${API_BASE}/api/media/seek`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ position_sec: ratio * dur }),
  });
});

musicSeekTrack.addEventListener('pointercancel', () => {
  isSeeking = false;
});

async function sendMediaAction(action) {
  await fetch(`${API_BASE}/api/media/control`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action }),
  });
}

document.querySelectorAll('[data-sys-action]').forEach((btn) => {
  btn.addEventListener('click', async () => {
    const action = btn.dataset.sysAction;
    if (!action) return;
    const labels = {
      screenshot: 'Snipping Tool dibuka.',
      sound_settings: 'Pengaturan suara dibuka.',
      display_settings: 'Pengaturan layar dibuka.',
      lock: 'Mengunci layar Windows...',
    };
    const res = await fetch(`${API_BASE}/api/system/action`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action }),
    });
    const out = await res.json();
    if (out.ok) {
      setCaptionOverride(labels[action] || 'Aksi dijalankan.');
    }
  });
});

volumeSlider.addEventListener('mousedown', () => { isDraggingVolume = true; });
volumeSlider.addEventListener('mouseup', () => { isDraggingVolume = false; });
volumeSlider.addEventListener('change', async () => {
  isDraggingVolume = false;
  const level = Number(volumeSlider.value);
  volumeLabel.textContent = `${level}%`;
  await fetch(`${API_BASE}/api/system/volume`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ level }),
  });
});

btnMute.addEventListener('click', async () => {
  await fetch(`${API_BASE}/api/system/volume`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mute_toggle: true }),
  });
});

// ==================== PRESET TIMERS & QUICK TO-DO ====================
document.querySelectorAll('.preset-timer-btn[data-timer-sec]').forEach((btn) => {
  btn.addEventListener('click', async () => {
    const secs = Number(btn.dataset.timerSec) || 300;
    const mins = Math.round(secs / 60);
    await fetch(`${API_BASE}/api/timers`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ label: `Focus ${mins}m`, seconds: secs }),
    });
    setCaptionOverride(`Timer ${mins} menit dimulai.`);
  });
});

btnStopTimer.addEventListener('click', async () => {
  if (!activeTimerId) return;
  await fetch(`${API_BASE}/api/timers/${encodeURIComponent(activeTimerId)}`, {
    method: 'DELETE',
  });
  setCaptionOverride('Timer dihentikan.');
});

async function submitNewTodo() {
  const text = todoInput.value.trim();
  if (!text) return;
  todoInput.value = '';
  const res = await fetch(`${API_BASE}/api/todos`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  });
  if (res.ok) {
    const out = await res.json();
    if (out.items) renderTodos(out.items);
  }
}

todoAddBtn.addEventListener('click', submitNewTodo);
todoInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') submitNewTodo();
});

// ==================== JARVIS AI STREAMING CHAT & VOICE ====================
function appendChatBubble(role, text = '') {
  const bubble = document.createElement('div');
  bubble.className = `chat-msg ${role}`;

  const bodyEl = document.createElement('div');
  bodyEl.className = 'chat-body';
  bodyEl.textContent = text;
  bubble.appendChild(bodyEl);

  let footEl = null;
  let toolEl = null;
  let copyBtn = null;
  if (role === 'assistant') {
    footEl = document.createElement('div');
    footEl.className = 'chat-foot';

    toolEl = document.createElement('span');
    toolEl.className = 'chat-tool-tag';

    copyBtn = document.createElement('button');
    copyBtn.className = 'bubble-copy-btn hidden';
    copyBtn.textContent = 'Copy';
    copyBtn.addEventListener('click', () => {
      const content = bodyEl.textContent || '';
      if (!content) return;
      ipcRenderer.send('copy-text', content);
      copyBtn.textContent = 'Copied!';
      setTimeout(() => {
        copyBtn.textContent = 'Copy';
      }, 1300);
    });

    footEl.append(toolEl, copyBtn);
    bubble.appendChild(footEl);
  }

  aiResponse.appendChild(bubble);
  while (aiResponse.children.length > 24) {
    aiResponse.removeChild(aiResponse.firstChild);
  }
  aiResponse.scrollTop = aiResponse.scrollHeight;
  return { bubble, bodyEl, toolEl, copyBtn };
}

document.querySelectorAll('.chip-btn[data-prompt]').forEach((btn) => {
  btn.addEventListener('click', () => sendAIPrompt(btn.dataset.prompt));
});

document.getElementById('btn-show-mem').addEventListener('click', async () => {
  const res = await fetch(`${API_BASE}/api/memory`);
  const data = await res.json();
  const items = data.items || [];
  const text = items.length
    ? items.map((m) => `[id:${m.id}] (${m.category}) ${m.content}`).join('\n')
    : 'Belum ada memori tersimpan. Coba ketik: "ingat aku pakai laptop Lenovo LOQ".';
  const entry = appendChatBubble('assistant', text);
  if (entry.copyBtn) entry.copyBtn.classList.remove('hidden');
});

btnTtsToggle.addEventListener('click', () => {
  ttsEnabled = !ttsEnabled;
  btnTtsToggle.classList.toggle('active', ttsEnabled);
  btnTtsToggle.textContent = ttsEnabled ? 'TTS ON' : 'TTS OFF';
});

aiSendBtn.addEventListener('click', () => sendAIPrompt());
aiInput.addEventListener('keydown', (e) => {
  if (e.key === 'Enter') sendAIPrompt();
});

async function sendAIPrompt(overridePrompt = null) {
  const prompt = (overridePrompt !== null ? overridePrompt : aiInput.value).trim();
  if (!prompt) return;

  if (overridePrompt === null) aiInput.value = '';
  isThinking = true;
  setCaptionOverride('Sedang berpikir...', 5000);

  appendChatBubble('user', prompt);
  const assistantUi = appendChatBubble('assistant', 'Jarvis sedang memproses...');
  let streamedText = '';
  let finalAnswer = '';
  const toolNames = [];

  try {
    const res = await fetch(`${API_BASE}/api/ai/ask-stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt }),
    });
    if (!res.ok || !res.body) {
      throw new Error(`HTTP ${res.status}`);
    }

    const reader = res.body.getReader();
    const decoder = new TextDecoder('utf-8');
    let lineBuf = '';

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      lineBuf += decoder.decode(value, { stream: true });
      const lines = lineBuf.split('\n');
      lineBuf = lines.pop() || '';

      for (const rawLine of lines) {
        const trimmed = rawLine.trim();
        if (!trimmed) continue;
        let ev = null;
        try {
          ev = JSON.parse(trimmed);
        } catch {
          continue;
        }
        if (ev.type === 'token' && ev.text) {
          streamedText += ev.text;
          assistantUi.bodyEl.textContent = streamedText;
          aiResponse.scrollTop = aiResponse.scrollHeight;
        } else if (ev.type === 'tool' && ev.tool) {
          toolNames.push(ev.tool);
          if (assistantUi.toolEl) {
            assistantUi.toolEl.textContent = `Tools: ${toolNames.join(', ')}`;
          }
        } else if (ev.type === 'done') {
          finalAnswer = ev.answer || streamedText || 'Selesai.';
          formatMarkdownSafe(assistantUi.bodyEl, finalAnswer);
        }
      }
    }

    if (lineBuf.trim()) {
      try {
        const ev = JSON.parse(lineBuf.trim());
        if (ev.type === 'done') {
          finalAnswer = ev.answer || streamedText || 'Selesai.';
          formatMarkdownSafe(assistantUi.bodyEl, finalAnswer);
        }
      } catch {
        // Ignore trailing partial chunk
      }
    }

    if (!finalAnswer) {
      finalAnswer = streamedText || 'Selesai.';
      formatMarkdownSafe(assistantUi.bodyEl, finalAnswer);
    }
    if (assistantUi.copyBtn) assistantUi.copyBtn.classList.remove('hidden');
    aiResponse.scrollTop = aiResponse.scrollHeight;
    isThinking = false;
    setCaptionOverride('Selesai!');
    if (ttsEnabled && finalAnswer) {
      await speakResponse(finalAnswer);
    }
  } catch {
    isThinking = false;
    assistantUi.bodyEl.textContent = 'Gagal menghubungi backend Cyber Island.';
  }
}

aiMicBtn.addEventListener('click', () => {
  if (mediaRecorder && mediaRecorder.state === 'recording') {
    mediaRecorder.stop();
  } else {
    startVoiceRecording();
  }
});

async function startVoiceRecording() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    recordedChunks = [];
    mediaRecorder = new MediaRecorder(stream);

    mediaRecorder.ondataavailable = (ev) => {
      if (ev.data.size > 0) recordedChunks.push(ev.data);
    };

    mediaRecorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      aiMicBtn.classList.remove('recording');
      const blob = new Blob(recordedChunks, { type: 'audio/webm' });
      if (blob.size < 300) return;

      isThinking = true;
      aiResponse.textContent = 'Mengenali suara dengan Faster-Whisper...';
      setCaptionOverride('Mengenali suara...', 4000);

      const form = new FormData();
      form.append('file', blob, 'voice.webm');
      try {
        const res = await fetch(`${API_BASE}/api/voice/transcribe`, {
          method: 'POST',
          body: form,
        });
        const data = await res.json();
        isThinking = false;
        if (data.text) {
          aiInput.value = data.text;
          await sendAIPrompt(data.text);
        } else {
          aiResponse.textContent = 'Suara tidak terdengar jelas, silakan coba lagi.';
        }
      } catch {
        isThinking = false;
        aiResponse.textContent = 'Gagal memproses audio Faster-Whisper.';
      }
    };

    mediaRecorder.start();
    aiMicBtn.classList.add('recording');
    setCaptionOverride('Mendengarkan suara...', 6000);
  } catch {
    aiResponse.textContent = 'Akses mikrofon ditolak atau tidak tersedia.';
  }
}

function stopActiveAudio() {
  isSpeaking = false;
  pet.setAudioLevel(0);
  ttsWave.classList.add('hidden');
  if (activeAudio) {
    try {
      activeAudio.onended = null;
      activeAudio.onerror = null;
      activeAudio.pause();
    } catch {
      // Ignore audio pause errors
    }
    activeAudio = null;
  }
  if (activeAudioUrl) {
    URL.revokeObjectURL(activeAudioUrl);
    activeAudioUrl = '';
  }
  if (activeAudioCtx) {
    activeAudioCtx.close().catch(() => {});
    activeAudioCtx = null;
  }
}

async function speakResponse(text) {
  try {
    stopActiveAudio();
    const res = await fetch(`${API_BASE}/api/voice/tts`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text: text.slice(0, 320) }),
    });
    if (!res.ok) return;

    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const audio = new Audio(url);
    const ctx = new AudioContext();
    activeAudioUrl = url;
    activeAudio = audio;
    activeAudioCtx = ctx;

    const src = ctx.createMediaElementSource(audio);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 64;
    src.connect(analyser);
    analyser.connect(ctx.destination);

    const bins = new Uint8Array(analyser.frequencyBinCount);
    isSpeaking = true;
    ttsWave.classList.remove('hidden');

    const pump = () => {
      if (!isSpeaking) return;
      analyser.getByteFrequencyData(bins);
      const avg = bins.reduce((a, b) => a + b, 0) / Math.max(1, bins.length);
      pet.setAudioLevel(Math.min(1, avg / 95));
      requestAnimationFrame(pump);
    };

    audio.onended = () => {
      stopActiveAudio();
      if (Boolean((lastState?.settings || {}).tts_followup) && mode === 'open') {
        setTimeout(() => {
          if (mode === 'open' && (!mediaRecorder || mediaRecorder.state !== 'recording')) {
            startVoiceRecording();
          }
        }, 350);
      }
    };
    audio.onerror = stopActiveAudio;

    await audio.play();
    requestAnimationFrame(pump);
  } catch {
    stopActiveAudio();
  }
}

// ==================== WEBSOCKET RENDERERS ====================
function connectWS() {
  const ws = new WebSocket(WS_URL);
  ws.onmessage = (ev) => {
    try {
      updateUI(JSON.parse(ev.data));
    } catch (err) {
      console.error(err);
    }
  };
  ws.onclose = () => setTimeout(connectWS, 1500);
}

function renderApps(apps) {
  if (isDraggingWinOpacity) return;
  const sig = JSON.stringify(apps);
  if (sig === lastAppsSignature) return;
  lastAppsSignature = sig;

  appsList.replaceChildren();
  if (!apps || apps.length === 0) {
    renderEmptyState(appsList, 'Tidak ada jendela aplikasi terbuka.');
    return;
  }

  for (const app of apps) {
    const row = document.createElement('div');
    row.className = `row-card app-row-wrap ${app.pinned ? 'pinned' : ''}`;

    const top = document.createElement('div');
    top.className = 'app-row-top';

    const main = document.createElement('div');
    main.className = 'row-main';

    const title = document.createElement('div');
    title.className = 'row-title';
    title.textContent = `${app.is_active ? '● ' : ''}${app.app_name}`;

    const sub = document.createElement('div');
    sub.className = 'row-sub';
    sub.textContent = `${app.title} • ${app.ram_mb} MB`;

    main.append(title, sub);

    const btn = document.createElement('button');
    btn.className = 'mini-btn active';
    btn.textContent = 'Fokus';
    btn.onclick = () => {
      fetch(`${API_BASE}/api/apps/focus`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ hwnd: app.hwnd }),
      });
      enterBar();
    };

    top.append(main, btn);

    const extra = document.createElement('div');
    extra.className = 'app-row-extra';

    const pinBtn = document.createElement('button');
    pinBtn.className = `mini-btn ${app.pinned ? 'active' : ''}`;
    pinBtn.textContent = app.pinned ? 'Pinned' : 'Pin Top';
    pinBtn.onclick = async () => {
      const next = !Boolean(app.pinned);
      await fetch(`${API_BASE}/api/apps/pin`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ hwnd: app.hwnd, pinned: next }),
      });
      lastAppsSignature = '';
      setCaptionOverride(next ? `${app.app_name} dipin di atas.` : `Pin ${app.app_name} dilepas.`);
    };

    const opLbl = document.createElement('span');
    opLbl.textContent = `Opacity ${app.opacity || 100}%`;

    const opSlider = document.createElement('input');
    opSlider.type = 'range';
    opSlider.min = '30';
    opSlider.max = '100';
    opSlider.value = String(app.opacity || 100);
    opSlider.className = 'win-opacity-slider';
    opSlider.onmousedown = () => { isDraggingWinOpacity = true; };
    opSlider.onmouseup = () => { isDraggingWinOpacity = false; };
    opSlider.oninput = () => { opLbl.textContent = `Opacity ${opSlider.value}%`; };
    opSlider.onchange = async () => {
      isDraggingWinOpacity = false;
      await fetch(`${API_BASE}/api/apps/opacity`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ hwnd: app.hwnd, opacity: Number(opSlider.value) }),
      });
    };

    extra.append(pinBtn, opLbl, opSlider);
    row.append(top, extra);
    appsList.appendChild(row);
  }
}

function renderClipboard(clips) {
  const sig = JSON.stringify(clips);
  if (sig === lastClipSignature) return;
  lastClipSignature = sig;

  clipboardList.replaceChildren();
  if (!clips || clips.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'empty-hint';
    empty.textContent = 'Belum ada riwayat copy teks.';
    clipboardList.appendChild(empty);
    return;
  }

  for (const item of clips) {
    const row = document.createElement('div');
    row.className = `row-card ${item.is_secret ? 'clip-secret-card' : ''}`;

    const main = document.createElement('div');
    main.className = 'row-main';

    const title = document.createElement('div');
    title.className = 'row-title';
    title.textContent = `${item.pinned ? '[Pin] ' : ''}${item.preview}`;

    const sub = document.createElement('div');
    sub.className = 'row-sub';
    sub.textContent = item.is_secret
      ? `${item.time} • Dilindungi (${item.secret_label || 'Secret'})`
      : `${item.time} • ${item.length} karakter`;

    main.append(title, sub);

    const actions = document.createElement('div');
    actions.className = 'row-actions';

    const copyBtn = document.createElement('button');
    copyBtn.className = 'mini-btn';
    copyBtn.textContent = 'Copy';
    copyBtn.onclick = () => {
      ipcRenderer.send('copy-text', item.text);
      fetch(`${API_BASE}/api/clipboard/copy`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: item.id }),
      });
      setCaptionOverride('Teks disalin ulang.');
    };

    const delBtn = document.createElement('button');
    delBtn.className = 'mini-btn';
    delBtn.textContent = '×';
    delBtn.onclick = () => {
      fetch(`${API_BASE}/api/clipboard/${encodeURIComponent(item.id)}`, { method: 'DELETE' });
    };

    if (item.is_secret) {
      actions.append(copyBtn, delBtn);
    } else {
      const pinBtn = document.createElement('button');
      pinBtn.className = `mini-btn ${item.pinned ? 'active' : ''}`;
      pinBtn.textContent = 'Pin';
      pinBtn.onclick = () => {
        fetch(`${API_BASE}/api/clipboard/pin`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ id: item.id }),
        });
      };

      const aiBtn = document.createElement('button');
      aiBtn.className = 'mini-btn';
      aiBtn.textContent = 'AI';
      aiBtn.onclick = () => {
        activateTab('tab-ai');
        aiInput.value = `Jelaskan atau rangkum teks ini: ${item.text.slice(0, 220)}`;
        aiInput.focus();
      };

      actions.append(copyBtn, pinBtn, aiBtn, delBtn);
    }
    row.append(main, actions);
    clipboardList.appendChild(row);
  }
}

function renderShelf(items) {
  const sig = JSON.stringify(items);
  if (sig === lastShelfSignature) return;
  lastShelfSignature = sig;

  shelfList.replaceChildren();
  if (!items || items.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'empty-hint';
    empty.textContent = 'Shelf masih kosong.';
    shelfList.appendChild(empty);
    return;
  }

  for (const item of items) {
    const row = document.createElement('div');
    row.className = 'row-card';
    row.draggable = Boolean(item.exists);
    row.addEventListener('dragstart', (ev) => {
      ev.preventDefault();
      if (item.exists) ipcRenderer.send('start-file-drag', item.path);
    });

    const ext = document.createElement('span');
    ext.className = 'ext-pill';
    ext.textContent = item.ext;

    const main = document.createElement('div');
    main.className = 'row-main';

    const title = document.createElement('div');
    title.className = 'row-title';
    title.textContent = item.name;

    const sub = document.createElement('div');
    sub.className = 'row-sub';
    sub.textContent = `${item.size_label} • ${item.added_at}`;

    main.append(title, sub);

    const actions = document.createElement('div');
    actions.className = 'row-actions';

    const openBtn = document.createElement('button');
    openBtn.className = 'mini-btn';
    openBtn.textContent = 'Buka';
    openBtn.onclick = () => {
      fetch(`${API_BASE}/api/shelf/open`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: item.id }),
      });
      enterBar();
    };

    const revealBtn = document.createElement('button');
    revealBtn.className = 'mini-btn';
    revealBtn.textContent = 'Folder';
    revealBtn.onclick = () => {
      fetch(`${API_BASE}/api/shelf/reveal`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: item.id }),
      });
      enterBar();
    };

    const delBtn = document.createElement('button');
    delBtn.className = 'mini-btn';
    delBtn.textContent = '×';
    delBtn.onclick = () => {
      fetch(`${API_BASE}/api/shelf/${encodeURIComponent(item.id)}`, { method: 'DELETE' });
    };

    const canRag = ['PDF', 'MD', 'TXT', 'PY', 'JS', 'TS', 'JSON', 'CSV'].includes(item.ext);
    if (item.exists) {
      const smartBtn = document.createElement('button');
      smartBtn.className = 'mini-btn';
      smartBtn.textContent = 'Aksi';
      smartBtn.title = 'Smart Actions (Kompres, OCR, Whisper, QR)';
      smartBtn.onclick = () => inspectDropZone(item.path, '');
      actions.append(openBtn, revealBtn, smartBtn);
      if (canRag) {
        const ragBtn = document.createElement('button');
        ragBtn.className = 'mini-btn';
        ragBtn.textContent = 'RAG';
        ragBtn.title = 'Indeks dokumen untuk tanya jawab AI lokal';
        ragBtn.onclick = async () => {
          setCaptionOverride(`Mengindeks ${item.name}...`, 2500);
          const r = await fetch(`${API_BASE}/api/rag/index`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path: item.path }),
          });
          const out = await r.json();
          setCaptionOverride(out.ok ? `Terindeks (${out.chunks} bagian)` : (out.error || 'Gagal indeks'));
          lastRagSig = '';
        };
        actions.appendChild(ragBtn);
      }
      actions.appendChild(delBtn);
    } else {
      actions.append(openBtn, revealBtn, delBtn);
    }
    row.append(ext, main, actions);
    shelfList.appendChild(row);
  }
}

function renderRagDocs(docs) {
  const sig = JSON.stringify(docs || []);
  if (sig === lastRagSig) return;
  lastRagSig = sig;

  ragDocsStrip.replaceChildren();
  if (!docs || docs.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'empty-hint compact';
    empty.textContent = 'Klik tombol RAG di file PDF/MD/TXT untuk indeks.';
    ragDocsStrip.appendChild(empty);
    return;
  }

  for (const doc of docs) {
    const row = document.createElement('div');
    row.className = 'culprit-row';
    const lbl = document.createElement('span');
    lbl.style.flex = '1';
    lbl.textContent = `${doc.filename} (${doc.chunks_count} bagian)`;
    const delBtn = document.createElement('button');
    delBtn.className = 'mini-btn';
    delBtn.textContent = '×';
    delBtn.onclick = async () => {
      await fetch(`${API_BASE}/api/rag/docs/${encodeURIComponent(doc.id)}`, { method: 'DELETE' });
      lastRagSig = '';
    };
    row.append(lbl, delBtn);
    ragDocsStrip.appendChild(row);
  }
}

headerTimer.addEventListener('click', async (e) => {
  e.stopPropagation();
  if (!activeTimerId) return;
  await fetch(`${API_BASE}/api/timers/${encodeURIComponent(activeTimerId)}`, {
    method: 'DELETE',
  });
  setCaptionOverride('Timer dibatalkan.');
});

ollamaBadge.addEventListener('click', async (e) => {
  e.stopPropagation();
  if (availableOllamaModels.length < 2) return;
  const current = ollamaBadge.textContent;
  const idx = availableOllamaModels.indexOf(current);
  const nextModel = availableOllamaModels[(idx + 1) % availableOllamaModels.length];
  const res = await fetch(`${API_BASE}/api/ai/model`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ model: nextModel }),
  });
  const st = await res.json();
  if (st.active_model) {
    ollamaBadge.textContent = st.active_model;
    setCaptionOverride(`Model: ${st.active_model}`);
  }
});

function renderAudioMixer(sessions) {
  if (isDraggingAppVol) return;
  const sig = JSON.stringify(sessions || []);
  if (sig === lastMixerSignature) return;
  lastMixerSignature = sig;

  appMixerList.replaceChildren();
  if (!sessions || sessions.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'empty-hint compact';
    empty.textContent = 'Belum ada aplikasi memutar audio.';
    appMixerList.appendChild(empty);
    return;
  }

  for (const s of sessions) {
    const row = document.createElement('div');
    row.className = 'mixer-row';

    const nameEl = document.createElement('span');
    nameEl.className = 'mixer-name';
    nameEl.textContent = s.app_name;
    nameEl.title = s.process;

    const muteBtn = document.createElement('button');
    muteBtn.className = `mini-btn ${s.muted ? 'active' : ''}`;
    muteBtn.textContent = s.muted ? 'Mute' : 'On';
    muteBtn.onclick = async () => {
      await fetch(`${API_BASE}/api/system/app-volume`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ process: s.process, mute_toggle: true }),
      });
      lastMixerSignature = '';
    };

    const slider = document.createElement('input');
    slider.type = 'range';
    slider.min = '0';
    slider.max = '100';
    slider.value = String(s.level);
    slider.className = 'mixer-slider';

    const valEl = document.createElement('span');
    valEl.className = 'mixer-val';
    valEl.textContent = `${s.level}%`;

    slider.addEventListener('mousedown', () => { isDraggingAppVol = true; });
    slider.addEventListener('mouseup', () => { isDraggingAppVol = false; });
    slider.addEventListener('input', () => {
      valEl.textContent = `${slider.value}%`;
    });
    slider.addEventListener('change', async () => {
      isDraggingAppVol = false;
      const lvl = Number(slider.value);
      valEl.textContent = `${lvl}%`;
      await fetch(`${API_BASE}/api/system/app-volume`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ process: s.process, level: lvl }),
      });
      lastMixerSignature = '';
    });

    row.append(nameEl, muteBtn, slider, valEl);
    appMixerList.appendChild(row);
  }
}

function renderPetProfile(profile) {
  if (!profile) return;
  const sig = JSON.stringify([profile.xp, profile.level, profile.skin, profile.accessory]);
  if (sig === lastPetProfileSig) return;
  lastPetProfileSig = sig;

  pet.setSkin(profile.skin);
  pet.setAccessory(profile.accessory);
  petLevelBadge.textContent = `Lv.${profile.level}`;
  petXpFill.style.width = `${Math.round((profile.progress || 0) * 100)}%`;

  document.querySelectorAll('[data-skin]').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.skin === profile.skin);
  });
  const unlocked = new Set(profile.unlocked_accessories || ['none', 'visor_glasses']);
  document.querySelectorAll('[data-acc]').forEach((btn) => {
    const acc = btn.dataset.acc;
    btn.classList.toggle('active', acc === profile.accessory);
    btn.classList.toggle('locked', !unlocked.has(acc));
  });
}

function renderTodos(items) {
  const sig = JSON.stringify(items || []);
  if (sig === lastTodosSignature) return;
  lastTodosSignature = sig;

  todoList.replaceChildren();
  if (!items || items.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'empty-hint';
    empty.textContent = 'Belum ada tugas hari ini.';
    todoList.appendChild(empty);
    return;
  }

  for (const item of items) {
    const row = document.createElement('div');
    row.className = `row-card todo-row ${item.done ? 'done' : ''}`;

    const cb = document.createElement('input');
    cb.type = 'checkbox';
    cb.className = 'todo-check';
    cb.checked = Boolean(item.done);
    cb.onchange = async () => {
      const res = await fetch(`${API_BASE}/api/todos/${encodeURIComponent(item.id)}/toggle`, {
        method: 'POST',
      });
      if (res.ok) {
        const out = await res.json();
        if (out.items) renderTodos(out.items);
        if (out.item && out.item.done) {
          awardPetXp(10, 'todo_done');
        }
      }
    };

    const txt = document.createElement('span');
    txt.className = 'todo-text';
    txt.textContent = item.text;
    txt.title = item.text;

    const delBtn = document.createElement('button');
    delBtn.className = 'mini-btn';
    delBtn.textContent = '×';
    delBtn.onclick = async () => {
      await fetch(`${API_BASE}/api/todos/${encodeURIComponent(item.id)}`, { method: 'DELETE' });
    };

    row.append(cb, txt, delBtn);
    todoList.appendChild(row);
  }
}

function updateUI(data) {
  lastState = data;
  const sys = data.system;
  const gpu = sys.gpu || {};
  const media = data.media || {};
  const timers = data.timers || { active: [], just_finished: [] };

  // Habitat vitals
  vitalCpu.textContent = `${Math.round(sys.cpu.usage)}%`;
  vitalGpu.textContent = gpu.sleeping ? 'Sleep' : (gpu.available ? `${gpu.temp}°C` : '--');
  const downKb = sys.network.down_kbps;
  vitalNet.textContent = downKb >= 1024 ? `${(downKb / 1024).toFixed(1)}M` : `${Math.round(downKb)}K`;

  // Expanded System panel
  metricCpu.textContent = `${sys.cpu.usage}% (${sys.cpu.threads}T)`;
  metricRam.textContent = `${sys.ram.used_gb}/${sys.ram.total_gb} GB`;
  barRam.style.width = `${sys.ram.usage}%`;

  gpuLabel.textContent = gpu.name || 'NVIDIA GPU';
  if (gpu.sleeping) {
    metricGpu.textContent = 'Optimus Sleep';
    barGpu.style.width = '4%';
  } else if (gpu.available) {
    metricGpu.textContent = `${gpu.temp}°C • ${gpu.usage}% • ${gpu.mem_used_mb}MB`;
    barGpu.style.width = `${Math.min(100, (gpu.temp / 90) * 100)}%`;
  } else {
    metricGpu.textContent = 'Unavailable';
    barGpu.style.width = '0%';
  }

  metricNet.textContent = `↓ ${sys.network.down_kbps} | ↑ ${sys.network.up_kbps} K/s`;
  metricNetTotal.textContent = `Total ↓ ${sys.network.total_down_mb} MB`;

  if (mode === 'open') {
    window.drawSparkline(sparkCpu, sys.cpu.history || [], '#38bdf8', 100);
    window.drawSparkline(sparkNet, sys.network.down_history || [], '#22d3ee', null);
  }

  // Volume
  if (data.volume && data.volume.ok && !isDraggingVolume) {
    volumeSlider.value = data.volume.level;
    volumeLabel.textContent = `${data.volume.level}%`;
    volIconOn.classList.toggle('hidden', Boolean(data.volume.muted));
    volIconOff.classList.toggle('hidden', !Boolean(data.volume.muted));
  }

  // Timers
  const hasTimer = timers.active && timers.active.length > 0;
  btnStopTimer.classList.toggle('hidden', !hasTimer);
  if (hasTimer) {
    activeTimerId = timers.active[0].id;
    headerTimer.classList.remove('hidden');
    headerTimerText.textContent = formatSec(timers.active[0].remaining_sec);
  } else {
    activeTimerId = '';
    headerTimer.classList.add('hidden');
  }
  if (timers.just_finished && timers.just_finished.length > 0) {
    const done = timers.just_finished[0];
    pet.triggerHappy();
    setCaptionOverride(`Timer "${done.label}" selesai! (+25 XP)`, 4500);
    enterPeek(`Timer Selesai: ${done.label}`, 'Waktu fokus berakhir', '', 4200);
  }

  // Cover art URL (zero base64 WebSocket bloat)
  const coverUrl = media.has_cover
    ? `${API_BASE}/api/media/cover?v=${encodeURIComponent(media.cover_version || '1')}`
    : '';

  // Auto-peek on track change (or sparkle inside open view)
  const trackSig = media.active ? `${media.title}::${media.artist}` : '';
  if (lastTrackSignature !== null && trackSig && trackSig !== lastTrackSignature && media.is_playing) {
    if (mode === 'open') {
      pet.triggerTrackSparkle();
      setCaptionOverride(`Lagu baru! ♪ ${media.title.slice(0, 22)}`, 2600);
    } else {
      enterPeek(media.title, media.artist, coverUrl, 3600);
    }
  }
  lastTrackSignature = trackSig;

  // Music panel & mini lyric controls
  const isPlaying = Boolean(media.active && media.is_playing);
  iconPlay.classList.toggle('hidden', isPlaying);
  iconPause.classList.toggle('hidden', !isPlaying);
  miniIconPlay.classList.toggle('hidden', isPlaying);
  miniIconPause.classList.toggle('hidden', !isPlaying);

  if (media.active) {
    expandedTitle.textContent = media.title;
    expandedArtist.textContent = media.album ? `${media.artist} • ${media.album}` : media.artist;
    if (coverUrl) {
      if (lastCoverVersion !== media.cover_version) {
        lastCoverVersion = media.cover_version;
        expandedCover.src = coverUrl;
      } else if (
        expandedCover.complete &&
        expandedCover.naturalWidth > 0 &&
        lastExtractedCover !== (media.cover_version || '1')
      ) {
        lastExtractedCover = media.cover_version || '1';
        const accent = extractDominantColor(expandedCover);
        if (accent) applyAlbumTheme(accent);
      } else if (currentAlbumAccent) {
        applyAlbumTheme(currentAlbumAccent);
      }
      expandedCover.classList.remove('hidden');
      expandedCoverFallback.classList.add('hidden');
    } else {
      lastCoverVersion = '';
      expandedCover.classList.add('hidden');
      expandedCoverFallback.classList.remove('hidden');
      resetAlbumTheme();
    }

    if (!isSeeking) {
      musicPos.textContent = formatSec(media.position_sec);
      musicDur.textContent = formatSec(media.duration_sec);
      const pct = media.duration_sec > 0 ? (media.position_sec / media.duration_sec) * 100 : 0;
      const clampedPct = Math.min(100, Math.max(0, pct));
      musicProgressFill.style.width = `${clampedPct}%`;
      musicSeekThumb.style.left = `${clampedPct}%`;
    }

    const isVideo = media.media_kind === 'video';
    lyricsSyncBadge.textContent = isVideo
      ? 'Video'
      : media.has_synced_lyrics
        ? 'Synced LRC'
        : 'Music';
    lyricsSyncBadge.classList.toggle('video', isVideo);
    lyricPrev.textContent = media.prev_lyric || '';
    lyricCurr.textContent = media.current_lyric || `♪ ${media.title} ♪`;
    lyricCurr.classList.toggle('karaoke', Boolean(!isVideo && media.is_singing_line && media.has_synced_lyrics));
    const romaji = (!isVideo && media.current_lyric_romaji) ? media.current_lyric_romaji : '';
    lyricRomaji.textContent = romaji;
    lyricRomaji.classList.toggle('hidden', !romaji);
    lyricNext.textContent = media.next_lyric || '';
    miniLyricText.textContent = media.current_lyric || `♪ ${media.title} ♪`;
    if (!media.is_singing_line || isVideo) {
      miniLyricText.style.setProperty('--karaoke-pct', '100%');
    }

    const sessions = Array.isArray(media.sessions) ? media.sessions : [];
    const sessSig = JSON.stringify(sessions.map((s) => [s.app_id, s.is_playing]));
    if (sessSig !== lastSessionsSig) {
      lastSessionsSig = sessSig;
      mediaSessionSelect.replaceChildren();
      const autoOpt = document.createElement('option');
      autoOpt.value = '';
      autoOpt.textContent = 'Auto Media';
      mediaSessionSelect.appendChild(autoOpt);
      for (const s of sessions) {
        const opt = document.createElement('option');
        opt.value = s.app_id;
        opt.textContent = `${s.is_playing ? '▶ ' : ''}${s.label}`;
        mediaSessionSelect.appendChild(opt);
      }
      mediaSessionSelect.value = (data.settings || {}).preferred_media_app || '';
      mediaSessionSelect.classList.toggle('hidden', sessions.length < 2);
    }
  } else {
    lastCoverVersion = '';
    expandedCover.classList.add('hidden');
    expandedCoverFallback.classList.remove('hidden');
    resetAlbumTheme();
    expandedTitle.textContent = 'Tidak ada lagu aktif';
    expandedArtist.textContent = 'Putar musik di Spotify atau browser';
    if (!isSeeking) {
      musicPos.textContent = '0:00';
      musicDur.textContent = '0:00';
      musicProgressFill.style.width = '0%';
      musicSeekThumb.style.left = '0%';
    }
    lyricsSyncBadge.textContent = 'Lyrics';
    lyricsSyncBadge.classList.remove('video');
    lyricPrev.textContent = '';
    lyricCurr.classList.remove('karaoke');
    lyricCurr.textContent = media.current_lyric || 'Menunggu nada berikutnya...';
    lyricRomaji.textContent = '';
    lyricRomaji.classList.add('hidden');
    lyricNext.textContent = '';
    mediaSessionSelect.classList.add('hidden');
    miniLyricText.textContent = 'Menunggu lirik...';
    miniLyricText.style.setProperty('--karaoke-pct', '100%');
  }

  // Auto toggle Mini Lyric Bar when closed with synced music lyrics playing
  const hasMiniLyric = Boolean(
    miniLyricEnabled &&
      media.active &&
      media.is_playing &&
      media.media_kind === 'music' &&
      media.has_synced_lyrics,
  );
  if (mode === 'bar' && hasMiniLyric) {
    enterLyricBar();
  } else if (mode === 'lyric' && !hasMiniLyric) {
    enterBar();
  } else if (shouldRunKaraokeLoop()) {
    ensureKaraokeLoop();
  }

  if (data.memory_stats) {
    memCount.textContent = String(data.memory_stats.memories || 0);
  }

  if (data.ollama) {
    availableOllamaModels = data.ollama.models || [];
    ollamaBadge.classList.remove('ready', 'empty', 'offline');
    if (data.ollama.online && data.ollama.active_model) {
      ollamaBadge.classList.add('ready');
      ollamaBadge.textContent = data.ollama.active_model;
      ollamaBadge.title = `Terpasang: ${availableOllamaModels.join(', ')} (klik untuk ganti)`;
    } else if (data.ollama.online) {
      ollamaBadge.classList.add('empty');
      ollamaBadge.textContent = 'No Model';
      ollamaBadge.title = 'Ollama aktif, jalankan: ollama pull qwen3:4b';
    } else {
      ollamaBadge.classList.add('offline');
      ollamaBadge.textContent = 'Offline';
      ollamaBadge.title = 'Ollama belum aktif di 127.0.0.1:11434';
    }
  }

  const audioPeak = Number(data.audio_peak) || 0;
  const lineDurationSec = Math.max(
    1.2,
    (Number(media.lyric_end_sec) || 0) - (Number(media.lyric_start_sec) || 0),
  );
  if (media.is_singing_line && media.current_lyric && media.current_lyric !== lastVocalLyric) {
    lastVocalLyric = media.current_lyric;
    pet.onNewLyricLine();
  } else if (!media.is_singing_line) {
    lastVocalLyric = '';
  }
  pet.setSingingData({
    text: media.current_lyric || '',
    progress: Number(media.lyric_progress) || 0,
    durationSec: lineDurationSec,
    isSingingLine: Boolean(media.is_singing_line),
    audioPeak,
  });
  if (data.audio_fft && data.audio_fft.bands) {
    pet.setSpectrum(data.audio_fft.bands);
  }
  pet.setPetFlags({
    lowBattery: Boolean(data.battery && data.battery.available && !data.battery.plugged && data.battery.percent <= 20),
    typingActive: document.activeElement === aiInput || document.activeElement === todoInput,
  });

  // Handle glow & internal pet state
  const isHot = (!gpu.sleeping && gpu.temp >= 74) || sys.cpu.usage >= 85;
  handleGlow.classList.toggle('state-hot', isHot);
  handleGlow.classList.toggle('state-timer', !isHot && hasTimer);
  handleGlow.classList.toggle('state-music', !isHot && !hasTimer && Boolean(media.active && media.is_playing));

  let petState = 'idle';
  let moodLabel = 'Chilling';
  let defaultCap = 'Semua sistem aman terkendali.';

  if (isSpeaking) {
    petState = 'speaking';
    moodLabel = 'Speaking';
    defaultCap = 'Menjawab dengan suara...';
  } else if (isThinking) {
    petState = 'thinking';
    moodLabel = 'Thinking';
    defaultCap = 'Memproses permintaanmu...';
  } else if (isHot) {
    petState = 'hot';
    moodLabel = 'Warm';
    defaultCap = `Suhu naik (${gpu.temp}°C), jaga airflow ya.`;
  } else if (media.active && media.is_playing) {
    if (media.media_kind === 'video') {
      petState = 'watching';
      moodLabel = 'Watching';
      defaultCap = `Menonton ${media.title.slice(0, 26)}`;
    } else if (media.is_singing_line || (media.has_plain_lyrics && audioPeak > 0.08)) {
      petState = 'singing';
      moodLabel = 'Singing ♪';
      defaultCap = media.is_singing_line && media.current_lyric
        ? `♪ ${media.current_lyric.slice(0, 34)}`
        : `Bernyanyi: ${media.title.slice(0, 24)}`;
    } else {
      petState = 'music';
      moodLabel = 'Vibing';
      defaultCap = `Menikmati ${media.title.slice(0, 26)}`;
    }
  } else if (mode !== 'open' && performance.now() - idleSinceMs > 45000 && sys.cpu.usage < 15) {
    petState = 'sleep';
    moodLabel = 'Sleeping';
    defaultCap = 'Istirahat sebentar...';
  }

  if (gpu.usage >= 75 && !isHot && petState === 'idle') {
    defaultCap = 'GPU lagi kerja keras, fokus mode!';
  }

  pet.setState(petState);
  if (habitatCard) habitatCard.dataset.mood = petState;
  petMood.textContent = moodLabel;
  petMood.classList.toggle('singing', petState === 'singing');
  petMood.classList.toggle('watching', petState === 'watching');
  if (performance.now() > captionOverrideUntil) {
    petCaption.textContent = defaultCap;
  }

  if (musicEqBars.length === 16) {
    const bands = (data.audio_fft && data.audio_fft.bands) || [];
    for (let i = 0; i < 16; i += 1) {
      const v = Math.max(0.08, Math.min(1, Number(bands[i] || 0)));
      musicEqBars[i].style.height = `${Math.round(v * 12)}px`;
    }
  }

  renderApps(data.recent_apps);
  renderClipboard(data.clipboard);
  renderShelf(data.shelf);
  renderRagDocs(data.rag_docs);
  renderAudioMixer(data.audio_sessions);
  renderPetProfile(data.pet_profile);
  renderTodos(data.todos);
  renderSettings(data.settings);
  renderDisks(data.disks);
  renderUsbDrives(data.usb_drives);
  renderCulprits(data.top_culprits);
  renderTotp(data.totp_codes);
  renderContextHud(data.context_hud);
  renderWorkspaceLayouts(data.workspace_layouts);
  renderFocusStats(data.focus_stats);
  renderBridgeInfo(data.bridge_info);
  renderAutomations(data.automations);
  renderPlugins(data.plugins);
  refreshAudioDevicesOnce();

  // Privacy dots, presentation shield, ambient idle pill & fullscreen auto-hide
  const priv = data.privacy || {};
  handlePrivacyMic.classList.toggle('hidden', !priv.mic_active);
  handlePrivacyCam.classList.toggle('hidden', !priv.cam_active);
  const presMode = Boolean((data.settings || {}).presentation_mode);
  handleShieldDot.classList.toggle('hidden', !presMode);
  btnPresMode.classList.toggle('active', presMode);

  const ambMode = (data.settings || {}).ambient_idle_mode || 'clock';
  const showAmbient = mode === 'bar' && ambMode !== 'off' && !presMode;
  if (showAmbient) {
    const nowTime = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    const wLabel = ambMode === 'weather' && data.weather && data.weather.label ? ` • ${data.weather.label}` : '';
    handleAmbient.textContent = `${nowTime}${wLabel}`;
    handleAmbient.classList.remove('hidden');
    handlePill.classList.add('ambient-active');
  } else {
    handleAmbient.classList.add('hidden');
    handlePill.classList.remove('ambient-active');
  }

  if (handleAmbientProgress) {
    if (hasTimer && activeTimers[0]?.total_seconds > 0) {
      const pct = Math.max(0, Math.min(100, (1 - activeTimers[0].remaining_seconds / activeTimers[0].total_seconds) * 100));
      handleAmbientProgress.style.width = `${pct.toFixed(1)}%`;
      handleAmbientProgress.classList.remove('hidden');
    } else {
      handleAmbientProgress.classList.add('hidden');
    }
  }

  const fsHide = Boolean((data.settings || {}).fullscreen_autohide && data.fullscreen && mode !== 'open');
  shell.classList.toggle('fs-hidden', fsHide);
  if (!fsHide) shell.classList.remove('fs-reveal');

  if (data.volume && data.volume.ok) lastVolLevel = Number(data.volume.level) || 50;
  if (data.brightness && data.brightness.available && !isDraggingBright) {
    lastBright = Number(data.brightness.level) || 80;
    brightSlider.value = String(lastBright);
    brightLabel.textContent = `${lastBright}%`;
  }

  if (data.power_plans && Array.isArray(data.power_plans.plans)) {
    const act = data.power_plans.plans.find((p) => p.active);
    const activeName = act ? act.name.toLowerCase() : '';
    document.querySelectorAll('[data-power-plan]').forEach((btn) => {
      const k = btn.dataset.powerPlan;
      const hit =
        (k === 'quiet' && (activeName.includes('saver') || activeName.includes('quiet') || activeName.includes('hemat'))) ||
        (k === 'balanced' && (activeName.includes('balanced') || activeName.includes('seimbang'))) ||
        (k === 'performance' && (activeName.includes('high') || activeName.includes('performance') || activeName.includes('kinerja')));
      btn.classList.toggle('active', hit);
    });
  }

  if (data.self_stats) {
    setDiagStats.textContent = `Self: ${data.self_stats.ram_mb} MB • CPU ${data.self_stats.cpu_percent}% • Up ${data.self_stats.uptime_sec}s`;
  }

  if (Array.isArray(data.hw_events) && data.hw_events.length > 0 && !presMode) {
    const ev = data.hw_events[0];
    if (mode === 'open') {
      setCaptionOverride(ev.title, 3600);
    } else {
      enterPeek(ev.title, ev.sub || '', '', 3800);
    }
  }
}

function renderSettings(cfg) {
  if (!cfg) return;
  const sig = JSON.stringify(cfg);
  if (sig === lastSettingsSig) return;
  lastSettingsSig = sig;
  if (cfg.language && cfg.language !== currentLang) {
    applyLanguage(cfg.language);
  }
  setLang.value = cfg.language || 'id';
  if (setMonitor.options.length > 0) {
    setMonitor.value = String(cfg.monitor_index || 0);
  }
  setAmbient.value = cfg.ambient_idle_mode || 'clock';
  setAutohide.checked = Boolean(cfg.fullscreen_autohide);
  setPres.checked = Boolean(cfg.presentation_mode);
  setTtsEngine.value = cfg.tts_engine || 'edge';
  setFollowup.checked = Boolean(cfg.tts_followup);
  setWakeword.checked = Boolean(cfg.wake_word_enabled);
  setRoaming.checked = Boolean(cfg.roaming_enabled);
  if (setWeatherCity && document.activeElement !== setWeatherCity) {
    setWeatherCity.value = cfg.weather_city || 'Jakarta';
  }
  if (lastRoamingFlag !== Boolean(cfg.roaming_enabled)) {
    lastRoamingFlag = Boolean(cfg.roaming_enabled);
    ipcRenderer.send('set-roaming', lastRoamingFlag);
  }
  aiPersonaSelect.value = cfg.persona || 'casual';
  currentLyricOffset = Number(cfg.lyric_offset_sec) || 0;
  lyricOffsetVal.textContent = `${currentLyricOffset >= 0 ? '+' : ''}${currentLyricOffset.toFixed(1)}s`;
  currentKindOverride = cfg.media_kind_override || 'auto';
  btnMediaKind.textContent = `Mode: ${currentKindOverride === 'music' ? 'Music' : currentKindOverride === 'video' ? 'Video' : 'Auto'}`;
  document.querySelectorAll('[data-audio-profile]').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.audioProfile === (cfg.audio_profile || 'flat'));
  });
  btnMicGate.classList.toggle('active', Boolean(cfg.mic_noise_gate));
  miniLyricEnabled = cfg.mini_lyric_enabled !== false;
  btnMiniLyric.classList.toggle('active', miniLyricEnabled);
}

function renderDisks(disks) {
  const sig = JSON.stringify(disks || []);
  if (sig === lastDiskSig) return;
  lastDiskSig = sig;
  disksStrip.replaceChildren();
  for (const d of disks || []) {
    const row = document.createElement('div');
    row.className = 'disk-row';
    const lbl = document.createElement('span');
    lbl.textContent = `${d.drive}:`;
    lbl.style.fontWeight = '700';
    const bar = document.createElement('div');
    bar.className = 'disk-bar';
    const fill = document.createElement('div');
    fill.className = `disk-fill ${d.low_warning ? 'warn' : ''}`;
    fill.style.width = `${Math.min(100, d.used_pct)}%`;
    bar.appendChild(fill);
    const val = document.createElement('span');
    val.className = 'time-label';
    val.textContent = `${d.free_gb} GB bebas`;
    row.append(lbl, bar, val);
    disksStrip.appendChild(row);
  }
}

function renderUsbDrives(drives) {
  const sig = JSON.stringify(drives || []);
  if (sig === lastUsbSig) return;
  lastUsbSig = sig;
  usbStrip.replaceChildren();
  for (const u of drives || []) {
    const row = document.createElement('div');
    row.className = 'culprit-row';
    const txt = document.createElement('span');
    txt.textContent = `USB ${u.drive}: (${u.free_gb}/${u.total_gb} GB)`;
    txt.style.flex = '1';
    const ejectBtn = document.createElement('button');
    ejectBtn.className = 'mini-btn';
    ejectBtn.textContent = 'Eject';
    ejectBtn.onclick = async () => {
      const r = await fetch(`${API_BASE}/api/hardware/usb/eject`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ drive: u.drive }),
      });
      const out = await r.json();
      setCaptionOverride(out.ok ? `USB ${u.drive}: aman dicabut.` : 'Gagal eject USB.');
      lastUsbSig = '';
    };
    row.append(txt, ejectBtn);
    usbStrip.appendChild(row);
  }
}

function renderCulprits(items) {
  const sig = JSON.stringify(items || []);
  if (sig === lastCulpritSig) return;
  lastCulpritSig = sig;
  culpritsList.replaceChildren();
  for (const p of items || []) {
    const row = document.createElement('div');
    row.className = 'culprit-row';
    const nameEl = document.createElement('span');
    nameEl.style.flex = '1';
    nameEl.textContent = `${p.name} • ${p.cpu}% CPU • ${p.ram_mb} MB`;
    const killBtn = document.createElement('button');
    killBtn.className = 'mini-btn';
    killBtn.textContent = 'Kill';
    killBtn.onclick = async () => {
      const r = await fetch(`${API_BASE}/api/hardware/kill-process`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ pid: p.pid }),
      });
      const out = await r.json();
      setCaptionOverride(out.ok ? `${p.name} dihentikan.` : (out.error || 'Gagal menghentikan.'));
      lastCulpritSig = '';
    };
    row.append(nameEl, killBtn);
    culpritsList.appendChild(row);
  }
}

function renderTotp(codes) {
  const sig = JSON.stringify(codes || []);
  if (sig === lastTotpSig) return;
  lastTotpSig = sig;
  totpList.replaceChildren();
  if (!codes || codes.length === 0) {
    const empty = document.createElement('div');
    empty.className = 'empty-hint compact';
    empty.textContent = 'Belum ada akun 2FA tersimpan.';
    totpList.appendChild(empty);
    return;
  }
  for (const item of codes) {
    const row = document.createElement('div');
    row.className = 'totp-row';
    const lbl = document.createElement('span');
    lbl.textContent = item.label;
    const code = document.createElement('span');
    code.className = 'totp-code';
    code.textContent = `${item.code} (${item.remaining_sec}s)`;
    const copyBtn = document.createElement('button');
    copyBtn.className = 'mini-btn';
    copyBtn.textContent = 'Copy';
    copyBtn.onclick = () => {
      ipcRenderer.send('copy-text', item.code);
      setCaptionOverride(`2FA ${item.label} disalin.`);
    };
    const delBtn = document.createElement('button');
    delBtn.className = 'mini-btn';
    delBtn.textContent = '×';
    delBtn.onclick = async () => {
      await fetch(`${API_BASE}/api/security/totp/${encodeURIComponent(item.id)}`, { method: 'DELETE' });
      lastTotpSig = '';
    };
    row.append(lbl, code, copyBtn, delBtn);
    totpList.appendChild(row);
  }
}

async function refreshAudioDevicesOnce() {
  const now = performance.now();
  if (now - lastAudioDevRefreshAt < 12000) return;
  lastAudioDevRefreshAt = now;
  try {
    const res = await fetch(`${API_BASE}/api/hardware/audio-devices`);
    if (!res.ok) return;
    const data = await res.json();
    const devs = data.devices || [];
    audioDeviceSelect.replaceChildren();
    for (const d of devs) {
      const opt = document.createElement('option');
      opt.value = d.id;
      opt.textContent = d.name;
      if (d.is_default) opt.selected = true;
      audioDeviceSelect.appendChild(opt);
    }
  } catch {
    // Ignore audio device listing error
  }
}

btnSettings.addEventListener('click', (e) => {
  e.stopPropagation();
  settingsDrawer.classList.toggle('hidden');
});
btnCloseSettings.addEventListener('click', () => settingsDrawer.classList.add('hidden'));
btnPresMode.addEventListener('click', async () => {
  const nextVal = !Boolean((lastState?.settings || {}).presentation_mode);
  await saveSettingsPatch({ presentation_mode: nextVal });
  setCaptionOverride(nextVal ? 'Mode Presentasi aktif.' : 'Mode Presentasi nonaktif.');
});
setLang.addEventListener('change', () => saveSettingsPatch({ language: setLang.value }));
setMonitor.addEventListener('change', () => {
  const idx = Number(setMonitor.value) || 0;
  ipcRenderer.send('set-monitor', idx);
  saveSettingsPatch({ monitor_index: idx });
});
setAmbient.addEventListener('change', () => saveSettingsPatch({ ambient_idle_mode: setAmbient.value }));
setAutohide.addEventListener('change', () => saveSettingsPatch({ fullscreen_autohide: setAutohide.checked }));
setPres.addEventListener('change', () => saveSettingsPatch({ presentation_mode: setPres.checked }));

btnExportDiag.addEventListener('click', async () => {
  const r = await fetch(`${API_BASE}/api/diagnostics`);
  const out = await r.json();
  setCaptionOverride(out.ok ? 'Diagnostik diekspor ke data/.' : 'Gagal ekspor.');
});

brightSlider.addEventListener('mousedown', () => { isDraggingBright = true; });
brightSlider.addEventListener('mouseup', () => { isDraggingBright = false; });
brightSlider.addEventListener('input', () => { brightLabel.textContent = `${brightSlider.value}%`; });
brightSlider.addEventListener('change', async () => {
  isDraggingBright = false;
  lastBright = Number(brightSlider.value) || 80;
  await fetch(`${API_BASE}/api/hardware/brightness`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ level: lastBright }),
  });
});

document.querySelectorAll('[data-power-plan]').forEach((btn) => {
  btn.addEventListener('click', async () => {
    const plan = btn.dataset.powerPlan;
    await fetch(`${API_BASE}/api/hardware/power-plan`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ plan }),
    });
    setCaptionOverride(`Power plan: ${plan}`);
  });
});

audioDeviceSelect.addEventListener('change', async () => {
  await fetch(`${API_BASE}/api/hardware/audio-device`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ device_id: audioDeviceSelect.value }),
  });
  setCaptionOverride('Output audio diganti.');
});

btnCleanTemp.addEventListener('click', async () => {
  const r = await fetch(`${API_BASE}/api/hardware/clean-temp`, { method: 'POST' });
  const out = await r.json();
  lastDiskSig = '';
  setCaptionOverride(`%TEMP% dibersihkan (${out.freed_mb || 0} MB).`);
});

btnLoadStartup.addEventListener('click', async () => {
  const hidden = startupList.classList.toggle('hidden');
  if (hidden) return;
  const r = await fetch(`${API_BASE}/api/hardware/startup`);
  const data = await r.json();
  startupList.replaceChildren();
  for (const item of data.items || []) {
    const row = document.createElement('div');
    row.className = 'culprit-row';
    const lbl = document.createElement('span');
    lbl.style.flex = '1';
    lbl.textContent = item.name;
    const btn = document.createElement('button');
    btn.className = `mini-btn ${item.enabled ? 'active' : ''}`;
    btn.textContent = item.enabled ? 'Aktif' : 'Nonaktif';
    btn.onclick = async () => {
      const next = !item.enabled;
      const tr = await fetch(`${API_BASE}/api/hardware/startup/toggle`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: item.name, enabled: next }),
      });
      const res = await tr.json();
      if (res.ok) {
        item.enabled = next;
        btn.classList.toggle('active', next);
        btn.textContent = next ? 'Aktif' : 'Nonaktif';
      }
    };
    row.append(lbl, btn);
    startupList.appendChild(row);
  }
});

btnAddTotp.addEventListener('click', async () => {
  const label = totpLabel.value.trim();
  const secret = totpSecret.value.trim();
  if (!label || !secret) return;
  const r = await fetch(`${API_BASE}/api/security/totp`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ label, secret }),
  });
  if (r.ok) {
    totpLabel.value = '';
    totpSecret.value = '';
    const out = await r.json();
    renderTotp(out.items || []);
  } else {
    setCaptionOverride('Secret Base32 2FA tidak valid.');
  }
});

ipcRenderer.invoke('get-displays').then((displays) => {
  setMonitor.replaceChildren();
  for (const d of displays || []) {
    const opt = document.createElement('option');
    opt.value = String(d.index);
    opt.textContent = `${d.label} (${d.width}x${d.height})`;
    setMonitor.appendChild(opt);
  }
}).catch(() => {});

ipcRenderer.on('backend-restarted', () => {
  setCaptionOverride('Watchdog memulihkan backend otomatis.', 3500);
});

// Fase 3 & 4 Controls
mediaSessionSelect.addEventListener('change', () => {
  saveSettingsPatch({ preferred_media_app: mediaSessionSelect.value });
});
btnOffsetMinus.addEventListener('click', () => {
  const next = Math.max(-5.0, Math.round((currentLyricOffset - 0.5) * 10) / 10);
  saveSettingsPatch({ lyric_offset_sec: next });
});
btnOffsetPlus.addEventListener('click', () => {
  const next = Math.min(5.0, Math.round((currentLyricOffset + 0.5) * 10) / 10);
  saveSettingsPatch({ lyric_offset_sec: next });
});
btnMediaKind.addEventListener('click', () => {
  const next = currentKindOverride === 'auto' ? 'music' : currentKindOverride === 'music' ? 'video' : 'auto';
  saveSettingsPatch({ media_kind_override: next });
});

document.querySelectorAll('[data-audio-profile]').forEach((btn) => {
  btn.addEventListener('click', () => {
    saveSettingsPatch({ audio_profile: btn.dataset.audioProfile });
    setCaptionOverride(`Profil audio: ${btn.dataset.audioProfile}`);
  });
});
btnMicGate.addEventListener('click', () => {
  const next = !Boolean((lastState?.settings || {}).mic_noise_gate);
  saveSettingsPatch({ mic_noise_gate: next });
  setCaptionOverride(next ? 'Mic Noise Gate aktif.' : 'Mic Noise Gate nonaktif.');
});

aiPersonaSelect.addEventListener('change', () => {
  saveSettingsPatch({ persona: aiPersonaSelect.value });
  setCaptionOverride(`Persona: ${aiPersonaSelect.value}`);
});
setTtsEngine.addEventListener('change', () => saveSettingsPatch({ tts_engine: setTtsEngine.value }));
setFollowup.addEventListener('change', () => saveSettingsPatch({ tts_followup: setFollowup.checked }));
setWakeword.addEventListener('change', () => saveSettingsPatch({ wake_word_enabled: setWakeword.checked }));
setRoaming.addEventListener('change', () => saveSettingsPatch({ roaming_enabled: setRoaming.checked }));
if (setWeatherCity) {
  setWeatherCity.addEventListener('change', () => {
    const city = setWeatherCity.value.trim();
    if (city) saveSettingsPatch({ weather_city: city });
  });
}

document.querySelectorAll('[data-sys-sub]').forEach((btn) => {
  btn.addEventListener('click', () => {
    const target = btn.dataset.sysSub;
    document.querySelectorAll('[data-sys-sub]').forEach((b) => b.classList.toggle('active', b === btn));
    document.querySelectorAll('.sys-subview').forEach((v) => v.classList.toggle('active', v.id === target));
  });
});

if (aiQuickPrompts) {
  aiQuickPrompts.querySelectorAll('[data-quick-prompt]').forEach((btn) => {
    btn.addEventListener('click', () => sendAIPrompt(btn.dataset.quickPrompt));
  });
}

btnVisionOcr.addEventListener('click', async () => {
  setCaptionOverride('Membaca teks layar (WinRT OCR)...', 3000);
  const res = await fetch(`${API_BASE}/api/vision/ocr`, { method: 'POST' });
  const out = await res.json();
  if (out.ok && out.text) {
    const snip = out.text.slice(0, 600);
    const entry = appendChatBubble('assistant', `[OCR Layar ${out.width}x${out.height}]:\n${snip}`);
    if (entry.copyBtn) entry.copyBtn.classList.remove('hidden');
    aiInput.value = `Jelaskan atau selesaikan ini dari layar: ${out.text.slice(0, 220)}`;
    aiInput.focus();
  } else {
    appendChatBubble('assistant', out.error || 'Tidak ada teks terbaca di layar.');
  }
});

btnAiBriefing.addEventListener('click', async () => {
  const res = await fetch(`${API_BASE}/api/ai/briefing`);
  const out = await res.json();
  if (out.summary) {
    const entry = appendChatBubble('assistant', out.summary);
    if (entry.copyBtn) entry.copyBtn.classList.remove('hidden');
    if (ttsEnabled) await speakResponse(out.summary);
  }
});

// ==================== FASE 5 & 6 RENDERERS & HANDLERS ====================
function copyTextFeedback(text, msg = 'Disalin ke clipboard.') {
  if (!text) return;
  ipcRenderer.send('copy-text', String(text));
  setCaptionOverride(msg);
}

let omniDebounceTimer = null;
let omniItems = [];
let omniSelectedIdx = 0;

function updateOmniSelection() {
  const rows = omniResults.querySelectorAll('.omni-row');
  rows.forEach((r, idx) => {
    r.classList.toggle('selected', idx === omniSelectedIdx);
    if (idx === omniSelectedIdx) r.scrollIntoView({ block: 'nearest' });
  });
}

function openOmniPalette() {
  settingsDrawer.classList.add('hidden');
  omniPalette.classList.remove('hidden');
  omniSelectedIdx = 0;
  setTimeout(() => {
    omniInput.focus();
    runOmniSearch(omniInput.value);
  }, 40);
}

async function runOmniSearch(query) {
  try {
    const res = await fetch(`${API_BASE}/api/omni/search?q=${encodeURIComponent(query || '')}`);
    if (!res.ok) return;
    const data = await res.json();
    omniResults.replaceChildren();
    const items = data.results || [];
    omniItems = items;
    omniSelectedIdx = 0;
    if (items.length === 0) {
      renderEmptyState(omniResults, 'Tidak ada hasil cocok.');
      return;
    }
    items.forEach((item, idx) => {
      const row = document.createElement('div');
      row.className = `row-card omni-row ${idx === 0 ? 'selected' : ''}`;
      const main = document.createElement('div');
      main.className = 'row-main';
      const t = document.createElement('div');
      t.className = 'row-title';
      t.textContent = item.title;
      const s = document.createElement('div');
      s.className = 'row-sub';
      s.textContent = item.subtitle || item.kind;
      main.append(t, s);

      const copyBtn = document.createElement('button');
      copyBtn.className = 'mini-btn';
      copyBtn.textContent = item.kind === 'file' ? 'Copy Path' : 'Copy';
      copyBtn.onclick = () => {
        copyTextFeedback(item.copy_text || item.title, `${item.title} disalin.`);
      };
      row.append(main, copyBtn);
      row.onclick = () => {
        omniSelectedIdx = idx;
        updateOmniSelection();
      };
      omniResults.appendChild(row);
    });
  } catch {
    // Ignore transient search errors
  }
}

omniInput.addEventListener('keydown', (e) => {
  if (e.key === 'ArrowDown') {
    e.preventDefault();
    if (omniItems.length > 0) {
      omniSelectedIdx = (omniSelectedIdx + 1) % omniItems.length;
      updateOmniSelection();
    }
  } else if (e.key === 'ArrowUp') {
    e.preventDefault();
    if (omniItems.length > 0) {
      omniSelectedIdx = (omniSelectedIdx - 1 + omniItems.length) % omniItems.length;
      updateOmniSelection();
    }
  } else if (e.key === 'Enter') {
    e.preventDefault();
    const sel = omniItems[omniSelectedIdx];
    if (sel) copyTextFeedback(sel.copy_text || sel.title, `${sel.title} disalin.`);
  } else if (e.key === 'Escape') {
    omniPalette.classList.add('hidden');
  }
});

btnOmni.addEventListener('click', (e) => {
  e.stopPropagation();
  if (omniPalette.classList.contains('hidden')) openOmniPalette();
  else omniPalette.classList.add('hidden');
});
btnCloseOmni.addEventListener('click', () => omniPalette.classList.add('hidden'));
omniInput.addEventListener('input', () => {
  if (omniDebounceTimer) clearTimeout(omniDebounceTimer);
  omniDebounceTimer = setTimeout(() => runOmniSearch(omniInput.value), 120);
});
window.addEventListener('keydown', (e) => {
  if ((e.ctrlKey || e.altKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    if (mode !== 'open') enterOpen();
    openOmniPalette();
  }
});

btnEyedropper.addEventListener('click', async () => {
  setCaptionOverride('Mengambil warna piksel kursor...', 1500);
  const res = await fetch(`${API_BASE}/api/omni/eyedropper`, { method: 'POST' });
  const out = await res.json();
  if (out.ok && out.hex) {
    omniColorChip.style.background = out.hex;
    omniColorChip.classList.remove('hidden');
    copyTextFeedback(out.hex, `Warna ${out.hex} (RGB ${out.rgb.join(',')}) disalin.`);
  } else {
    setCaptionOverride(out.error || 'Gagal mengambil warna.');
  }
});

// DropZone Smart Actions
async function inspectDropZone(filePath = '', text = '') {
  try {
    const res = await fetch(`${API_BASE}/api/dropzone/inspect`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path: filePath, text }),
    });
    const out = await res.json();
    if (!out.ok || !out.actions || out.actions.length === 0) return;

    dropzoneTargetName.textContent = `SMART: ${out.name || out.category}`;
    dropzoneResult.classList.add('hidden');
    dropzoneResult.textContent = '';
    dropzoneActionBtns.replaceChildren();
    for (const act of out.actions) {
      const btn = document.createElement('button');
      btn.className = 'mini-btn active';
      btn.textContent = act.label;
      btn.onclick = async () => {
        btn.disabled = true;
        dropzoneResult.textContent = `Menjalankan ${act.label}...`;
        dropzoneResult.classList.remove('hidden');
        try {
          const er = await fetch(`${API_BASE}/api/dropzone/execute`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ action: act.id, path: filePath, text }),
          });
          const eo = await er.json();
          if (eo.ok) {
            if (eo.qr_data_uri) {
              bridgeQrImg.src = eo.qr_data_uri;
              bridgeQrImg.classList.remove('hidden');
              dropzoneResult.textContent = 'QR Code dibuat & disimpan ke Shelf.';
            } else if (eo.text) {
              copyTextFeedback(eo.text, 'Hasil teks disalin ke clipboard.');
              dropzoneResult.textContent = eo.text.slice(0, 140);
            } else if (eo.output_path) {
              dropzoneResult.textContent = `Selesai: ${eo.output_path} (ditambahkan ke Shelf)`;
            } else {
              dropzoneResult.textContent = `Selesai (${eo.chunks || ''} ${eo.action || act.id}).`;
            }
          } else {
            dropzoneResult.textContent = eo.error || 'Aksi gagal.';
          }
        } finally {
          btn.disabled = false;
        }
      };
      dropzoneActionBtns.appendChild(btn);
    }
    dropzoneActionsBar.classList.remove('hidden');
  } catch {
    // Ignore transient DropZone errors
  }
}

btnCloseDropzone.addEventListener('click', () => dropzoneActionsBar.classList.add('hidden'));
btnMakeQr.addEventListener('click', async () => {
  const txt = qrTextInput.value.trim();
  if (!txt) return;
  const r = await fetch(`${API_BASE}/api/dropzone/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ action: 'generate_qr', text: txt }),
  });
  const out = await r.json();
  if (out.ok && out.qr_data_uri) {
    bridgeQrImg.src = out.qr_data_uri;
    bridgeQrImg.classList.remove('hidden');
    qrTextInput.value = '';
    setCaptionOverride('QR Code dibuat & masuk ke Shelf.');
  }
});

// Workspace Layouts (Apps tab)
function renderWorkspaceLayouts(layouts) {
  const sig = JSON.stringify(layouts || []);
  if (sig === lastLayoutsSig) return;
  lastLayoutsSig = sig;
  layoutsStrip.replaceChildren();
  for (const lay of layouts || []) {
    const chip = document.createElement('button');
    chip.className = 'mini-btn';
    chip.textContent = `⊞ ${lay.name} (${lay.windows})`;
    chip.title = 'Klik untuk memulihkan posisi jendela';
    chip.onclick = async () => {
      const r = await fetch(`${API_BASE}/api/apps/layouts/restore`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: lay.name }),
      });
      const out = await r.json();
      setCaptionOverride(`Layout ${lay.name}: ${out.restored || 0} jendela dipulihkan.`);
    };
    const del = document.createElement('button');
    del.className = 'mini-btn';
    del.textContent = '×';
    del.onclick = async () => {
      await fetch(`${API_BASE}/api/apps/layouts/${encodeURIComponent(lay.name)}`, { method: 'DELETE' });
      lastLayoutsSig = '';
    };
    layoutsStrip.append(chip, del);
  }
}

btnSaveLayout.addEventListener('click', async () => {
  const name = layoutNameInput.value.trim();
  if (!name) return;
  const r = await fetch(`${API_BASE}/api/apps/layouts/save`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ name }),
  });
  const out = await r.json();
  if (out.ok) {
    layoutNameInput.value = '';
    lastLayoutsSig = '';
    renderWorkspaceLayouts(out.items || []);
    setCaptionOverride(`Layout "${name}" disimpan (${out.count} jendela).`);
  }
});

// LAN Cross-Device Bridge
function renderBridgeInfo(info) {
  if (!info || !info.url) return;
  if (info.url === lastBridgeUrl) return;
  lastBridgeUrl = info.url;
  bridgeUrlLabel.textContent = `${info.url}`;
}

btnBridgeQr.addEventListener('click', async () => {
  if (!bridgeQrImg.classList.contains('hidden')) {
    bridgeQrImg.classList.add('hidden');
    return;
  }
  const r = await fetch(`${API_BASE}/api/bridge/info`);
  const info = await r.json();
  if (info.qr_data_uri) {
    bridgeQrImg.src = info.qr_data_uri;
    bridgeQrImg.classList.remove('hidden');
  }
});
btnBridgeCopy.addEventListener('click', () => copyTextFeedback(lastBridgeUrl, 'URL Mobile Remote disalin.'));
btnBridgeRotate.addEventListener('click', async () => {
  const r = await fetch(`${API_BASE}/api/bridge/rotate`, { method: 'POST' });
  const info = await r.json();
  lastBridgeUrl = '';
  renderBridgeInfo(info);
  if (info.qr_data_uri && !bridgeQrImg.classList.contains('hidden')) {
    bridgeQrImg.src = info.qr_data_uri;
  }
  setCaptionOverride('Token LAN Bridge direset.');
});

// Focus Analytics & Countdowns (Tasks tab)
function renderFocusStats(stats) {
  const sig = JSON.stringify(stats || {});
  if (sig === lastFocusSig) return;
  lastFocusSig = sig;
  if (!stats) return;
  focusScoreBadge.textContent = `Skor: ${stats.focus_score ?? 100} • ${stats.total_minutes ?? 0}m`;
  focusScoreBadge.classList.toggle('active', Boolean(stats.break_due));

  focusAppsList.replaceChildren();
  for (const app of stats.top_apps || []) {
    const row = document.createElement('div');
    row.className = 'culprit-row';
    const n = document.createElement('span');
    n.style.flex = '1';
    n.textContent = `${app.app} (${app.category})`;
    const m = document.createElement('span');
    m.className = 'time-label';
    m.textContent = `${app.minutes} mnt`;
    row.append(n, m);
    focusAppsList.appendChild(row);
  }

  countdownsList.replaceChildren();
  for (const cd of stats.countdowns || []) {
    const row = document.createElement('div');
    row.className = 'culprit-row';
    const rem = Number(cd.remaining_sec || 0);
    const hrs = Math.max(0, Math.floor(rem / 3600));
    const days = Math.floor(hrs / 24);
    const lbl = document.createElement('span');
    lbl.style.flex = '1';
    lbl.textContent = `${cd.title} • ${rem <= 0 ? 'Tiba!' : days > 0 ? `${days}h ${hrs % 24}j` : `${hrs}j ${Math.floor((rem % 3600) / 60)}m`}`;
    const del = document.createElement('button');
    del.className = 'mini-btn';
    del.textContent = '×';
    del.onclick = async () => {
      await fetch(`${API_BASE}/api/focus/countdowns/${encodeURIComponent(cd.id)}`, { method: 'DELETE' });
      lastFocusSig = '';
    };
    row.append(lbl, del);
    countdownsList.appendChild(row);
  }
}

btnFocusBreakAck.addEventListener('click', async () => {
  await fetch(`${API_BASE}/api/focus/break-ack`, { method: 'POST' });
  lastFocusSig = '';
  setCaptionOverride('Timer mata 20-20-20 direset. Bagus!');
});

btnAddCd.addEventListener('click', async () => {
  const title = cdTitleInput.value.trim();
  const target = cdDateInput.value;
  if (!title || !target) return;
  const r = await fetch(`${API_BASE}/api/focus/countdowns`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ title, target_iso: target }),
  });
  const out = await r.json();
  if (out.ok) {
    cdTitleInput.value = '';
    cdDateInput.value = '';
    lastFocusSig = '';
    if (out.summary) renderFocusStats(out.summary);
  }
});

// Contextual App-Aware HUD (Fase 6)
function renderContextHud(hud) {
  const sig = JSON.stringify(hud || {});
  if (sig === lastHudSig) return;
  lastHudSig = sig;
  if (!hud || hud.mode === 'default') {
    contextHudBar.classList.add('hidden');
    return;
  }
  contextHudBadge.textContent = hud.badge || hud.mode;
  contextHudDetail.textContent = hud.detail || '';
  contextHudActions.replaceChildren();
  for (const act of hud.actions || []) {
    const btn = document.createElement('button');
    btn.className = 'mini-btn active';
    btn.textContent = act.label;
    btn.onclick = async () => {
      const r = await fetch(`${API_BASE}/api/context-hud/action`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: act.id }),
      });
      const out = await r.json();
      setCaptionOverride(out.ok ? `${act.label} dijalankan.` : (out.error || 'Aksi gagal.'));
      lastHudSig = '';
    };
    contextHudActions.appendChild(btn);
  }
  contextHudBar.classList.remove('hidden');
}

// Workflow Macros & Automations (Fase 6)
function renderAutomations(autoData) {
  const sig = JSON.stringify(autoData || {});
  if (sig === lastAutoSig) return;
  lastAutoSig = sig;
  if (!autoData) return;

  macrosStrip.replaceChildren();
  for (const mac of autoData.macros || []) {
    const btn = document.createElement('button');
    btn.className = 'mini-btn active';
    btn.textContent = `▶ ${mac.name}`;
    btn.onclick = async () => {
      const r = await fetch(`${API_BASE}/api/automations/macros/${encodeURIComponent(mac.id)}/run`, { method: 'POST' });
      const out = await r.json();
      setCaptionOverride(out.ok ? `Macro ${mac.name} dijalankan.` : 'Gagal jalankan macro.');
    };
    macrosStrip.appendChild(btn);
  }

  automationsList.replaceChildren();
  for (const rule of autoData.rules || []) {
    const row = document.createElement('div');
    row.className = 'culprit-row';
    const lbl = document.createElement('span');
    lbl.style.flex = '1';
    lbl.textContent = `${rule.name}`;
    const tog = document.createElement('button');
    tog.className = `mini-btn ${rule.enabled ? 'active' : ''}`;
    tog.textContent = rule.enabled ? 'ON' : 'OFF';
    tog.onclick = async () => {
      await fetch(`${API_BASE}/api/automations/rules/toggle`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: rule.id, enabled: !rule.enabled }),
      });
      lastAutoSig = '';
    };
    const del = document.createElement('button');
    del.className = 'mini-btn';
    del.textContent = '×';
    del.onclick = async () => {
      await fetch(`${API_BASE}/api/automations/rules/${encodeURIComponent(rule.id)}`, { method: 'DELETE' });
      lastAutoSig = '';
    };
    row.append(lbl, tog, del);
    automationsList.appendChild(row);
  }
}

btnAddRuleToggle.addEventListener('click', () => autoRuleForm.classList.toggle('hidden'));
btnSaveRule.addEventListener('click', async () => {
  const name = ruleNameInput.value.trim();
  const tval = ruleTvalInput.value.trim();
  const aval = ruleAvalInput.value.trim();
  if (!name || !tval) return;
  const r = await fetch(`${API_BASE}/api/automations/rules`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      name,
      trigger_type: ruleTriggerSelect.value,
      trigger_value: tval,
      action_type: ruleActionSelect.value,
      action_value: aval || 'quiet',
    }),
  });
  if (r.ok) {
    ruleNameInput.value = '';
    ruleTvalInput.value = '';
    ruleAvalInput.value = '';
    autoRuleForm.classList.add('hidden');
    lastAutoSig = '';
  }
});

// Modular Plugin SDK (Fase 6)
function renderPlugins(items) {
  const sig = JSON.stringify(items || []);
  if (sig === lastPluginSig) return;
  lastPluginSig = sig;
  pluginsList.replaceChildren();
  for (const plg of items || []) {
    const row = document.createElement('div');
    row.className = 'row-card';
    const main = document.createElement('div');
    main.className = 'row-main';
    const t = document.createElement('div');
    t.className = 'row-title';
    t.textContent = `${plg.name} v${plg.version}`;
    const s = document.createElement('div');
    s.className = 'row-sub';
    s.textContent = plg.enabled && plg.widget ? (plg.widget.summary || plg.description) : plg.description;
    main.append(t, s);

    const actions = document.createElement('div');
    actions.className = 'row-actions';
    if (plg.enabled && plg.widget && plg.widget.action) {
      const act = plg.widget.action;
      const runBtn = document.createElement('button');
      runBtn.className = 'mini-btn active';
      runBtn.textContent = act.label || 'Jalankan';
      runBtn.onclick = async () => {
        if (act.timer_sec) {
          await fetch(`${API_BASE}/api/timers`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ label: plg.name, seconds: act.timer_sec }),
          });
        }
        if (act.macro_id) {
          await fetch(`${API_BASE}/api/automations/macros/${encodeURIComponent(act.macro_id)}/run`, { method: 'POST' });
        }
        setCaptionOverride(`${plg.name} dijalankan.`);
      };
      actions.appendChild(runBtn);
    }
    const tog = document.createElement('button');
    tog.className = `mini-btn ${plg.enabled ? 'active' : ''}`;
    tog.textContent = plg.enabled ? 'ON' : 'OFF';
    tog.onclick = async () => {
      await fetch(`${API_BASE}/api/plugins/toggle`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: plg.id, enabled: !plg.enabled }),
      });
      lastPluginSig = '';
    };
    actions.appendChild(tog);
    row.append(main, actions);
    pluginsList.appendChild(row);
  }
}

btnReloadPlugins.addEventListener('click', async () => {
  await fetch(`${API_BASE}/api/plugins/reload`, { method: 'POST' });
  lastPluginSig = '';
  setCaptionOverride('Plugin dimuat ulang dari plugins/.');
});

connectWS();
