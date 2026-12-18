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
const btnSkinsFolder = document.getElementById('btn-skins-folder');
const btnSkinsScan = document.getElementById('btn-skins-scan');
const btnSkinSeconds = document.getElementById('btn-skin-seconds');
const skinGlobalText = document.getElementById('skin-global-text');
let lastSkinShowSeconds = false;
const skinGlobalAccent = document.getElementById('skin-global-accent');
const skinsCountLbl = document.getElementById('skins-count-lbl');
const desktopSkinsList = document.getElementById('desktop-skins-list');
const ttbStatusPill = document.getElementById('ttb-status-pill');
const btnTtbEngine = document.getElementById('btn-ttb-engine');
const btnTtbStartup = document.getElementById('btn-ttb-startup');
const ttbColor = document.getElementById('ttb-color');
const ttbAlpha = document.getElementById('ttb-alpha');
const ttbAlphaLbl = document.getElementById('ttb-alpha-lbl');
const btnTtbLine = document.getElementById('btn-ttb-line');
const ttbRulesList = document.getElementById('ttb-rules-list');
let lastTtbState = null;
const wpStatusPill = document.getElementById('wp-status-pill');
const btnWpEngine = document.getElementById('btn-wp-engine');
const btnWpStartup = document.getElementById('btn-wp-startup');
const btnWpPick = document.getElementById('btn-wp-pick');
const btnWpFolder = document.getElementById('btn-wp-folder');
const btnWpScan = document.getElementById('btn-wp-scan');
const wpSpeed = document.getElementById('wp-speed');
const wpSpeedLbl = document.getElementById('wp-speed-lbl');
const btnWpMute = document.getElementById('btn-wp-mute');
const wpVolume = document.getElementById('wp-volume');
const wpVolumeLbl = document.getElementById('wp-volume-lbl');
const wpDim = document.getElementById('wp-dim');
const wpDimLbl = document.getElementById('wp-dim-lbl');
const wpPosX = document.getElementById('wp-posx');
const wpPosY = document.getElementById('wp-posy');
const wpPosLbl = document.getElementById('wp-pos-lbl');
const btnWpPauseFull = document.getElementById('btn-wp-pause-full');
const btnWpPauseBatt = document.getElementById('btn-wp-pause-batt');
const wpCountLbl = document.getElementById('wp-count-lbl');
const wpMediaList = document.getElementById('wp-media-list');
let lastWpState = null;
const culpritsList = document.getElementById('culprits-list');
const btnLoadTray = document.getElementById('btn-load-tray');
const trayPanel = document.getElementById('tray-panel');
const traySummaryLbl = document.getElementById('tray-summary-lbl');
const btnTrayBoostAll = document.getElementById('btn-tray-boost-all');
const trayAppsList = document.getElementById('tray-apps-list');
const btnLoadStartup = document.getElementById('btn-load-startup');
const startupPanel = document.getElementById('startup-panel');
const startupSummaryLbl = document.getElementById('startup-summary-lbl');
const btnStartupAllOff = document.getElementById('btn-startup-all-off');
const btnStartupAllOn = document.getElementById('btn-startup-all-on');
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
const segTabs = document.querySelector('.seg-tabs');
const segIndicator = document.getElementById('seg-indicator');
const wsStatusDot = document.getElementById('ws-status-dot');
const drawerScrim = document.getElementById('drawer-scrim');
const musicSeekTooltip = document.getElementById('music-seek-tooltip');
const btnMusicTools = document.getElementById('btn-music-tools');
const musicToolsRow = document.getElementById('music-tools-row');
const voiceLiveHud = document.getElementById('voice-live-hud');
const voiceLevelBars = document.querySelectorAll('#voice-level-bars span');
const voiceRecTimer = document.getElementById('voice-rec-timer');
const voiceRecLabel = document.getElementById('voice-rec-label');
const btnVoiceStop = document.getElementById('btn-voice-stop');
const btnVoiceCancel = document.getElementById('btn-voice-cancel');
const setWhisperModel = document.getElementById('set-whisper-model');
const setWhisperLang = document.getElementById('set-whisper-lang');
const setMicDevice = document.getElementById('set-mic-device');
const setVoiceAutostop = document.getElementById('set-voice-autostop');
const btnPinOpen = document.getElementById('btn-pin-open');
const dropOverlay = document.getElementById('drop-overlay');
const uiTooltip = document.getElementById('ui-tooltip');
const uiToastText = document.getElementById('ui-toast-text');
const uiToastUndo = document.getElementById('ui-toast-undo');
const peekProgress = document.getElementById('peek-progress');
const handleWeatherIcon = document.getElementById('handle-weather-icon');
const coverBox = document.getElementById('cover-box');
const coverGlow = document.getElementById('cover-glow');
const musicRow = document.getElementById('music-row');
const musicIdleLaunch = document.getElementById('music-idle-launch');
const clipSearchInput = document.getElementById('clip-search-input');
const cntShelf = document.getElementById('cnt-shelf');
const cntTodo = document.getElementById('cnt-todo');
const cntPlugins = document.getElementById('cnt-plugins');
const btnTodoClearDone = document.getElementById('btn-todo-clear-done');
const focusGaugeCircle = document.getElementById('focus-gauge-circle');
const focusGaugeNum = document.getElementById('focus-gauge-num');
const focusStackedBar = document.getElementById('focus-stacked-bar');
const aiOfflineBanner = document.getElementById('ai-offline-banner');
const btnAiRetryOllama = document.getElementById('btn-ai-retry-ollama');
const btnAiClear = document.getElementById('btn-ai-clear');
const btnAiStop = document.getElementById('btn-ai-stop');
const btnChatScrollBottom = document.getElementById('btn-chat-scroll-bottom');
const btnGestureGuide = document.getElementById('btn-gesture-guide');
const gestureGuidePanel = document.getElementById('gesture-guide-panel');
const setTheme = document.getElementById('set-theme');
const setScale = document.getElementById('set-scale');
const setAccent = document.getElementById('set-accent');
const setOpacity = document.getElementById('set-opacity');
const setOpacityVal = document.getElementById('set-opacity-val');
const setUiSounds = document.getElementById('set-ui-sounds');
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
let isPinnedOpen = false;
let activeTabId = 'tab-music';
let clipSearchQuery = '';
let clipFilterMode = 'all';
let todoFilterMode = 'all';
const hiddenDeletedIds = new Set();
let activeAiAbort = null;
let uiSoundCtx = null;
let pendingUndoCommit = null;
let pendingUndoCancel = null;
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

let lastResetAccentKey = '';
function resetAlbumTheme() {
  const accentKey = (lastState?.settings || {}).default_accent || 'cyan';
  if (currentAlbumAccent === null && lastResetAccentKey === accentKey) return;
  currentAlbumAccent = null;
  lastExtractedCover = '';
  lastResetAccentKey = accentKey;
  const root = document.documentElement;
  const pal = DEFAULT_ACCENT_MAP[accentKey] || DEFAULT_ACCENT_MAP.cyan;
  root.style.setProperty('--album-accent', pal[0]);
  root.style.setProperty('--album-accent-rgb', pal[1]);
  root.style.setProperty('--album-accent-light', pal[2]);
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
function hideToast() {
  if (!uiToast) return;
  uiToast.classList.add('hidden');
  if (uiToastUndo) uiToastUndo.classList.add('hidden');
  if (pendingUndoCommit) {
    const commit = pendingUndoCommit;
    pendingUndoCommit = null;
    pendingUndoCancel = null;
    commit();
  }
}

function showToast(text, ms = 2400) {
  if (!uiToast || !text) return;
  if (pendingUndoCommit) {
    const commit = pendingUndoCommit;
    pendingUndoCommit = null;
    pendingUndoCancel = null;
    commit();
  }
  if (uiToastText) uiToastText.textContent = text;
  else uiToast.textContent = text;
  if (uiToastUndo) uiToastUndo.classList.add('hidden');
  uiToast.classList.remove('hidden');
  if (uiToastTimer) clearTimeout(uiToastTimer);
  uiToastTimer = setTimeout(hideToast, ms);
}

function showUndoToast(text, onUndo, onCommit, ms = 4000) {
  if (!uiToast || !text) return;
  if (pendingUndoCommit) {
    const prevCommit = pendingUndoCommit;
    pendingUndoCommit = null;
    prevCommit();
  }
  if (uiToastText) uiToastText.textContent = text;
  pendingUndoCancel = onUndo;
  pendingUndoCommit = onCommit;
  if (uiToastUndo) uiToastUndo.classList.remove('hidden');
  uiToast.classList.remove('hidden');
  if (uiToastTimer) clearTimeout(uiToastTimer);
  uiToastTimer = setTimeout(hideToast, ms);
}

if (uiToastUndo) {
  uiToastUndo.addEventListener('click', (e) => {
    e.stopPropagation();
    if (uiToastTimer) clearTimeout(uiToastTimer);
    const undoFn = pendingUndoCancel;
    pendingUndoCancel = null;
    pendingUndoCommit = null;
    uiToast.classList.add('hidden');
    uiToastUndo.classList.add('hidden');
    if (typeof undoFn === 'function') undoFn();
  });
}

function playUiSound(kind = 'click') {
  if (!Boolean((lastState?.settings || {}).ui_sounds)) return;
  try {
    if (!uiSoundCtx) uiSoundCtx = new AudioContext();
    if (uiSoundCtx.state === 'suspended') uiSoundCtx.resume().catch(() => {});
    const now = uiSoundCtx.currentTime;
    const osc = uiSoundCtx.createOscillator();
    const gain = uiSoundCtx.createGain();
    osc.connect(gain);
    gain.connect(uiSoundCtx.destination);
    const freqMap = {
      open: [420, 620, 0.09],
      close: [520, 320, 0.08],
      mic_on: [540, 740, 0.08],
      mic_off: [620, 440, 0.07],
      done: [520, 860, 0.11],
      click: [600, 660, 0.045],
    };
    const [f1, f2, dur] = freqMap[kind] || freqMap.click;
    osc.type = 'sine';
    osc.frequency.setValueAtTime(f1, now);
    osc.frequency.exponentialRampToValueAtTime(f2, now + dur);
    gain.gain.setValueAtTime(0.032, now);
    gain.gain.exponentialRampToValueAtTime(0.0001, now + dur);
    osc.start(now);
    osc.stop(now + dur + 0.01);
  } catch {
    // Ignore audio feedback failures
  }
}

function syncRangeFill(el) {
  if (!el || el.type !== 'range') return;
  const min = Number(el.min || 0);
  const max = Number(el.max || 100);
  const val = Number(el.value || 0);
  const pct = max > min ? ((val - min) / (max - min)) * 100 : 0;
  el.style.setProperty('--fill-pct', `${Math.max(0, Math.min(100, pct)).toFixed(1)}%`);
}

function makeAppAvatar(name) {
  const txt = String(name || '?').trim();
  let hash = 0;
  for (let i = 0; i < txt.length; i += 1) {
    hash = ((hash << 5) - hash + txt.charCodeAt(i)) | 0;
  }
  const hue = Math.abs(hash) % 360;
  const el = document.createElement('span');
  el.className = 'app-avatar';
  el.style.background = `linear-gradient(135deg, hsl(${hue}, 68%, 46%), hsl(${(hue + 28) % 360}, 72%, 34%))`;
  el.textContent = (txt[0] || '?').toUpperCase();
  return el;
}

function makeTrashSvg() {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 24 24');
  s.setAttribute('width', '12');
  s.setAttribute('height', '12');
  s.setAttribute('fill', 'none');
  s.setAttribute('stroke', 'currentColor');
  s.setAttribute('stroke-width', '1.9');
  s.setAttribute('stroke-linecap', 'round');
  s.setAttribute('stroke-linejoin', 'round');
  s.innerHTML = '<path d="M18 6 6 18"/><path d="m6 6 12 12"/>';
  return s;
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

function appendCodeHighlighted(preEl, rawCode) {
  const tokenRe = /(\/\/.*$|#.*$|"(?:\\.|[^"])*"|'(?:\\.|[^'])*'|\b(?:const|let|var|function|return|async|await|def|class|import|from|if|else|elif|for|while|try|except|true|false|null|None|True|False)\b|\b\d+(?:\.\d+)?\b)/gm;
  let lastIdx = 0;
  let match = null;
  while ((match = tokenRe.exec(rawCode)) !== null) {
    if (match.index > lastIdx) {
      preEl.appendChild(document.createTextNode(rawCode.slice(lastIdx, match.index)));
    }
    const tok = match[0];
    const span = document.createElement('span');
    if (tok.startsWith('//') || tok.startsWith('#')) span.className = 'tok-cmt';
    else if (tok.startsWith('"') || tok.startsWith("'")) span.className = 'tok-str';
    else if (/^\d/.test(tok)) span.className = 'tok-num';
    else span.className = 'tok-kw';
    span.textContent = tok;
    preEl.appendChild(span);
    lastIdx = tokenRe.lastIndex;
  }
  if (lastIdx < rawCode.length) {
    preEl.appendChild(document.createTextNode(rawCode.slice(lastIdx)));
  }
}

function formatMarkdownSafe(container, text) {
  container.replaceChildren();
  const segments = String(text || '').split(/```([a-zA-Z0-9_-]*)\n?([\s\S]*?)```/g);
  for (let i = 0; i < segments.length; i += 3) {
    const prose = segments[i] || '';
    const lines = prose.split('\n');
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

    if (i + 2 < segments.length) {
      const lang = (segments[i + 1] || '').trim();
      const codeTxt = (segments[i + 2] || '').trim();
      const wrap = document.createElement('div');
      wrap.className = 'md-code-wrap';
      if (lang) {
        const langTag = document.createElement('span');
        langTag.className = 'md-code-lang';
        langTag.textContent = lang;
        wrap.appendChild(langTag);
      }
      const pre = document.createElement('pre');
      appendCodeHighlighted(pre, codeTxt);
      const copyBtn = document.createElement('button');
      copyBtn.className = 'mini-btn md-code-copy';
      copyBtn.textContent = 'Copy';
      copyBtn.onclick = () => copyTextFeedback(codeTxt, 'Kode disalin.');
      wrap.append(copyBtn, pre);
      container.appendChild(wrap);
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

const TAB_HEIGHTS = {
  'tab-music': 416,
  'tab-sys': 424,
  'tab-apps': 378,
  'tab-clip': 396,
  'tab-shelf': 396,
  'tab-tasks': 402,
  'tab-ai': 428,
};

let barClosingTimer = null;
function syncWindowFootprint(fsHide = false) {
  const overlayOpen = Boolean(
    (omniPalette && !omniPalette.classList.contains('hidden')) ||
    (settingsDrawer && !settingsDrawer.classList.contains('hidden')) ||
    (uiToast && !uiToast.classList.contains('hidden')) ||
    mode === 'open'
  );
  const targetHeight = overlayOpen ? 524 : (mode === 'peek' ? 128 : 56);
  ipcRenderer.send('set-island-footprint', {
    fsHide: Boolean(fsHide && !overlayOpen),
    height: targetHeight,
  });
}

ipcRenderer.on('fs-edge-reveal', (_e, show) => {
  shell.classList.toggle('fs-reveal', Boolean(show));
});

function enterBar(immediate = false) {
  if (peekTimer) {
    clearTimeout(peekTimer);
    peekTimer = null;
  }
  if (mode === 'open' && !immediate && openView) {
    playUiSound('close');
    openView.classList.add('closing');
    if (barClosingTimer) clearTimeout(barClosingTimer);
    barClosingTimer = setTimeout(() => {
      barClosingTimer = null;
      openView.classList.remove('closing');
      openView.style.transform = '';
      enterBar(true);
    }, 175);
    return;
  }
  mode = 'bar';
  stopKaraokeLoop();
  pet.setPaused(true);
  shell.setAttribute('data-state', 'bar');
  handlePill.style.height = '';
  setInteractive(false);
  sendUiPresence();
  syncWindowFootprint(false);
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
  sendUiPresence();
  syncWindowFootprint(false);
}

let peekRemainingMs = 0;
let peekDurationMs = 3600;
let peekStartedAt = 0;
let peekPaused = false;

function schedulePeekFinish(ms) {
  if (peekTimer) clearTimeout(peekTimer);
  peekRemainingMs = Math.max(400, ms);
  peekStartedAt = performance.now();
  if (peekProgress) {
    peekProgress.style.transition = 'none';
    peekProgress.style.transform = `scaleX(${Math.max(0, Math.min(1, peekRemainingMs / peekDurationMs))})`;
    void peekProgress.offsetWidth;
    peekProgress.style.transition = `transform ${peekRemainingMs}ms linear`;
    peekProgress.style.transform = 'scaleX(0)';
  }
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
        enterBar(true);
      }
    }
  }, peekRemainingMs);
}

function enterPeek(title, sub, coverUrl = '', durationMs = 3600) {
  if (mode === 'open') return;
  mode = 'peek';
  stopKaraokeLoop();
  peekDurationMs = durationMs;
  peekPaused = false;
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
  schedulePeekFinish(durationMs);
}

peekView.addEventListener('pointerenter', () => {
  if (mode !== 'peek' || peekPaused) return;
  peekPaused = true;
  if (peekTimer) {
    clearTimeout(peekTimer);
    peekTimer = null;
  }
  peekRemainingMs = Math.max(400, peekRemainingMs - (performance.now() - peekStartedAt));
  if (peekProgress) {
    peekProgress.style.transition = 'none';
    peekProgress.style.transform = `scaleX(${Math.max(0, Math.min(1, peekRemainingMs / peekDurationMs))})`;
  }
});

peekView.addEventListener('pointerleave', () => {
  if (mode !== 'peek' || !peekPaused) return;
  peekPaused = false;
  schedulePeekFinish(peekRemainingMs);
});

function updateSegIndicator() {
  if (!segTabs || !segIndicator) return;
  const activeBtn = segTabs.querySelector('.seg-btn.active');
  if (!activeBtn) return;
  segIndicator.style.width = `${activeBtn.offsetWidth}px`;
  segIndicator.style.transform = `translateX(${activeBtn.offsetLeft}px)`;
}

function enterOpen(tabId = null) {
  if (barClosingTimer) {
    clearTimeout(barClosingTimer);
    barClosingTimer = null;
  }
  openView.classList.remove('closing');
  openView.style.transform = '';
  const wasClosed = mode !== 'open';
  mode = 'open';
  openedAt = performance.now();
  idleSinceMs = openedAt;
  if (peekTimer) {
    clearTimeout(peekTimer);
    peekTimer = null;
  }
  handlePill.style.height = '';
  shell.setAttribute('data-state', 'open');
  if (wasClosed) playUiSound('open');
  pet.setPaused(false);
  ensureKaraokeLoop();
  setInteractive(true);
  ipcRenderer.send('focus-window');
  activateTab(tabId || activeTabId);
  sendUiPresence();
  syncWindowFootprint(false);
  requestAnimationFrame(updateSegIndicator);
  if (lastState) {
    requestAnimationFrame(() => {
      window.drawSparkline(sparkCpu, lastState.system.cpu.history || [], '#38bdf8', 100);
      window.drawSparkline(sparkNet, lastState.system.network.down_history || [], '#22d3ee', null);
    });
  }
}

function activateTab(tabId) {
  activeTabId = tabId;
  openView.style.height = `${TAB_HEIGHTS[tabId] || 406}px`;
  document.querySelectorAll('.seg-btn').forEach((b) => {
    const active = b.dataset.tab === tabId;
    b.classList.toggle('active', active);
    b.setAttribute('aria-selected', active ? 'true' : 'false');
  });
  document.querySelectorAll('.tab-panel').forEach((p) => {
    p.classList.toggle('active', p.id === tabId);
  });
  requestAnimationFrame(updateSegIndicator);
  if (tabId === 'tab-sys' && lastState) {
    requestAnimationFrame(() => {
      window.drawSparkline(sparkCpu, lastState.system.cpu.history || [], '#38bdf8', 100);
      window.drawSparkline(sparkNet, lastState.system.network.down_history || [], '#22d3ee', null);
    });
  }
}

if (segTabs) {
  segTabs.addEventListener('keydown', (e) => {
    if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
    const btns = Array.from(segTabs.querySelectorAll('.seg-btn'));
    const idx = btns.findIndex((b) => b.classList.contains('active'));
    if (idx < 0) return;
    e.preventDefault();
    const nextIdx = e.key === 'ArrowRight'
      ? (idx + 1) % btns.length
      : (idx - 1 + btns.length) % btns.length;
    activateTab(btns[nextIdx].dataset.tab);
    btns[nextIdx].focus();
  });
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
  const pullUp = closeDragStartY - e.clientY;
  if (pullUp > 2) {
    const damp = Math.min(18, pullUp * 0.45);
    const scaleY = Math.max(0.93, 1 - damp * 0.003);
    openView.style.transform = `translateY(${-damp}px) scaleY(${scaleY})`;
  }
  if (pullUp >= 22) {
    closeDragStartY = null;
    enterBar();
  }
});
closeHandle.addEventListener('pointerup', (e) => {
  if (closeDragStartY === null) return;
  const dy = Math.abs(e.clientY - closeDragStartY);
  closeDragStartY = null;
  openView.style.transform = '';
  if (dy < 8) {
    enterBar();
  }
});
closeHandle.addEventListener('pointercancel', () => {
  closeDragStartY = null;
  openView.style.transform = '';
});

handleBar.addEventListener('contextmenu', (e) => {
  e.preventDefault();
  e.stopPropagation();
  ipcRenderer.send('handle-context-menu', {
    pinned: isPinnedOpen,
    presentation: Boolean((lastState?.settings || {}).presentation_mode),
  });
});

if (btnPinOpen) {
  btnPinOpen.addEventListener('click', (e) => {
    e.stopPropagation();
    isPinnedOpen = !isPinnedOpen;
    btnPinOpen.classList.toggle('active', isPinnedOpen);
    showToast(isPinnedOpen ? 'Notch dipin (tetap terbuka).' : 'Pin dilepas.', 1800);
  });
}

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
    !isPinnedOpen &&
    performance.now() - openedAt > 260 &&
    !openView.contains(e.target)
  ) {
    enterBar();
  }
});

window.addEventListener('blur', () => {
  if (
    mode === 'open' &&
    !isPinnedOpen &&
    performance.now() - openedAt > 350 &&
    (!mediaRecorder || mediaRecorder.state !== 'recording')
  ) {
    enterBar();
  }
});

window.addEventListener('keydown', (e) => {
  if (e.key === 'Escape' && mode === 'open') {
    const anyDrawer = !settingsDrawer.classList.contains('hidden') || !omniPalette.classList.contains('hidden');
    if (anyDrawer) {
      closeAllDrawers();
    } else {
      enterBar();
    }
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

ipcRenderer.on('toggle-pin-open', () => {
  isPinnedOpen = !isPinnedOpen;
  if (btnPinOpen) btnPinOpen.classList.toggle('active', isPinnedOpen);
  if (isPinnedOpen && mode !== 'open') enterOpen();
});

ipcRenderer.on('toggle-presentation', async () => {
  const nextVal = !Boolean((lastState?.settings || {}).presentation_mode);
  await saveSettingsPatch({ presentation_mode: nextVal });
  showToast(nextVal ? 'Mode Presentasi aktif.' : 'Mode Presentasi nonaktif.', 2000);
});

ipcRenderer.on('quick-mute-toggle', async () => {
  await fetch(`${API_BASE}/api/system/volume`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ mute_toggle: true }),
  });
});

async function runTrayBoost(triggerBtn = null) {
  if (triggerBtn) triggerBtn.disabled = true;
  try {
    const res = await fetch(`${API_BASE}/api/system/action`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ action: 'tray_boost' }),
    });
    const out = await res.json();
    const msg = out.ok ? (out.message || 'Tray Boost selesai.') : (out.error || 'Tray Boost gagal.');
    setCaptionOverride(msg);
    showToast(msg, 2600);
    if (trayPanel && !trayPanel.classList.contains('hidden')) {
      await loadTrayPanel();
    }
  } catch (err) {
    showToast('Gagal menghubungi backend Tray Boost.', 2200);
  } finally {
    if (triggerBtn) triggerBtn.disabled = false;
  }
}

ipcRenderer.on('quick-tray-boost', async () => {
  await runTrayBoost();
});

ipcRenderer.on('open-skins-tab', () => {
  enterOpen();
  const sysBtn = document.querySelector('.seg-btn[data-tab="tab-sys"]');
  if (sysBtn) sysBtn.click();
  const themeTab = document.querySelector('[data-sys-sub="sys-sub-theme"]');
  if (themeTab) themeTab.click();
  const skinsSec = document.querySelector('[data-theme-sec="theme-sec-skins"]');
  if (skinsSec) skinsSec.click();
});

ipcRenderer.on('skins-changed', () => {
  loadDesktopSkinsPanel();
});

ipcRenderer.on('wallpaper-runtime-changed', () => {
  loadWallpaperPanel();
});

ipcRenderer.on('wallpaper-error', (_event, msg) => {
  showToast(msg || 'Video wallpaper bermasalah.', 2800);
});

ipcRenderer.on('open-settings-drawer', () => {
  enterOpen();
  omniPalette.classList.add('hidden');
  settingsDrawer.classList.remove('hidden');
  syncDrawerScrim();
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
    if (dropOverlay) dropOverlay.classList.remove('hidden');
  });
});

window.addEventListener('dragleave', (e) => {
  if (e.relatedTarget === null) {
    openView.classList.remove('drag-over');
    if (dropOverlay) dropOverlay.classList.add('hidden');
  }
});

window.addEventListener('drop', async (e) => {
  e.preventDefault();
  openView.classList.remove('drag-over');
  if (dropOverlay) dropOverlay.classList.add('hidden');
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
  const ratio = getSeekRatio(e.clientX);
  const dur = Number(lastState?.media?.duration_sec) || 0;
  if (musicSeekTooltip && dur > 0) {
    musicSeekTooltip.textContent = formatSec(ratio * dur);
    musicSeekTooltip.style.left = `${Math.round(ratio * 1000) / 10}%`;
    musicSeekTooltip.classList.remove('hidden');
  }
  if (!isSeeking) return;
  previewSeekRatio(ratio);
});

musicSeekTrack.addEventListener('pointerleave', () => {
  if (musicSeekTooltip) musicSeekTooltip.classList.add('hidden');
});

if (btnMusicTools && musicToolsRow) {
  btnMusicTools.addEventListener('click', (e) => {
    e.stopPropagation();
    const isHidden = musicToolsRow.classList.toggle('hidden');
    btnMusicTools.classList.toggle('active', !isHidden);
  });
}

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
    if (action === 'tray_boost') {
      await runTrayBoost(btn);
      return;
    }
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

if (btnAiClear) {
  btnAiClear.addEventListener('click', () => {
    aiResponse.replaceChildren();
    const intro = appendChatBubble(
      'assistant',
      'Chat dibersihkan. Shortcut: Alt+Space (Chat) • Alt+K (Omni-Search) • Alt+Shift+Space (Suara).',
    );
    if (intro.copyBtn) intro.copyBtn.classList.add('hidden');
    if (aiQuickPrompts) aiQuickPrompts.classList.remove('hidden');
    playUiSound('click');
  });
}

if (btnAiStop) {
  btnAiStop.addEventListener('click', () => {
    if (activeAiAbort) {
      activeAiAbort.abort();
      activeAiAbort = null;
    }
  });
}

if (btnChatScrollBottom && aiResponse) {
  aiResponse.addEventListener('scroll', () => {
    const gap = aiResponse.scrollHeight - aiResponse.scrollTop - aiResponse.clientHeight;
    btnChatScrollBottom.classList.toggle('hidden', gap < 36);
  });
  btnChatScrollBottom.addEventListener('click', () => {
    aiResponse.scrollTo({ top: aiResponse.scrollHeight, behavior: 'smooth' });
  });
}

if (btnAiRetryOllama) {
  btnAiRetryOllama.addEventListener('click', async () => {
    btnAiRetryOllama.disabled = true;
    try {
      await fetch(`${API_BASE}/api/ai/model`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ model: '' }),
      });
      showToast('Memeriksa layanan Ollama...', 1800);
    } finally {
      btnAiRetryOllama.disabled = false;
    }
  });
}

async function sendAIPrompt(overridePrompt = null) {
  const prompt = (overridePrompt !== null ? overridePrompt : aiInput.value).trim();
  if (!prompt) return;

  if (activeAiAbort) {
    activeAiAbort.abort();
  }
  activeAiAbort = new AbortController();

  if (aiQuickPrompts) aiQuickPrompts.classList.add('hidden');
  if (overridePrompt === null) aiInput.value = '';
  isThinking = true;
  if (btnAiStop) btnAiStop.classList.remove('hidden');
  setCaptionOverride('Sedang berpikir...', 5000);

  appendChatBubble('user', prompt);
  const assistantUi = appendChatBubble('assistant', '');
  const thinkingDots = document.createElement('div');
  thinkingDots.className = 'thinking-dots';
  thinkingDots.innerHTML = '<span></span><span></span><span></span>';
  assistantUi.bodyEl.appendChild(thinkingDots);
  let streamedText = '';
  let finalAnswer = '';
  const toolNames = [];

  try {
    const res = await fetch(`${API_BASE}/api/ai/ask-stream`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ prompt }),
      signal: activeAiAbort.signal,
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
    activeAiAbort = null;
    if (btnAiStop) btnAiStop.classList.add('hidden');
    setCaptionOverride('Selesai!');
    if (ttsEnabled && finalAnswer) {
      await speakResponse(finalAnswer);
    }
  } catch (err) {
    isThinking = false;
    activeAiAbort = null;
    if (btnAiStop) btnAiStop.classList.add('hidden');
    if (err && err.name === 'AbortError') {
      formatMarkdownSafe(assistantUi.bodyEl, streamedText || '*Dihentikan oleh pengguna.*');
      if (assistantUi.copyBtn) assistantUi.copyBtn.classList.remove('hidden');
    } else {
      assistantUi.bodyEl.textContent = 'Gagal menghubungi backend Cyber Island.';
    }
  }
}

let voiceSession = null;

function encodeWav16k(floatChunks, inputSampleRate) {
  let totalLen = 0;
  for (const ch of floatChunks) totalLen += ch.length;
  if (totalLen === 0) return null;

  const merged = new Float32Array(totalLen);
  let offset = 0;
  for (const ch of floatChunks) {
    merged.set(ch, offset);
    offset += ch.length;
  }

  const targetRate = 16000;
  let mono16k = merged;
  if (inputSampleRate !== targetRate && totalLen > 1) {
    const ratio = inputSampleRate / targetRate;
    const outLen = Math.max(1, Math.floor(totalLen / ratio));
    mono16k = new Float32Array(outLen);
    for (let i = 0; i < outLen; i++) {
      const srcIdx = i * ratio;
      const idx0 = Math.floor(srcIdx);
      const idx1 = Math.min(totalLen - 1, idx0 + 1);
      const frac = srcIdx - idx0;
      mono16k[i] = merged[idx0] * (1 - frac) + merged[idx1] * frac;
    }
  }

  const dataBytes = mono16k.length * 2;
  const buf = new ArrayBuffer(44 + dataBytes);
  const view = new DataView(buf);
  const writeStr = (pos, s) => {
    for (let i = 0; i < s.length; i++) view.setUint8(pos + i, s.charCodeAt(i));
  };

  writeStr(0, 'RIFF');
  view.setUint32(4, 36 + dataBytes, true);
  writeStr(8, 'WAVE');
  writeStr(12, 'fmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, targetRate, true);
  view.setUint32(28, targetRate * 2, true);
  view.setUint16(32, 2, true);
  view.setUint16(34, 16, true);
  writeStr(36, 'data');
  view.setUint32(40, dataBytes, true);

  let p = 44;
  for (let i = 0; i < mono16k.length; i++) {
    const s = Math.max(-1, Math.min(1, mono16k[i]));
    view.setInt16(p, s < 0 ? s * 0x8000 : s * 0x7fff, true);
    p += 2;
  }
  return new Blob([buf], { type: 'audio/wav' });
}

async function refreshMicDevices(selectedId = '') {
  if (!setMicDevice || !navigator.mediaDevices?.enumerateDevices) return;
  try {
    const devices = await navigator.mediaDevices.enumerateDevices();
    const inputs = devices.filter((d) => d.kind === 'audioinput');
    const prev = selectedId || setMicDevice.value || '';
    setMicDevice.replaceChildren();
    const defOpt = document.createElement('option');
    defOpt.value = '';
    defOpt.textContent = 'Default Sistem';
    setMicDevice.appendChild(defOpt);
    inputs.forEach((d, idx) => {
      const opt = document.createElement('option');
      opt.value = d.deviceId;
      opt.textContent = d.label || `Mikrofon ${idx + 1}`;
      setMicDevice.appendChild(opt);
    });
    if (prev && inputs.some((d) => d.deviceId === prev)) {
      setMicDevice.value = prev;
    }
  } catch {
    // Ignore device enumeration errors
  }
}

async function stopVoiceCapture(cancel = false) {
  if (!voiceSession) return;
  const sess = voiceSession;
  voiceSession = null;
  mediaRecorder = null;

  if (sess.timerId) clearInterval(sess.timerId);
  if (sess.maxTimerId) clearTimeout(sess.maxTimerId);
  if (sess.rafId) cancelAnimationFrame(sess.rafId);

  try { sess.processor?.disconnect(); } catch {}
  try { sess.source?.disconnect(); } catch {}
  try { sess.stream?.getTracks().forEach((t) => t.stop()); } catch {}
  try { await sess.ctx?.close(); } catch {}

  aiMicBtn.classList.remove('recording');
  if (openView) openView.classList.remove('state-listening');
  playUiSound('mic_off');
  pet.setAudioLevel(0);
  voiceLevelBars.forEach((b) => { b.style.height = '4px'; });

  if (cancel) {
    if (voiceLiveHud) voiceLiveHud.classList.add('hidden');
    setCaptionOverride('Rekaman suara dibatalkan.', 1800);
    return;
  }

  const wavBlob = encodeWav16k(sess.pcmChunks, sess.sampleRate);
  if (!wavBlob || wavBlob.size < 1800) {
    if (voiceLiveHud) voiceLiveHud.classList.add('hidden');
    showToast('Suara terlalu singkat.', 2000);
    return;
  }

  if (voiceRecLabel) voiceRecLabel.textContent = 'Mengenali suara (Whisper)...';
  isThinking = true;
  setCaptionOverride('Mengenali suara...', 4500);

  const form = new FormData();
  form.append('file', wavBlob, 'voice.wav');
  const langVal = (lastState?.settings || {}).whisper_language || 'id';
  form.append('language', langVal);

  try {
    const res = await fetch(`${API_BASE}/api/voice/transcribe`, {
      method: 'POST',
      body: form,
    });
    const data = await res.json();
    isThinking = false;
    if (voiceLiveHud) voiceLiveHud.classList.add('hidden');
    if (data.text) {
      if (data.elapsed_ms) {
        showToast(`Whisper ${(data.elapsed_ms / 1000).toFixed(1)}s`, 1500);
      }
      aiInput.value = data.text;
      await sendAIPrompt(data.text);
    } else {
      const msg = data.warning || data.error || 'Suara tidak terdengar jelas, coba dekatkan mikrofon.';
      showToast(msg, 3200);
      appendChatBubble('assistant', msg);
    }
  } catch {
    isThinking = false;
    if (voiceLiveHud) voiceLiveHud.classList.add('hidden');
    showToast('Gagal memproses audio Whisper.', 2600);
  }
}

aiMicBtn.addEventListener('click', () => {
  if (voiceSession) {
    stopVoiceCapture(false);
  } else {
    startVoiceRecording();
  }
});

if (btnVoiceStop) {
  btnVoiceStop.addEventListener('click', () => stopVoiceCapture(false));
}
if (btnVoiceCancel) {
  btnVoiceCancel.addEventListener('click', () => stopVoiceCapture(true));
}

async function startVoiceRecording() {
  if (voiceSession) return;
  try {
    stopActiveAudio();
    const cfg = lastState?.settings || {};
    const audioConstraints = {
      echoCancellation: true,
      noiseSuppression: true,
      autoGainControl: true,
      channelCount: 1,
    };
    if (cfg.mic_device_id) {
      audioConstraints.deviceId = { ideal: cfg.mic_device_id };
    }
    const stream = await navigator.mediaDevices.getUserMedia({ audio: audioConstraints });
    refreshMicDevices(cfg.mic_device_id || '');

    const ctx = new AudioContext();
    const source = ctx.createMediaStreamSource(stream);
    const analyser = ctx.createAnalyser();
    analyser.fftSize = 128;
    const processor = ctx.createScriptProcessor(4096, 1, 1);

    const pcmChunks = [];
    let speechDetected = false;
    let lastSpeechAt = performance.now();
    const startedAt = performance.now();
    const autoStopEnabled = cfg.voice_auto_stop !== false;

    const sess = {
      stream,
      ctx,
      source,
      analyser,
      processor,
      pcmChunks,
      sampleRate: ctx.sampleRate || 48000,
      timerId: null,
      maxTimerId: null,
      rafId: null,
    };
    voiceSession = sess;
    mediaRecorder = {
      state: 'recording',
      stop: () => stopVoiceCapture(false),
    };

    processor.onaudioprocess = (ev) => {
      if (voiceSession !== sess) return;
      const input = ev.inputBuffer.getChannelData(0);
      pcmChunks.push(new Float32Array(input));
      let sum = 0;
      for (let i = 0; i < input.length; i++) sum += input[i] * input[i];
      const rms = Math.sqrt(sum / input.length);
      const now = performance.now();
      if (rms > 0.018) {
        speechDetected = true;
        lastSpeechAt = now;
      } else if (autoStopEnabled && speechDetected && now - lastSpeechAt > 1050 && now - startedAt > 750) {
        stopVoiceCapture(false);
      }
    };

    source.connect(analyser);
    source.connect(processor);
    processor.connect(ctx.destination);

    aiMicBtn.classList.add('recording');
    if (openView) openView.classList.add('state-listening');
    playUiSound('mic_on');
    if (voiceLiveHud) voiceLiveHud.classList.remove('hidden');
    if (voiceRecTimer) voiceRecTimer.textContent = '0:00';
    if (voiceRecLabel) voiceRecLabel.textContent = 'Mendengarkan (bicara jelas)...';
    setCaptionOverride('Mendengarkan suara...', 6000);

    sess.timerId = setInterval(() => {
      if (voiceSession !== sess) return;
      const sec = Math.floor((performance.now() - startedAt) / 1000);
      if (voiceRecTimer) voiceRecTimer.textContent = formatSec(sec);
    }, 250);

    sess.maxTimerId = setTimeout(() => {
      if (voiceSession === sess) stopVoiceCapture(false);
    }, 25000);

    const freqData = new Uint8Array(analyser.frequencyBinCount);
    const pumpMeter = () => {
      if (voiceSession !== sess) return;
      analyser.getByteFrequencyData(freqData);
      let avg = 0;
      voiceLevelBars.forEach((bar, idx) => {
        const v = freqData[Math.min(freqData.length - 1, idx * 2)] || 0;
        avg += v;
        const h = Math.max(3, Math.min(16, Math.round(3 + (v / 255) * 13)));
        bar.style.height = `${h}px`;
      });
      pet.setAudioLevel(Math.min(1, (avg / Math.max(1, voiceLevelBars.length)) / 90));
      sess.rafId = requestAnimationFrame(pumpMeter);
    };
    sess.rafId = requestAnimationFrame(pumpMeter);
  } catch {
    voiceSession = null;
    mediaRecorder = null;
    showToast('Akses mikrofon ditolak atau tidak tersedia.', 3000);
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
function setWsStatus(stateName, label) {
  if (!wsStatusDot) return;
  wsStatusDot.className = `ws-dot ${stateName}`;
  wsStatusDot.title = label;
}

let activeWs = null;
function sendUiPresence() {
  if (activeWs && activeWs.readyState === WebSocket.OPEN) {
    try {
      activeWs.send(JSON.stringify({ type: 'ui_state', mode, tab: activeTabId }));
    } catch {
      // Ignore transient WS send error
    }
  }
}

function connectWS() {
  setWsStatus('connecting', 'Menghubungkan ke backend...');
  const ws = new WebSocket(WS_URL);
  activeWs = ws;
  ws.onopen = () => {
    setWsStatus('live', 'Backend terhubung (Live)');
    sendUiPresence();
  };
  ws.onmessage = (ev) => {
    setWsStatus('live', 'Backend terhubung (Live)');
    try {
      updateUI(JSON.parse(ev.data));
    } catch (err) {
      console.error(err);
    }
  };
  ws.onerror = () => {
    setWsStatus('offline', 'Koneksi backend bermasalah');
  };
  ws.onclose = () => {
    setWsStatus('connecting', 'Menyambungkan ulang ke backend...');
    setTimeout(connectWS, 1500);
  };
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

    const avatar = makeAppAvatar(app.app_name);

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

    top.append(avatar, main, btn);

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
    syncRangeFill(opSlider);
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

function makeSvgIcon(pathD) {
  const s = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  s.setAttribute('viewBox', '0 0 24 24');
  s.setAttribute('width', '12');
  s.setAttribute('height', '12');
  s.setAttribute('fill', 'none');
  s.setAttribute('stroke', 'currentColor');
  s.setAttribute('stroke-width', '1.9');
  s.setAttribute('stroke-linecap', 'round');
  s.setAttribute('stroke-linejoin', 'round');
  s.innerHTML = pathD;
  return s;
}

if (clipSearchInput) {
  clipSearchInput.addEventListener('input', () => {
    clipSearchQuery = clipSearchInput.value.trim().toLowerCase();
    lastClipSignature = '';
    if (lastState?.clipboard) renderClipboard(lastState.clipboard);
  });
}

document.querySelectorAll('[data-clip-filter]').forEach((btn) => {
  btn.addEventListener('click', () => {
    clipFilterMode = btn.dataset.clipFilter || 'all';
    document.querySelectorAll('[data-clip-filter]').forEach((b) => b.classList.toggle('active', b === btn));
    lastClipSignature = '';
    if (lastState?.clipboard) renderClipboard(lastState.clipboard);
  });
});

function renderClipboard(clips) {
  const sig = JSON.stringify([clips, clipSearchQuery, clipFilterMode, Array.from(hiddenDeletedIds)]);
  if (sig === lastClipSignature) return;
  lastClipSignature = sig;

  clipboardList.replaceChildren();
  const visible = (clips || []).filter((it) => {
    if (hiddenDeletedIds.has(`clip:${it.id}`)) return false;
    if (clipFilterMode === 'pinned' && !it.pinned) return false;
    if (clipFilterMode === 'secret' && !it.is_secret) return false;
    if (clipSearchQuery) {
      const hay = `${it.preview || ''} ${it.text || ''}`.toLowerCase();
      if (!hay.includes(clipSearchQuery)) return false;
    }
    return true;
  });

  if (visible.length === 0) {
    renderEmptyState(clipboardList, clipSearchQuery ? 'Tidak ada klip cocok.' : 'Belum ada riwayat copy teks.');
    return;
  }

  for (const item of visible) {
    const row = document.createElement('div');
    row.className = `row-card ${item.is_secret ? 'clip-secret-card' : ''}`;

    const rawText = String(item.text || '').trim();
    const isHexColor = !item.is_secret && /^(#[0-9a-fA-F]{3,8}|rgba?\([^)]+\))$/.test(rawText);
    const isUrl = !item.is_secret && /^https?:\/\/\S+$/i.test(rawText);
    const isCode = !item.is_secret && !isUrl && /[{};=>]|^\s*(def |const |let |import |function |SELECT )/m.test(rawText);

    if (isHexColor) {
      const sw = document.createElement('span');
      sw.className = 'clip-swatch';
      sw.style.background = rawText;
      row.appendChild(sw);
    }

    const main = document.createElement('div');
    main.className = 'row-main';

    const title = document.createElement('div');
    title.className = `row-title ${isCode ? 'clip-code-title' : ''}`;
    title.textContent = `${item.pinned ? '★ ' : ''}${item.preview}`;
    if (!item.is_secret && rawText.length > 40) {
      title.dataset.tip = rawText.slice(0, 110);
    }

    const sub = document.createElement('div');
    sub.className = 'row-sub';
    if (isUrl) {
      const linkTag = document.createElement('span');
      linkTag.className = 'clip-url-tag';
      linkTag.textContent = 'LINK ↗';
      linkTag.onclick = (e) => {
        e.stopPropagation();
        ipcRenderer.send('open-external', rawText);
      };
      sub.append(linkTag, document.createTextNode(` ${item.time} • ${item.length} kar`));
    } else {
      sub.textContent = item.is_secret
        ? `${item.time} • Dilindungi (${item.secret_label || 'Secret'})`
        : `${item.time} • ${isCode ? 'Kode • ' : ''}${item.length} kar`;
    }

    main.append(title, sub);

    const actions = document.createElement('div');
    actions.className = 'row-actions';

    const copyBtn = document.createElement('button');
    copyBtn.className = 'mini-btn icon-act-btn';
    copyBtn.dataset.tip = 'Salin';
    copyBtn.appendChild(makeSvgIcon('<rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>'));
    copyBtn.onclick = () => {
      ipcRenderer.send('copy-text', item.text);
      fetch(`${API_BASE}/api/clipboard/copy`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: item.id }),
      });
      playUiSound('click');
      setCaptionOverride('Teks disalin ulang.');
    };

    const delBtn = document.createElement('button');
    delBtn.className = 'mini-btn icon-act-btn sec-act';
    delBtn.dataset.tip = 'Hapus';
    delBtn.appendChild(makeTrashSvg());
    delBtn.onclick = () => {
      const key = `clip:${item.id}`;
      hiddenDeletedIds.add(key);
      lastClipSignature = '';
      renderClipboard(lastState?.clipboard || []);
      showUndoToast(
        'Klip dihapus.',
        () => {
          hiddenDeletedIds.delete(key);
          lastClipSignature = '';
          renderClipboard(lastState?.clipboard || []);
        },
        () => {
          hiddenDeletedIds.delete(key);
          fetch(`${API_BASE}/api/clipboard/${encodeURIComponent(item.id)}`, { method: 'DELETE' });
        },
      );
    };

    if (item.is_secret) {
      actions.append(copyBtn, delBtn);
    } else {
      const pinBtn = document.createElement('button');
      pinBtn.className = `mini-btn icon-act-btn sec-act ${item.pinned ? 'active' : ''}`;
      pinBtn.dataset.tip = item.pinned ? 'Lepas Pin' : 'Pin';
      pinBtn.appendChild(makeSvgIcon('<path d="M12 17v5"/><path d="M9 10.76a2 2 0 0 1-1.11 1.79l-1.78.9A2 2 0 0 0 5 15.24V16h14v-.76a2 2 0 0 0-1.11-1.79l-1.78-.9A2 2 0 0 1 15 10.76V7a1 1 0 0 1 1-1 2 2 0 0 0 0-4H8a2 2 0 0 0 0 4 1 1 0 0 1 1 1Z"/>'));
      pinBtn.onclick = () => {
        fetch(`${API_BASE}/api/clipboard/pin`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ id: item.id }),
        });
      };

      const aiBtn = document.createElement('button');
      aiBtn.className = 'mini-btn sec-act';
      aiBtn.dataset.tip = 'Tanya Jarvis';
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
  const sig = JSON.stringify([items, Array.from(hiddenDeletedIds)]);
  if (sig === lastShelfSignature) return;
  lastShelfSignature = sig;

  const visible = (items || []).filter((it) => !hiddenDeletedIds.has(`shelf:${it.id}`));
  if (cntShelf) {
    cntShelf.textContent = String(visible.length);
    cntShelf.classList.toggle('hidden', visible.length === 0);
  }

  shelfList.replaceChildren();
  if (visible.length === 0) {
    renderEmptyState(shelfList, 'Shelf masih kosong.');
    return;
  }

  const imgExts = new Set(['PNG', 'JPG', 'JPEG', 'WEBP', 'GIF', 'BMP']);
  for (const item of visible) {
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

    let leadBadge = ext;
    if (item.exists && imgExts.has(String(item.ext || '').toUpperCase())) {
      const thumb = document.createElement('img');
      thumb.className = 'shelf-thumb';
      thumb.src = `${API_BASE}/api/shelf/thumb/${encodeURIComponent(item.id)}`;
      thumb.alt = item.name;
      thumb.onerror = () => thumb.replaceWith(ext);
      leadBadge = thumb;
    }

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
    openBtn.className = 'mini-btn icon-act-btn';
    openBtn.dataset.tip = 'Buka File';
    openBtn.appendChild(makeSvgIcon('<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><polyline points="15 3 21 3 21 9"/><line x1="10" y1="14" x2="21" y2="3"/>'));
    openBtn.onclick = () => {
      fetch(`${API_BASE}/api/shelf/open`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: item.id }),
      });
      enterBar();
    };

    const revealBtn = document.createElement('button');
    revealBtn.className = 'mini-btn icon-act-btn sec-act';
    revealBtn.dataset.tip = 'Buka Folder';
    revealBtn.appendChild(makeSvgIcon('<path d="M20 20a2 2 0 0 0 2-2V8a2 2 0 0 0-2-2h-7.9a2 2 0 0 1-1.69-.9L9.6 3.9A2 2 0 0 0 7.93 3H4a2 2 0 0 0-2 2v13a2 2 0 0 0 2 2Z"/>'));
    revealBtn.onclick = () => {
      fetch(`${API_BASE}/api/shelf/reveal`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ id: item.id }),
      });
      enterBar();
    };

    const delBtn = document.createElement('button');
    delBtn.className = 'mini-btn icon-act-btn sec-act';
    delBtn.dataset.tip = 'Hapus dari Shelf';
    delBtn.appendChild(makeTrashSvg());
    delBtn.onclick = () => {
      const key = `shelf:${item.id}`;
      hiddenDeletedIds.add(key);
      lastShelfSignature = '';
      renderShelf(lastState?.shelf || []);
      showUndoToast(
        'File dihapus dari Shelf.',
        () => {
          hiddenDeletedIds.delete(key);
          lastShelfSignature = '';
          renderShelf(lastState?.shelf || []);
        },
        () => {
          hiddenDeletedIds.delete(key);
          fetch(`${API_BASE}/api/shelf/${encodeURIComponent(item.id)}`, { method: 'DELETE' });
        },
      );
    };

    const canRag = ['PDF', 'MD', 'TXT', 'PY', 'JS', 'TS', 'JSON', 'CSV'].includes(item.ext);
    if (item.exists) {
      const smartBtn = document.createElement('button');
      smartBtn.className = 'mini-btn sec-act';
      smartBtn.textContent = 'Aksi';
      smartBtn.dataset.tip = 'Smart Actions (Kompres, OCR, Whisper, QR)';
      smartBtn.onclick = () => inspectDropZone(item.path, '');
      actions.append(openBtn, revealBtn, smartBtn);
      if (canRag) {
        const ragBtn = document.createElement('button');
        ragBtn.className = 'mini-btn sec-act';
        ragBtn.textContent = 'RAG';
        ragBtn.dataset.tip = 'Indeks dokumen untuk AI lokal';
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
    row.append(leadBadge, main, actions);
    shelfList.appendChild(row);
  }
}

function renderRagDocs(docs) {
  const sig = JSON.stringify(docs || []);
  if (sig === lastRagSig) return;
  lastRagSig = sig;

  ragDocsStrip.replaceChildren();
  if (!docs || docs.length === 0) {
    renderEmptyState(ragDocsStrip, 'Klik tombol RAG di file PDF/MD/TXT untuk indeks.');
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
    renderEmptyState(appMixerList, 'Belum ada aplikasi memutar audio.');
    return;
  }

  for (const s of sessions) {
    const row = document.createElement('div');
    row.className = 'mixer-row';

    const avatar = makeAppAvatar(s.app_name);
    avatar.style.width = '20px';
    avatar.style.height = '20px';
    avatar.style.fontSize = '9.5px';

    const nameEl = document.createElement('span');
    nameEl.className = 'mixer-name';
    nameEl.textContent = s.app_name;
    nameEl.dataset.tip = s.process;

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
    syncRangeFill(slider);

    const valEl = document.createElement('span');
    valEl.className = 'mixer-val';
    valEl.textContent = `${s.level}%`;

    slider.addEventListener('mousedown', () => { isDraggingAppVol = true; });
    slider.addEventListener('mouseup', () => { isDraggingAppVol = false; });
    slider.addEventListener('input', () => {
      valEl.textContent = `${slider.value}%`;
      syncRangeFill(slider);
    });
    slider.addEventListener('change', async () => {
      isDraggingAppVol = false;
      const lvl = Number(slider.value);
      valEl.textContent = `${lvl}%`;
      syncRangeFill(slider);
      await fetch(`${API_BASE}/api/system/app-volume`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ process: s.process, level: lvl }),
      });
      lastMixerSignature = '';
    });

    row.append(avatar, nameEl, muteBtn, slider, valEl);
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

document.querySelectorAll('[data-todo-filter]').forEach((btn) => {
  btn.addEventListener('click', () => {
    todoFilterMode = btn.dataset.todoFilter || 'all';
    document.querySelectorAll('[data-todo-filter]').forEach((b) => b.classList.toggle('active', b === btn));
    lastTodosSignature = '';
    if (lastState?.todos) renderTodos(lastState.todos);
  });
});

if (btnTodoClearDone) {
  btnTodoClearDone.addEventListener('click', async () => {
    const res = await fetch(`${API_BASE}/api/todos/clear-completed`, { method: 'POST' });
    if (res.ok) {
      const out = await res.json();
      lastTodosSignature = '';
      if (out.items) renderTodos(out.items);
      showToast(`${out.removed || 0} tugas selesai dibersihkan.`, 2000);
    }
  });
}

function renderTodos(items) {
  const sig = JSON.stringify([items || [], todoFilterMode, Array.from(hiddenDeletedIds)]);
  if (sig === lastTodosSignature) return;
  lastTodosSignature = sig;

  const allItems = (items || []).filter((it) => !hiddenDeletedIds.has(`todo:${it.id}`));
  const pendingCount = allItems.filter((it) => !it.done).length;
  const doneCount = allItems.filter((it) => it.done).length;

  if (cntTodo) {
    cntTodo.textContent = String(pendingCount);
    cntTodo.classList.toggle('hidden', pendingCount === 0);
  }
  if (btnTodoClearDone) {
    btnTodoClearDone.classList.toggle('hidden', doneCount === 0);
  }

  const visible = allItems.filter((it) => {
    if (todoFilterMode === 'active') return !it.done;
    if (todoFilterMode === 'done') return Boolean(it.done);
    return true;
  });

  todoList.replaceChildren();
  if (visible.length === 0) {
    renderEmptyState(todoList, 'Belum ada tugas hari ini.');
    return;
  }

  for (const item of visible) {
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
        lastTodosSignature = '';
        if (out.items) renderTodos(out.items);
        if (out.item && out.item.done) {
          playUiSound('done');
          awardPetXp(10, 'todo_done');
        }
      }
    };

    const txt = document.createElement('span');
    txt.className = 'todo-text';
    txt.textContent = item.text;
    txt.dataset.tip = 'Double-click untuk edit';
    txt.addEventListener('dblclick', (e) => {
      e.stopPropagation();
      const inp = document.createElement('input');
      inp.type = 'text';
      inp.className = 'todo-inline-input';
      inp.value = item.text;
      inp.maxLength = 140;
      txt.replaceWith(inp);
      inp.focus();
      inp.select();

      let saved = false;
      const finish = async (commit) => {
        if (saved) return;
        saved = true;
        const nextText = inp.value.trim();
        if (commit && nextText && nextText !== item.text) {
          const r = await fetch(`${API_BASE}/api/todos/${encodeURIComponent(item.id)}`, {
            method: 'PATCH',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ text: nextText }),
          });
          if (r.ok) {
            const out = await r.json();
            lastTodosSignature = '';
            if (out.items) renderTodos(out.items);
            return;
          }
        }
        lastTodosSignature = '';
        renderTodos(lastState?.todos || []);
      };
      inp.addEventListener('keydown', (ke) => {
        if (ke.key === 'Enter') finish(true);
        else if (ke.key === 'Escape') finish(false);
      });
      inp.addEventListener('blur', () => finish(true));
    });

    const delBtn = document.createElement('button');
    delBtn.className = 'mini-btn icon-act-btn sec-act';
    delBtn.dataset.tip = 'Hapus Tugas';
    delBtn.appendChild(makeTrashSvg());
    delBtn.onclick = () => {
      const key = `todo:${item.id}`;
      hiddenDeletedIds.add(key);
      lastTodosSignature = '';
      renderTodos(lastState?.todos || []);
      showUndoToast(
        'Tugas dihapus.',
        () => {
          hiddenDeletedIds.delete(key);
          lastTodosSignature = '';
          renderTodos(lastState?.todos || []);
        },
        () => {
          hiddenDeletedIds.delete(key);
          fetch(`${API_BASE}/api/todos/${encodeURIComponent(item.id)}`, { method: 'DELETE' });
        },
      );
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

  // Expanded System panel with semantic thresholds
  const cpuVal = Number(sys.cpu.usage) || 0;
  const cpuTone = cpuVal >= 85 ? 'tone-hot' : cpuVal >= 60 ? 'tone-warn' : 'tone-ok';
  metricCpu.textContent = `${sys.cpu.usage}% (${sys.cpu.threads}T)`;
  metricCpu.className = `c-val hero-val ${cpuTone}`;

  const ramVal = Number(sys.ram.usage) || 0;
  const ramTone = ramVal >= 85 ? 'tone-hot' : ramVal >= 70 ? 'tone-warn' : 'tone-ok';
  metricRam.textContent = `${sys.ram.used_gb}/${sys.ram.total_gb} GB`;
  metricRam.className = `c-val ${ramTone}`;
  barRam.style.width = `${ramVal}%`;
  barRam.className = `meter-fill ${ramTone}`;

  gpuLabel.textContent = gpu.name || 'NVIDIA GPU';
  if (gpu.sleeping) {
    metricGpu.textContent = 'Optimus Sleep';
    metricGpu.className = 'c-val';
    barGpu.style.width = '4%';
    barGpu.className = 'meter-fill cyan';
  } else if (gpu.available) {
    const gTemp = Number(gpu.temp) || 0;
    const gTone = gTemp >= 80 ? 'tone-hot' : gTemp >= 65 ? 'tone-warn' : 'tone-ok';
    metricGpu.textContent = `${gpu.temp}°C • ${gpu.usage}% • ${gpu.mem_used_mb}MB`;
    metricGpu.className = `c-val ${gTone}`;
    barGpu.style.width = `${Math.min(100, (gTemp / 90) * 100)}%`;
    barGpu.className = `meter-fill ${gTone}`;
  } else {
    metricGpu.textContent = 'Unavailable';
    metricGpu.className = 'c-val';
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
    syncRangeFill(volumeSlider);
    volumeLabel.textContent = `${data.volume.level}%`;
    volIconOn.classList.toggle('hidden', Boolean(data.volume.muted));
    volIconOff.classList.toggle('hidden', !Boolean(data.volume.muted));
  }

  // Timers & breathing warn state
  const hasTimer = timers.active && timers.active.length > 0;
  btnStopTimer.classList.toggle('hidden', !hasTimer);
  const timerWarn = Boolean(hasTimer && Number(timers.active[0].remaining_sec) <= 10);
  if (openView) {
    openView.classList.toggle('state-timer-warn', timerWarn);
    openView.classList.toggle('state-thinking', !timerWarn && isThinking);
  }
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
    playUiSound('done');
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
    if (musicRow) musicRow.classList.remove('music-idle');
    if (musicIdleLaunch) musicIdleLaunch.classList.add('hidden');
    expandedTitle.textContent = media.title;
    expandedArtist.textContent = media.album ? `${media.artist} • ${media.album}` : media.artist;
    if (coverUrl) {
      if (lastCoverVersion !== media.cover_version) {
        lastCoverVersion = media.cover_version;
        expandedCover.src = coverUrl;
        if (coverBox) {
          coverBox.classList.remove('cover-pop');
          void coverBox.offsetWidth;
          coverBox.classList.add('cover-pop');
        }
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
    const src = media.lyrics_source || '';
    lyricsSyncBadge.textContent = isVideo
      ? 'Video'
      : src === 'ai_whisper'
        ? 'AI Live'
        : src === 'netease'
          ? 'NetEase LRC'
          : src === 'custom'
            ? 'Custom'
            : media.has_synced_lyrics
              ? 'Synced LRC'
              : media.has_plain_lyrics
                ? 'Plain'
                : 'Music';
    lyricsSyncBadge.classList.toggle('video', isVideo);
    lyricPrev.textContent = media.prev_lyric || '';
    const nextLyricTxt = media.current_lyric || `♪ ${media.title} ♪`;
    if (lyricCurr.textContent !== nextLyricTxt) {
      lyricCurr.textContent = nextLyricTxt;
      lyricCurr.classList.remove('lyric-enter', 'lyric-marquee');
      void lyricCurr.offsetWidth;
      lyricCurr.classList.add('lyric-enter');
      if (lyricCurr.scrollWidth > lyricCurr.clientWidth + 4) {
        lyricCurr.classList.add('lyric-marquee');
      }
    }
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
    if (musicRow) musicRow.classList.add('music-idle');
    if (musicIdleLaunch) musicIdleLaunch.classList.remove('hidden');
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
    if (aiOfflineBanner) {
      aiOfflineBanner.classList.toggle('hidden', Boolean(data.ollama.online));
    }
    if (data.ollama.online && data.ollama.active_model) {
      ollamaBadge.classList.add('ready');
      ollamaBadge.textContent = data.ollama.active_model;
      ollamaBadge.dataset.tip = `Terpasang: ${availableOllamaModels.join(', ')} (klik untuk ganti)`;
    } else if (data.ollama.online) {
      ollamaBadge.classList.add('empty');
      ollamaBadge.textContent = 'No Model';
      ollamaBadge.dataset.tip = 'Ollama aktif, jalankan: ollama pull qwen3:4b';
    } else {
      ollamaBadge.classList.add('offline');
      ollamaBadge.textContent = 'Offline';
      ollamaBadge.dataset.tip = 'Ollama belum aktif di 127.0.0.1:11434';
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
    if (coverGlow && media.active && media.is_playing) {
      const bass = Math.min(1, ((Number(bands[0] || 0) + Number(bands[1] || 0)) * 0.5));
      coverGlow.style.opacity = (0.55 + bass * 0.45).toFixed(2);
      coverGlow.style.transform = `scale(${(1 + bass * 0.09).toFixed(3)})`;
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

  const ambMode = (data.settings || {}).ambient_idle_mode || 'off';
  const showAmbient = mode === 'bar' && ambMode === 'weather' && Boolean(data.weather && data.weather.label) && !presMode;
  if (showAmbient) {
    if (handleWeatherIcon) {
      const desc = String(data.weather.desc || '').toLowerCase();
      const isRain = desc.includes('rain') || desc.includes('drizzle') || desc.includes('storm');
      const isCloud = desc.includes('cloud') || desc.includes('overcast') || desc.includes('mist');
      handleWeatherIcon.innerHTML = isRain
        ? '<svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M4 14.9A7 7 0 1 1 15.71 8h1.79a4.5 4.5 0 0 1 2.5 8.24"/><path d="M8 19v2"/><path d="M12 19v2"/><path d="M16 19v2"/></svg>'
        : isCloud
          ? '<svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><path d="M17.5 19H9a7 7 0 1 1 6.71-9h1.79a4.5 4.5 0 1 1 0 9Z"/></svg>'
          : '<svg viewBox="0 0 24 24" width="11" height="11" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/></svg>';
      handleWeatherIcon.classList.remove('hidden');
    }
    handleAmbient.textContent = String(data.weather.label);
    handleAmbient.classList.remove('hidden');
    handlePill.classList.add('ambient-active');
  } else {
    if (handleWeatherIcon) handleWeatherIcon.classList.add('hidden');
    handleAmbient.classList.add('hidden');
    handlePill.classList.remove('ambient-active');
  }

  if (handleAmbientProgress) {
    if (hasTimer && timers.active[0]?.total_seconds > 0) {
      const pct = Math.max(0, Math.min(100, (1 - timers.active[0].remaining_sec / timers.active[0].total_seconds) * 100));
      handleAmbientProgress.style.width = `${pct.toFixed(1)}%`;
      handleAmbientProgress.classList.remove('hidden');
    } else {
      handleAmbientProgress.classList.add('hidden');
    }
  }

  const fsHide = Boolean((data.settings || {}).fullscreen_autohide && data.fullscreen && mode !== 'open');
  shell.classList.toggle('fs-hidden', fsHide);
  if (!fsHide) shell.classList.remove('fs-reveal');
  syncWindowFootprint(fsHide);
  document.body.classList.toggle('low-fx', Boolean(data.fullscreen || (gpu.usage >= 55)));

  if (data.volume && data.volume.ok) lastVolLevel = Number(data.volume.level) || 50;
  if (data.brightness && data.brightness.available && !isDraggingBright) {
    lastBright = Number(data.brightness.level) || 80;
    brightSlider.value = String(lastBright);
    syncRangeFill(brightSlider);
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

const DEFAULT_ACCENT_MAP = {
  cyan: ['#22d3ee', '34, 211, 238', '#67e8f9'],
  indigo: ['#818cf8', '129, 140, 248', '#c7d2fe'],
  emerald: ['#10b981', '16, 185, 129', '#6ee7b7'],
  rose: ['#fb7185', '251, 113, 133', '#fda4af'],
  amber: ['#f59e0b', '245, 158, 11', '#fde68a'],
};

function applyThemeAndAccentSettings(cfg) {
  document.body.dataset.theme = cfg.ui_theme || 'obsidian';
  document.body.dataset.scale = cfg.ui_scale || 'normal';
  const op = Math.max(0.70, Math.min(0.98, Number(cfg.ui_opacity ?? 0.91)));
  document.body.style.setProperty('--bg-alpha', String(op));
  if (setTheme) setTheme.value = cfg.ui_theme || 'obsidian';
  if (setScale) setScale.value = cfg.ui_scale || 'normal';
  if (setAccent) setAccent.value = cfg.default_accent || 'cyan';
  if (setOpacity) {
    setOpacity.value = String(Math.round(op * 100));
    syncRangeFill(setOpacity);
  }
  if (setOpacityVal) setOpacityVal.textContent = `${Math.round(op * 100)}%`;
  if (setUiSounds) setUiSounds.checked = Boolean(cfg.ui_sounds);

  if (!currentAlbumAccent) {
    const pal = DEFAULT_ACCENT_MAP[cfg.default_accent || 'cyan'] || DEFAULT_ACCENT_MAP.cyan;
    const root = document.documentElement;
    root.style.setProperty('--album-accent', pal[0]);
    root.style.setProperty('--album-accent-rgb', pal[1]);
    root.style.setProperty('--album-accent-light', pal[2]);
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
  applyThemeAndAccentSettings(cfg);
  setLang.value = cfg.language || 'id';
  if (setMonitor.options.length > 0) {
    setMonitor.value = String(cfg.monitor_index || 0);
  }
  setAmbient.value = cfg.ambient_idle_mode === 'weather' ? 'weather' : 'off';
  setAutohide.checked = Boolean(cfg.fullscreen_autohide);
  setPres.checked = Boolean(cfg.presentation_mode);
  setTtsEngine.value = cfg.tts_engine || 'edge';
  if (setWhisperModel) setWhisperModel.value = cfg.whisper_model || 'small';
  if (setWhisperLang) setWhisperLang.value = cfg.whisper_language || 'id';
  if (setVoiceAutostop) setVoiceAutostop.checked = cfg.voice_auto_stop !== false;
  if (setMicDevice) refreshMicDevices(cfg.mic_device_id || '');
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
    const pct = Math.round(Number(d.used_pct) || 0);
    if (d.total_gb) {
      const used = d.used_gb !== undefined ? d.used_gb : Math.max(0, Number(d.total_gb) - Number(d.free_gb || 0)).toFixed(0);
      val.textContent = `${used}/${d.total_gb} GB · ${pct}%`;
    } else {
      val.textContent = `${d.free_gb} GB bebas`;
    }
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
    renderEmptyState(totpList, 'Belum ada akun 2FA tersimpan.');
    return;
  }
  for (const item of codes) {
    const row = document.createElement('div');
    row.className = 'totp-row';
    const lbl = document.createElement('span');
    lbl.textContent = item.label;

    const remSec = Math.max(0, Math.min(30, Number(item.remaining_sec) || 0));
    const circ = 50.27;
    const offset = circ * (1 - remSec / 30);
    const ringSvg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    ringSvg.setAttribute('viewBox', '0 0 20 20');
    ringSvg.setAttribute('class', 'totp-ring-svg');
    const cBg = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    cBg.setAttribute('cx', '10');
    cBg.setAttribute('cy', '10');
    cBg.setAttribute('r', '8');
    cBg.setAttribute('class', 'totp-ring-bg');
    const cFg = document.createElementNS('http://www.w3.org/2000/svg', 'circle');
    cFg.setAttribute('cx', '10');
    cFg.setAttribute('cy', '10');
    cFg.setAttribute('r', '8');
    cFg.setAttribute('stroke-dasharray', String(circ));
    cFg.setAttribute('stroke-dashoffset', offset.toFixed(2));
    cFg.setAttribute('class', `totp-ring-fg ${remSec <= 6 ? 'urgent' : ''}`);
    ringSvg.append(cBg, cFg);

    const code = document.createElement('span');
    code.className = 'totp-code';
    code.textContent = `${item.code}`;
    const copyBtn = document.createElement('button');
    copyBtn.className = 'mini-btn';
    copyBtn.textContent = 'Copy';
    copyBtn.onclick = () => {
      ipcRenderer.send('copy-text', item.code);
      setCaptionOverride(`2FA ${item.label} disalin.`);
    };
    const delBtn = document.createElement('button');
    delBtn.className = 'mini-btn icon-act-btn sec-act';
    delBtn.appendChild(makeTrashSvg());
    delBtn.onclick = async () => {
      await fetch(`${API_BASE}/api/security/totp/${encodeURIComponent(item.id)}`, { method: 'DELETE' });
      lastTotpSig = '';
    };
    row.append(lbl, code, ringSvg, copyBtn, delBtn);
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

function syncDrawerScrim() {
  if (!drawerScrim) return;
  const anyOpen = !settingsDrawer.classList.contains('hidden') || !omniPalette.classList.contains('hidden');
  drawerScrim.classList.toggle('hidden', !anyOpen);
}

function closeAllDrawers() {
  const openDrawers = [settingsDrawer, omniPalette].filter((d) => d && !d.classList.contains('hidden'));
  if (openDrawers.length === 0) {
    syncDrawerScrim();
    return;
  }
  openDrawers.forEach((d) => d.classList.add('closing'));
  setTimeout(() => {
    openDrawers.forEach((d) => {
      d.classList.remove('closing');
      d.classList.add('hidden');
    });
    syncDrawerScrim();
  }, 150);
}

if (drawerScrim) {
  drawerScrim.addEventListener('click', closeAllDrawers);
}

btnSettings.addEventListener('click', (e) => {
  e.stopPropagation();
  omniPalette.classList.add('hidden');
  settingsDrawer.classList.toggle('hidden');
  syncDrawerScrim();
  if (!settingsDrawer.classList.contains('hidden')) {
    refreshMicDevices((lastState?.settings || {}).mic_device_id || '');
  }
});
btnCloseSettings.addEventListener('click', () => {
  settingsDrawer.classList.add('hidden');
  syncDrawerScrim();
});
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

async function loadDesktopSkinsPanel() {
  if (!desktopSkinsList) return;
  try {
    const r = await fetch(`${API_BASE}/api/skins`);
    const data = await r.json();
    const skins = data.skins || [];
    if (skinsCountLbl) skinsCountLbl.textContent = `${skins.length} skin`;

    const clockSkin = skins.find((s) => s.supports_clock_format);
    if (clockSkin) {
      lastSkinShowSeconds = Boolean(clockSkin.show_seconds);
      document.querySelectorAll('[data-skin-fmt]').forEach((b) => {
        b.classList.toggle('active', b.dataset.skinFmt === clockSkin.clock_format);
      });
      document.querySelectorAll('[data-skin-font]').forEach((b) => {
        b.classList.toggle('active', b.dataset.skinFont === (clockSkin.clock_font || 'aquatico'));
      });
      if (btnSkinSeconds) btnSkinSeconds.classList.toggle('active', lastSkinShowSeconds);
      if (skinGlobalText) skinGlobalText.value = clockSkin.text_color || '#ffffff';
      if (skinGlobalAccent) skinGlobalAccent.value = clockSkin.accent_color || '#38bdf8';
    }

    desktopSkinsList.replaceChildren();
    for (const skin of skins) {
      const row = document.createElement('div');
      row.className = 'rm-skin-row';

      const top = document.createElement('div');
      top.className = 'rm-skin-top';

      const name = document.createElement('span');
      name.className = 'rm-skin-name';
      name.textContent = skin.name;
      name.title = skin.description || skin.id;

      const posSel = document.createElement('select');
      posSel.className = 'setting-select rm-pos-select';
      posSel.innerHTML = [
        ['', 'Posisi...'],
        ['top_left', 'Kiri Atas'],
        ['top_right', 'Kanan Atas'],
        ['center', 'Tengah'],
        ['bottom_left', 'Kiri Bawah'],
        ['bottom_right', 'Kanan Bawah'],
      ].map(([v, t]) => `<option value="${v}">${t}</option>`).join('');
      posSel.addEventListener('change', async () => {
        if (!posSel.value) return;
        await fetch(`${API_BASE}/api/skins/move-preset`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ id: skin.id, preset: posSel.value }),
        });
        posSel.value = '';
        ipcRenderer.send('skins-sync');
        await loadDesktopSkinsPanel();
      });

      const lockBtn = document.createElement('button');
      lockBtn.className = `mini-btn ${skin.click_through ? 'active' : ''}`;
      lockBtn.textContent = skin.click_through ? 'Terkunci' : 'Kunci';
      lockBtn.title = 'Click-Through: klik tembus ke wallpaper';
      lockBtn.addEventListener('click', async () => {
        await updateSkinPatch(skin.id, { click_through: !skin.click_through });
      });

      const togBtn = document.createElement('button');
      togBtn.className = `mini-btn ${skin.active ? 'active' : ''}`;
      togBtn.textContent = skin.active ? 'Aktif' : 'Mati';
      togBtn.addEventListener('click', async () => {
        await updateSkinPatch(skin.id, { active: !skin.active });
      });

      top.append(name, posSel, lockBtn, togBtn);

      const sub = document.createElement('div');
      sub.className = 'rm-skin-sub';

      const scaleLbl = document.createElement('span');
      scaleLbl.className = 'time-label';
      scaleLbl.textContent = `Skala ${Number(skin.scale || 1).toFixed(2)}x`;

      const scaleSlider = document.createElement('input');
      scaleSlider.type = 'range';
      scaleSlider.className = 'rm-skin-scale';
      scaleSlider.min = '0.5';
      scaleSlider.max = '1.8';
      scaleSlider.step = '0.05';
      scaleSlider.value = String(skin.scale || 1.0);
      scaleSlider.addEventListener('input', () => {
        scaleLbl.textContent = `Skala ${Number(scaleSlider.value).toFixed(2)}x`;
      });
      scaleSlider.addEventListener('change', async () => {
        await updateSkinPatch(skin.id, { scale: Number(scaleSlider.value) });
      });

      const topBtn = document.createElement('button');
      topBtn.className = `mini-btn ${skin.always_on_top ? 'active' : ''}`;
      topBtn.textContent = skin.always_on_top ? 'Selalu Atas' : 'Wallpaper';
      topBtn.title = 'Mode Wallpaper (di belakang app) vs Selalu di Atas';
      topBtn.addEventListener('click', async () => {
        await updateSkinPatch(skin.id, { always_on_top: !skin.always_on_top });
      });

      sub.append(scaleLbl, scaleSlider, topBtn);
      row.append(top, sub);
      desktopSkinsList.appendChild(row);
    }
  } catch (err) {
    showToast('Gagal memuat daftar desktop skins.', 2000);
  }
}

async function updateSkinPatch(id, patch) {
  await fetch(`${API_BASE}/api/skins/update`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ id, patch }),
  });
  ipcRenderer.send('skins-sync');
  await loadDesktopSkinsPanel();
}

async function applyGlobalSkinPatch(patch) {
  await fetch(`${API_BASE}/api/skins/global`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ patch }),
  });
  ipcRenderer.send('skins-sync');
  await loadDesktopSkinsPanel();
}

if (btnSkinsFolder) {
  btnSkinsFolder.addEventListener('click', () => {
    fetch(`${API_BASE}/api/skins/open-folder`, { method: 'POST' });
    showToast('Folder skins/ dibuka — taruh folder skin baru di sini lalu klik Scan.', 2800);
  });
}
if (btnSkinsScan) {
  btnSkinsScan.addEventListener('click', async () => {
    ipcRenderer.send('skins-sync');
    await loadDesktopSkinsPanel();
    showToast('Desktop skins disegarkan.', 1600);
  });
}
document.querySelectorAll('[data-skin-fmt]').forEach((b) => {
  b.addEventListener('click', () => applyGlobalSkinPatch({ clock_format: b.dataset.skinFmt }));
});
document.querySelectorAll('[data-skin-font]').forEach((b) => {
  b.addEventListener('click', () => applyGlobalSkinPatch({ clock_font: b.dataset.skinFont }));
});
if (btnSkinSeconds) {
  btnSkinSeconds.addEventListener('click', () => applyGlobalSkinPatch({ show_seconds: !lastSkinShowSeconds }));
}

const TTB_RULE_LABELS = {
  maximized_window_appearance: 'App Maksimal',
  visible_window_appearance: 'App Terbuka',
  start_opened_appearance: 'Start Menu',
  search_opened_appearance: 'Search',
  task_view_opened_appearance: 'Task View',
  battery_saver_appearance: 'Hemat Daya',
};

function renderTaskbarPanel(st) {
  if (!st) return;
  lastTtbState = st;
  if (ttbStatusPill) {
    const activeRuleLabel = st.active_rule && TTB_RULE_LABELS[st.active_rule]
      ? ` · ${TTB_RULE_LABELS[st.active_rule]}`
      : '';
    ttbStatusPill.textContent = st.installed
      ? (st.running ? `Aktif${activeRuleLabel}` : 'Mati')
      : 'Native DLL belum ada';
    ttbStatusPill.classList.toggle('on', Boolean(st.running));
  }
  if (btnTtbEngine) {
    btnTtbEngine.textContent = st.running ? 'Matikan' : 'Nyalakan';
    btnTtbEngine.classList.toggle('active', Boolean(st.running));
  }
  if (btnTtbStartup) btnTtbStartup.classList.toggle('active', Boolean(st.startup_enabled));

  const d = st.desktop || {};
  document.querySelectorAll('[data-ttb-accent]').forEach((b) => {
    b.classList.toggle('active', b.dataset.ttbAccent === d.accent);
  });
  if (ttbColor && d.rgb) ttbColor.value = d.rgb;
  if (ttbAlpha && d.alpha !== undefined) {
    ttbAlpha.value = String(d.alpha);
    if (ttbAlphaLbl) ttbAlphaLbl.textContent = `${d.alpha}%`;
  }
  if (btnTtbLine) btnTtbLine.classList.toggle('active', Boolean(d.show_line));

  if (ttbRulesList) {
    ttbRulesList.replaceChildren();
    const rules = st.rules || {};
    for (const [key, label] of Object.entries(TTB_RULE_LABELS)) {
      const rule = rules[key] || { enabled: false, accent: 'clear' };
      const item = document.createElement('div');
      item.className = 'ttb-rule-item';

      const tog = document.createElement('button');
      tog.className = `mini-btn ${rule.enabled ? 'active' : ''}`;
      tog.textContent = label;
      tog.title = 'Aktifkan/Matikan aturan ini';
      tog.addEventListener('click', () => patchTaskbarSettings({ rules: { [key]: { enabled: !rule.enabled } } }));

      const sel = document.createElement('select');
      sel.className = 'setting-select rm-pos-select';
      sel.innerHTML = ['clear', 'blur', 'acrylic', 'opaque', 'normal']
        .map((a) => `<option value="${a}" ${rule.accent === a ? 'selected' : ''}>${a}</option>`)
        .join('');
      sel.addEventListener('change', () => patchTaskbarSettings({ rules: { [key]: { accent: sel.value } } }));

      item.append(tog, sel);
      ttbRulesList.appendChild(item);
    }
  }
}

async function loadTaskbarPanel() {
  if (!ttbRulesList) return;
  try {
    const r = await fetch(`${API_BASE}/api/taskbar/status`);
    const st = await r.json();
    renderTaskbarPanel(st);
  } catch {
    showToast('Gagal memuat pengaturan Taskbar.', 2000);
  }
}

async function patchTaskbarSettings(patch) {
  const r = await fetch(`${API_BASE}/api/taskbar/update`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ patch }),
  });
  const out = await r.json();
  if (out.ok === false && out.error) showToast(out.error, 2600);
  if (out.status) renderTaskbarPanel(out.status);
  else if (out.desktop) renderTaskbarPanel(out);
}

if (btnTtbEngine) {
  btnTtbEngine.addEventListener('click', async () => {
    const next = !(lastTtbState && lastTtbState.running);
    const r = await fetch(`${API_BASE}/api/taskbar/running`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled: next }),
    });
    const out = await r.json();
    if (out.ok === false && out.error) showToast(out.error, 2600);
    if (out.status) renderTaskbarPanel(out.status);
    else await loadTaskbarPanel();
  });
}
if (btnTtbStartup) {
  btnTtbStartup.addEventListener('click', async () => {
    const next = !(lastTtbState && lastTtbState.startup_enabled);
    const r = await fetch(`${API_BASE}/api/taskbar/startup`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled: next }),
    });
    const out = await r.json();
    if (out.status) renderTaskbarPanel(out.status);
    else await loadTaskbarPanel();
  });
}
document.querySelectorAll('[data-ttb-accent]').forEach((b) => {
  b.addEventListener('click', () => patchTaskbarSettings({ desktop: { accent: b.dataset.ttbAccent } }));
});
if (ttbColor) {
  ttbColor.addEventListener('change', () => patchTaskbarSettings({ desktop: { rgb: ttbColor.value } }));
}
if (ttbAlpha) {
  ttbAlpha.addEventListener('input', () => {
    if (ttbAlphaLbl) ttbAlphaLbl.textContent = `${ttbAlpha.value}%`;
  });
  ttbAlpha.addEventListener('change', () => patchTaskbarSettings({ desktop: { alpha: Number(ttbAlpha.value) } }));
}
if (btnTtbLine) {
  btnTtbLine.addEventListener('click', () => {
    const cur = Boolean(lastTtbState?.desktop?.show_line);
    patchTaskbarSettings({ desktop: { show_line: !cur } });
  });
}

function renderWallpaperPanel(st) {
  if (!st) return;
  lastWpState = st;
  if (wpStatusPill) {
    let text = 'Mati';
    let isActive = false;
    if (st.enabled) {
      if (st.paused && st.pause_reason === 'fullscreen') {
        text = 'Jeda (App Penuh)';
      } else if (st.paused && st.pause_reason === 'battery') {
        text = 'Jeda (Hemat Daya)';
      } else {
        text = 'Aktif';
        isActive = true;
      }
    }
    wpStatusPill.textContent = text;
    wpStatusPill.classList.toggle('on', isActive);
  }
  if (btnWpEngine) {
    btnWpEngine.textContent = st.enabled ? 'Matikan' : 'Nyalakan';
    btnWpEngine.classList.toggle('active', Boolean(st.enabled));
  }
  if (btnWpStartup) btnWpStartup.classList.toggle('active', Boolean(st.startup_enabled));
  if (wpSpeed && st.speed !== undefined) {
    wpSpeed.value = String(st.speed);
    if (wpSpeedLbl) wpSpeedLbl.textContent = `${Number(st.speed).toFixed(2)}x`;
  }
  if (btnWpMute) {
    btnWpMute.textContent = st.muted ? 'Bisukan' : 'Suara';
    btnWpMute.classList.toggle('active', !st.muted);
  }
  if (wpVolume && st.volume !== undefined) {
    wpVolume.value = String(st.volume);
    if (wpVolumeLbl) wpVolumeLbl.textContent = `${st.volume}%`;
  }
  document.querySelectorAll('[data-wp-fit]').forEach((b) => {
    b.classList.toggle('active', b.dataset.wpFit === st.fit);
  });
  if (wpDim && st.dim !== undefined) {
    wpDim.value = String(st.dim);
    if (wpDimLbl) wpDimLbl.textContent = `${st.dim}%`;
  }
  if (wpPosX && st.pos_x !== undefined) wpPosX.value = String(st.pos_x);
  if (wpPosY && st.pos_y !== undefined) wpPosY.value = String(st.pos_y);
  if (wpPosLbl && st.pos_x !== undefined && st.pos_y !== undefined) {
    wpPosLbl.textContent = `${st.pos_x}%·${st.pos_y}%`;
  }
  if (btnWpPauseFull) btnWpPauseFull.classList.toggle('active', Boolean(st.pause_on_fullscreen));
  if (btnWpPauseBatt) btnWpPauseBatt.classList.toggle('active', Boolean(st.pause_on_battery));

  if (wpMediaList) {
    const items = Array.isArray(st.items) ? st.items : [];
    if (wpCountLbl) wpCountLbl.textContent = `${items.length} media`;
    wpMediaList.replaceChildren();
    if (!items.length) {
      const empty = document.createElement('div');
      empty.className = 'mixer-empty';
      empty.textContent = 'Belum ada video/gambar. Klik + File atau taruh ke folder wallpapers/.';
      wpMediaList.appendChild(empty);
      return;
    }
    for (const item of items) {
      const row = document.createElement('div');
      row.className = `wp-item-row ${item.active ? 'active' : ''}`;

      const badge = document.createElement('span');
      badge.className = 'wp-ext-pill';
      badge.textContent = item.ext || 'MP4';

      const name = document.createElement('span');
      name.className = 'rm-skin-name';
      name.textContent = item.name || item.filename;
      name.title = item.path || '';

      const useBtn = document.createElement('button');
      useBtn.className = `mini-btn ${item.active ? 'active' : ''}`;
      useBtn.textContent = item.active ? 'Aktif' : 'Pakai';
      useBtn.addEventListener('click', () => {
        patchWallpaper({ active_path: item.path, enabled: true });
      });

      row.append(badge, name, useBtn);

      if (item.removable) {
        const rmBtn = document.createElement('button');
        rmBtn.className = 'mini-btn';
        rmBtn.textContent = 'Hapus';
        rmBtn.title = 'Hapus dari daftar (file asli tetap aman)';
        rmBtn.addEventListener('click', async () => {
          const r = await fetch(`${API_BASE}/api/wallpaper/remove`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ path: item.path, activate: false }),
          });
          const out = await r.json();
          if (out.status) renderWallpaperPanel(out.status);
          ipcRenderer.send('wallpaper-sync');
        });
        row.appendChild(rmBtn);
      }
      wpMediaList.appendChild(row);
    }
  }
}

async function loadWallpaperPanel() {
  if (!wpMediaList) return;
  try {
    const r = await fetch(`${API_BASE}/api/wallpaper/status`);
    const st = await r.json();
    renderWallpaperPanel(st);
  } catch {
    showToast('Gagal memuat status Live Wallpaper.', 2000);
  }
}

async function patchWallpaper(patch) {
  const r = await fetch(`${API_BASE}/api/wallpaper/update`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ patch }),
  });
  const out = await r.json();
  if (out.ok === false && out.error) showToast(out.error, 2400);
  if (out.status) renderWallpaperPanel(out.status);
  ipcRenderer.send('wallpaper-sync');
}

if (btnWpEngine) {
  btnWpEngine.addEventListener('click', () => {
    patchWallpaper({ enabled: !(lastWpState && lastWpState.enabled) });
  });
}
if (btnWpStartup) {
  btnWpStartup.addEventListener('click', () => {
    patchWallpaper({ startup_enabled: !(lastWpState && lastWpState.startup_enabled) });
  });
}
if (btnWpPick) {
  btnWpPick.addEventListener('click', async () => {
    const filePath = await ipcRenderer.invoke('wallpaper-pick-file');
    if (!filePath) return;
    const r = await fetch(`${API_BASE}/api/wallpaper/add`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ path: filePath, activate: true }),
    });
    const out = await r.json();
    if (out.ok === false && out.error) showToast(out.error, 2600);
    if (out.status) renderWallpaperPanel(out.status);
    ipcRenderer.send('wallpaper-sync');
  });
}
if (btnWpFolder) {
  btnWpFolder.addEventListener('click', () => {
    fetch(`${API_BASE}/api/wallpaper/open-folder`, { method: 'POST' });
    showToast('Folder wallpapers/ dibuka — taruh video/gambar lalu klik Scan.', 2800);
  });
}
if (btnWpScan) {
  btnWpScan.addEventListener('click', async () => {
    await loadWallpaperPanel();
    ipcRenderer.send('wallpaper-sync');
    showToast('Koleksi wallpaper disegarkan.', 1500);
  });
}
if (wpSpeed) {
  wpSpeed.addEventListener('input', () => {
    if (wpSpeedLbl) wpSpeedLbl.textContent = `${Number(wpSpeed.value).toFixed(2)}x`;
  });
  wpSpeed.addEventListener('change', () => patchWallpaper({ speed: Number(wpSpeed.value) }));
}
if (btnWpMute) {
  btnWpMute.addEventListener('click', () => {
    patchWallpaper({ muted: !(lastWpState && lastWpState.muted) });
  });
}
if (wpVolume) {
  wpVolume.addEventListener('input', () => {
    if (wpVolumeLbl) wpVolumeLbl.textContent = `${wpVolume.value}%`;
  });
  wpVolume.addEventListener('change', () => patchWallpaper({ volume: Number(wpVolume.value) }));
}
document.querySelectorAll('[data-wp-fit]').forEach((b) => {
  b.addEventListener('click', () => patchWallpaper({ fit: b.dataset.wpFit }));
});
if (wpDim) {
  wpDim.addEventListener('input', () => {
    if (wpDimLbl) wpDimLbl.textContent = `${wpDim.value}%`;
  });
  wpDim.addEventListener('change', () => patchWallpaper({ dim: Number(wpDim.value) }));
}
const syncPosSliders = () => {
  if (wpPosLbl && wpPosX && wpPosY) wpPosLbl.textContent = `${wpPosX.value}%·${wpPosY.value}%`;
};
if (wpPosX) {
  wpPosX.addEventListener('input', syncPosSliders);
  wpPosX.addEventListener('change', () => patchWallpaper({ pos_x: Number(wpPosX.value) }));
}
if (wpPosY) {
  wpPosY.addEventListener('input', syncPosSliders);
  wpPosY.addEventListener('change', () => patchWallpaper({ pos_y: Number(wpPosY.value) }));
}
if (btnWpPauseFull) {
  btnWpPauseFull.addEventListener('click', () => {
    patchWallpaper({ pause_on_fullscreen: !(lastWpState && lastWpState.pause_on_fullscreen) });
  });
}
if (btnWpPauseBatt) {
  btnWpPauseBatt.addEventListener('click', () => {
    patchWallpaper({ pause_on_battery: !(lastWpState && lastWpState.pause_on_battery) });
  });
}
if (skinGlobalText) skinGlobalText.addEventListener('change', () => applyGlobalSkinPatch({ text_color: skinGlobalText.value }));
if (skinGlobalAccent) skinGlobalAccent.addEventListener('change', () => applyGlobalSkinPatch({ accent_color: skinGlobalAccent.value }));
document.querySelectorAll('[data-skin-preset]').forEach((b) => {
  b.addEventListener('click', () => {
    const [tc, ac] = String(b.dataset.skinPreset || '').split('|');
    if (tc && ac) applyGlobalSkinPatch({ text_color: tc, accent_color: ac });
  });
});

function renderTrayPanel(data) {
  if (!trayAppsList || !data) return;
  if (traySummaryLbl) {
    traySummaryLbl.textContent = `${data.safe_count || 0} aman (${Number(data.safe_ram_mb || 0).toFixed(0)} MB) • ${data.total_count || 0} tray`;
  }
  if (btnTrayBoostAll) {
    btnTrayBoostAll.disabled = !(data.safe_count > 0);
  }
  trayAppsList.replaceChildren();
  const items = Array.isArray(data.items) ? data.items : [];
  if (!items.length) {
    const emp = document.createElement('div');
    emp.className = 'mixer-empty';
    emp.textContent = 'Tidak ada aplikasi background tray terdeteksi.';
    trayAppsList.appendChild(emp);
    return;
  }
  for (const item of items) {
    const row = document.createElement('div');
    row.className = 'culprit-row';

    const lbl = document.createElement('span');
    lbl.className = 'tray-app-name';
    lbl.textContent = item.display_name || item.process_name;
    lbl.title = `${item.exe_path || ''}\n${item.protection_reason || ''}`;

    const ram = document.createElement('span');
    ram.className = 'tray-ram-pill';
    ram.textContent = `${Number(item.memory_mb || 0).toFixed(0)} MB`;

    row.append(lbl, ram);

    if (item.is_system_locked) {
      const sysBadge = document.createElement('span');
      sysBadge.className = 'tray-scope-badge';
      sysBadge.textContent = 'Sistem';
      row.appendChild(sysBadge);
    } else {
      const protBtn = document.createElement('button');
      protBtn.className = `mini-btn ${item.is_protected ? 'active' : ''}`;
      protBtn.textContent = item.is_protected ? 'Dilindungi' : 'Lindungi';
      protBtn.title = item.protection_reason || '';
      protBtn.onclick = async () => {
        const pr = await fetch(`${API_BASE}/api/tray/protect`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ key: item.key, protected: !item.is_protected }),
        });
        const out = await pr.json();
        if (out.ok) renderTrayPanel(out);
      };

      const closeBtn = document.createElement('button');
      closeBtn.className = 'mini-btn';
      closeBtn.textContent = 'Tutup';
      closeBtn.disabled = Boolean(item.is_protected);
      closeBtn.onclick = async () => {
        closeBtn.disabled = true;
        const cr = await fetch(`${API_BASE}/api/tray/close`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ key: item.key, exe_path: item.exe_path || '' }),
        });
        const out = await cr.json();
        if (out.ok) {
          showToast(`${out.closed_name || item.display_name} ditutup (~${out.freed_mb} MB).`, 2000);
          renderTrayPanel(out);
        } else {
          showToast(out.error || 'Gagal menutup app.', 2200);
          closeBtn.disabled = false;
        }
      };

      row.append(protBtn, closeBtn);
    }

    trayAppsList.appendChild(row);
  }
}

async function loadTrayPanel() {
  if (!trayAppsList) return;
  try {
    const r = await fetch(`${API_BASE}/api/tray/apps`);
    renderTrayPanel(await r.json());
  } catch {
    showToast('Gagal memuat daftar Tray.', 2000);
  }
}

function renderStartupList(items) {
  if (!startupList) return;
  const list = Array.isArray(items) ? items : [];
  const activeUser = list.filter((i) => !i.is_system_locked && i.enabled).length;
  const totalUser = list.filter((i) => !i.is_system_locked).length;
  if (startupSummaryLbl) {
    startupSummaryLbl.textContent = `${activeUser}/${totalUser} startup user aktif`;
  }
  startupList.replaceChildren();
  for (const item of list) {
    const row = document.createElement('div');
    row.className = 'culprit-row';

    const scope = document.createElement('span');
    scope.className = 'tray-scope-badge';
    scope.textContent = item.scope_label || 'HKCU';

    const lbl = document.createElement('span');
    lbl.className = 'tray-app-name';
    lbl.textContent = item.display_name || item.name;
    lbl.title = item.command || '';

    row.append(scope, lbl);

    if (item.is_system_locked) {
      const lockBadge = document.createElement('span');
      lockBadge.className = 'tray-scope-badge';
      lockBadge.textContent = 'Sistem';
      row.appendChild(lockBadge);
    } else {
      const btn = document.createElement('button');
      btn.className = `mini-btn ${item.enabled ? 'active' : ''}`;
      btn.textContent = item.enabled ? 'Aktif' : 'Nonaktif';
      if (item.requires_admin && !item.toggleable) {
        btn.title = 'Membutuhkan mode Administrator (HKLM)';
      }
      btn.onclick = async () => {
        const next = !item.enabled;
        const tr = await fetch(`${API_BASE}/api/hardware/startup/toggle`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            name: item.name,
            enabled: next,
            scope: item.scope || '',
            command: item.command || '',
          }),
        });
        const res = await tr.json();
        if (res.ok) {
          item.enabled = next;
          btn.classList.toggle('active', next);
          btn.textContent = next ? 'Aktif' : 'Nonaktif';
          await loadStartupPanel();
        } else if (res.error) {
          showToast(res.error, 2400);
        }
      };
      row.appendChild(btn);
    }
    startupList.appendChild(row);
  }
}

async function loadStartupPanel() {
  if (!startupList) return;
  try {
    const r = await fetch(`${API_BASE}/api/hardware/startup`);
    const data = await r.json();
    renderStartupList(data.items || []);
  } catch {
    showToast('Gagal memuat daftar Startup.', 2000);
  }
}

if (btnLoadTray) {
  btnLoadTray.addEventListener('click', async () => {
    if (!trayPanel) return;
    const hidden = trayPanel.classList.toggle('hidden');
    btnLoadTray.classList.toggle('active', !hidden);
    if (!hidden) await loadTrayPanel();
  });
}

if (btnTrayBoostAll) {
  btnTrayBoostAll.addEventListener('click', () => runTrayBoost(btnTrayBoostAll));
}

if (btnLoadStartup) {
  btnLoadStartup.addEventListener('click', async () => {
    if (!startupPanel) return;
    const hidden = startupPanel.classList.toggle('hidden');
    btnLoadStartup.classList.toggle('active', !hidden);
    if (!hidden) await loadStartupPanel();
  });
}

if (btnStartupAllOff) {
  btnStartupAllOff.addEventListener('click', async () => {
    const r = await fetch(`${API_BASE}/api/hardware/startup/toggle-all`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled: false }),
    });
    const out = await r.json();
    if (out.ok) {
      renderStartupList(out.items || []);
      showToast(`${out.changed || 0} startup user dinonaktifkan.`, 2000);
    }
  });
}

if (btnStartupAllOn) {
  btnStartupAllOn.addEventListener('click', async () => {
    const r = await fetch(`${API_BASE}/api/hardware/startup/toggle-all`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled: true }),
    });
    const out = await r.json();
    if (out.ok) {
      renderStartupList(out.items || []);
      showToast(`${out.changed || 0} startup user diaktifkan.`, 2000);
    }
  });
}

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
if (setWhisperModel) {
  setWhisperModel.addEventListener('change', () => {
    saveSettingsPatch({ whisper_model: setWhisperModel.value });
    setCaptionOverride(`Model Whisper: ${setWhisperModel.value}`, 2600);
  });
}
if (setWhisperLang) {
  setWhisperLang.addEventListener('change', () => saveSettingsPatch({ whisper_language: setWhisperLang.value }));
}
if (setMicDevice) {
  setMicDevice.addEventListener('change', () => saveSettingsPatch({ mic_device_id: setMicDevice.value }));
}
if (setVoiceAutostop) {
  setVoiceAutostop.addEventListener('change', () => saveSettingsPatch({ voice_auto_stop: setVoiceAutostop.checked }));
}
setFollowup.addEventListener('change', () => saveSettingsPatch({ tts_followup: setFollowup.checked }));
setWakeword.addEventListener('change', () => saveSettingsPatch({ wake_word_enabled: setWakeword.checked }));
setRoaming.addEventListener('change', () => saveSettingsPatch({ roaming_enabled: setRoaming.checked }));
if (setWeatherCity) {
  setWeatherCity.addEventListener('change', () => {
    const city = setWeatherCity.value.trim();
    if (city) saveSettingsPatch({ weather_city: city });
  });
}

function loadActiveThemeSection(secId) {
  const activeSec = secId || document.querySelector('.theme-subtab.active')?.dataset.themeSec || 'theme-sec-skins';
  if (activeSec === 'theme-sec-skins') loadDesktopSkinsPanel();
  if (activeSec === 'theme-sec-taskbar') loadTaskbarPanel();
  if (activeSec === 'theme-sec-wallpaper') loadWallpaperPanel();
}

document.querySelectorAll('[data-sys-sub]').forEach((btn) => {
  btn.addEventListener('click', () => {
    const target = btn.dataset.sysSub;
    const panel = btn.closest('.tab-panel');
    if (!panel) return;
    panel.querySelectorAll('[data-sys-sub]').forEach((b) => b.classList.toggle('active', b === btn));
    panel.querySelectorAll('.sys-subview').forEach((v) => v.classList.toggle('active', v.id === target));
    if (target === 'sys-sub-theme') loadActiveThemeSection();
  });
});

document.querySelectorAll('[data-theme-sec]').forEach((btn) => {
  btn.addEventListener('click', () => {
    const target = btn.dataset.themeSec;
    document.querySelectorAll('[data-theme-sec]').forEach((b) => b.classList.toggle('active', b === btn));
    document.querySelectorAll('.theme-pane').forEach((p) => p.classList.toggle('active', p.id === target));
    loadActiveThemeSection(target);
  });
});

document.querySelectorAll('[data-subtab]').forEach((btn) => {
  btn.addEventListener('click', () => {
    const target = btn.dataset.subtab;
    const panel = btn.closest('.tab-panel');
    if (!panel) return;
    panel.querySelectorAll('[data-subtab]').forEach((b) => b.classList.toggle('active', b === btn));
    panel.querySelectorAll('.sys-subview').forEach((v) => v.classList.toggle('active', v.id === target));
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
  syncDrawerScrim();
  omniSelectedIdx = 0;
  setTimeout(() => {
    omniInput.focus();
    runOmniSearch(omniInput.value);
  }, 40);
}

function appendHighlightedMatch(el, text, q) {
  const str = String(text || '');
  const needle = String(q || '').trim();
  if (!needle || needle.startsWith('/') || needle.startsWith(':')) {
    el.textContent = str;
    return;
  }
  const idx = str.toLowerCase().indexOf(needle.toLowerCase());
  if (idx < 0) {
    el.textContent = str;
    return;
  }
  el.appendChild(document.createTextNode(str.slice(0, idx)));
  const mark = document.createElement('mark');
  mark.textContent = str.slice(idx, idx + needle.length);
  el.appendChild(mark);
  el.appendChild(document.createTextNode(str.slice(idx + needle.length)));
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
    const kindMap = { calc: 'CALC', currency: 'FX', file: 'FILE', command: 'CMD', emoji: 'EMOJI' };
    items.forEach((item, idx) => {
      const row = document.createElement('div');
      row.className = `row-card omni-row ${idx === 0 ? 'selected' : ''}`;
      const badge = document.createElement('span');
      badge.className = 'omni-badge';
      badge.textContent = kindMap[item.kind] || String(item.kind || 'ITEM').toUpperCase().slice(0, 5);

      const main = document.createElement('div');
      main.className = 'row-main';
      const t = document.createElement('div');
      t.className = 'row-title';
      appendHighlightedMatch(t, item.title, query);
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
      row.append(badge, main, copyBtn);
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
    closeAllDrawers();
  }
});

btnOmni.addEventListener('click', (e) => {
  e.stopPropagation();
  if (omniPalette.classList.contains('hidden')) openOmniPalette();
  else {
    omniPalette.classList.add('hidden');
    syncDrawerScrim();
  }
});
btnCloseOmni.addEventListener('click', () => {
  omniPalette.classList.add('hidden');
  syncDrawerScrim();
});
omniInput.addEventListener('input', () => {
  if (omniDebounceTimer) clearTimeout(omniDebounceTimer);
  omniDebounceTimer = setTimeout(() => runOmniSearch(omniInput.value), 120);
});
window.addEventListener('keydown', (e) => {
  if ((e.ctrlKey || e.altKey) && e.key.toLowerCase() === 'k') {
    e.preventDefault();
    if (mode !== 'open') enterOpen();
    openOmniPalette();
  } else if (e.ctrlKey && !e.altKey && !e.shiftKey && /^[1-7]$/.test(e.key)) {
    const tabs = ['tab-music', 'tab-sys', 'tab-apps', 'tab-clip', 'tab-shelf', 'tab-tasks', 'tab-ai'];
    const target = tabs[Number(e.key) - 1];
    if (target) {
      e.preventDefault();
      if (mode !== 'open') enterOpen(target);
      else activateTab(target);
    }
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
  const score = Math.max(0, Math.min(100, Number(stats.focus_score ?? 100)));
  focusScoreBadge.textContent = `Skor: ${score} • ${stats.total_minutes ?? 0}m`;
  focusScoreBadge.classList.toggle('active', Boolean(stats.break_due));

  if (focusGaugeCircle && focusGaugeNum) {
    const circ = 106.8;
    focusGaugeCircle.setAttribute('stroke-dashoffset', (circ * (1 - score / 100)).toFixed(1));
    focusGaugeCircle.style.stroke = score >= 75 ? 'var(--emerald)' : score >= 50 ? 'var(--amber)' : 'var(--coral)';
    focusGaugeNum.textContent = String(Math.round(score));
  }

  const topApps = stats.top_apps || [];
  if (focusStackedBar) {
    focusStackedBar.replaceChildren();
    const totalMin = Math.max(1, topApps.reduce((acc, a) => acc + (Number(a.minutes) || 0), 0));
    const segColors = ['#38bdf8', '#10b981', '#818cf8', '#f59e0b', '#fb7185'];
    topApps.slice(0, 5).forEach((app, idx) => {
      const seg = document.createElement('div');
      seg.className = 'focus-seg';
      const pct = Math.max(4, ((Number(app.minutes) || 0) / totalMin) * 100);
      seg.style.width = `${pct.toFixed(1)}%`;
      seg.style.background = segColors[idx % segColors.length];
      seg.dataset.tip = `${app.app}: ${app.minutes} mnt`;
      focusStackedBar.appendChild(seg);
    });
  }

  focusAppsList.replaceChildren();
  for (const app of topApps) {
    const row = document.createElement('div');
    row.className = 'culprit-row';
    const av = makeAppAvatar(app.app);
    av.style.width = '18px';
    av.style.height = '18px';
    av.style.fontSize = '9px';
    const n = document.createElement('span');
    n.style.flex = '1';
    n.textContent = `${app.app} (${app.category})`;
    const m = document.createElement('span');
    m.className = 'time-label';
    m.textContent = `${app.minutes} mnt`;
    row.append(av, n, m);
    focusAppsList.appendChild(row);
  }

  countdownsList.replaceChildren();
  for (const cd of stats.countdowns || []) {
    const card = document.createElement('div');
    card.className = 'cd-card';
    const top = document.createElement('div');
    top.className = 'cd-top';
    const rem = Number(cd.remaining_sec || 0);
    const hrs = Math.max(0, Math.floor(rem / 3600));
    const days = Math.floor(hrs / 24);
    const isUrgent = rem > 0 && rem < 86400;

    const lbl = document.createElement('span');
    lbl.className = 'row-title';
    lbl.textContent = cd.title;

    const badge = document.createElement('span');
    badge.className = `cd-badge ${isUrgent || rem <= 0 ? 'urgent' : ''}`;
    badge.textContent = rem <= 0 ? 'Tiba!' : days > 0 ? `${days}h ${hrs % 24}j` : `${hrs}j ${Math.floor((rem % 3600) / 60)}m`;

    const del = document.createElement('button');
    del.className = 'mini-btn icon-act-btn';
    del.appendChild(makeTrashSvg());
    del.onclick = async () => {
      await fetch(`${API_BASE}/api/focus/countdowns/${encodeURIComponent(cd.id)}`, { method: 'DELETE' });
      lastFocusSig = '';
    };
    top.append(lbl, badge, del);

    const bar = document.createElement('div');
    bar.className = 'cd-bar';
    const fill = document.createElement('div');
    fill.className = `cd-bar-fill ${isUrgent || rem <= 0 ? 'urgent' : ''}`;
    const urgencyPct = rem <= 0 ? 100 : Math.max(8, Math.min(100, (1 - Math.min(rem, 7 * 86400) / (7 * 86400)) * 100));
    fill.style.width = `${urgencyPct.toFixed(0)}%`;
    bar.appendChild(fill);

    card.append(top, bar);
    countdownsList.appendChild(card);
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
  contextHudBar.classList.remove('mode-coding', 'mode-gaming', 'mode-meeting', 'mode-creative');
  if (!hud || hud.mode === 'default') {
    contextHudBar.classList.add('hidden');
    return;
  }
  const m = String(hud.mode || '').toLowerCase();
  if (['coding', 'gaming', 'meeting', 'creative'].includes(m)) {
    contextHudBar.classList.add(`mode-${m}`);
  }
  contextHudBadge.textContent = hud.badge || hud.mode;
  contextHudDetail.textContent = hud.detail || '';
  contextHudActions.replaceChildren();
  for (const act of hud.actions || []) {
    const btn = document.createElement('button');
    btn.className = 'mini-btn active';
    btn.textContent = act.label;
    btn.onclick = async () => {
      try {
        const r = await fetch(`${API_BASE}/api/context-hud/action`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ action: act.id }),
        });
        const out = await r.json();
        if (out.ok && act.id === 'git_refresh') {
          const g = out.git || {};
          const count = Number(g.dirty_count || 0);
          setCaptionOverride(
            g.branch
              ? `Git ${g.branch}: ${count} diubah. Disembunyikan sampai ada perubahan.`
              : 'Git dicek. Disembunyikan sampai ada perubahan.'
          );
          renderContextHud({ mode: 'default' });
          return;
        }
        setCaptionOverride(out.ok ? `${act.label} dijalankan.` : (out.error || 'Aksi gagal.'));
        lastHudSig = '';
      } catch (err) {
        setCaptionOverride('Gagal menjalankan aksi HUD.');
      }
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
  if (cntPlugins) {
    const enabledCnt = (items || []).filter((p) => p.enabled).length;
    cntPlugins.textContent = String(enabledCnt);
    cntPlugins.classList.toggle('hidden', enabledCnt === 0);
  }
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

if (window.attachSparklineHover) {
  window.attachSparklineHover(sparkCpu, (v) => `${Math.round(v)}%`);
  window.attachSparklineHover(sparkNet, (v) => `${v >= 1024 ? (v / 1024).toFixed(1) + 'M' : Math.round(v) + 'K'}`);
}

// Music 3D Cover Tilt & Idle Quick Launch
if (coverBox) {
  coverBox.addEventListener('pointermove', (e) => {
    const r = coverBox.getBoundingClientRect();
    const rx = (((e.clientY - r.top) / r.height) - 0.5) * -12;
    const ry = (((e.clientX - r.left) / r.width) - 0.5) * 12;
    coverBox.style.transform = `rotateX(${rx.toFixed(1)}deg) rotateY(${ry.toFixed(1)}deg) scale(1.03)`;
  });
  coverBox.addEventListener('pointerleave', () => {
    coverBox.style.transform = '';
  });
}

if (musicIdleLaunch) {
  musicIdleLaunch.querySelectorAll('[data-launch-url]').forEach((btn) => {
    btn.addEventListener('click', () => {
      ipcRenderer.send('open-external', btn.dataset.launchUrl);
    });
  });
}

// Gesture Guide & Appearance Settings
if (btnGestureGuide && gestureGuidePanel) {
  btnGestureGuide.addEventListener('click', () => {
    const isHidden = gestureGuidePanel.classList.toggle('hidden');
    btnGestureGuide.classList.toggle('active', !isHidden);
  });
}

if (setTheme) {
  setTheme.addEventListener('change', () => {
    document.body.dataset.theme = setTheme.value;
    saveSettingsPatch({ ui_theme: setTheme.value });
  });
}
if (setScale) {
  setScale.addEventListener('change', () => {
    document.body.dataset.scale = setScale.value;
    saveSettingsPatch({ ui_scale: setScale.value });
    requestAnimationFrame(updateSegIndicator);
  });
}
if (setAccent) {
  setAccent.addEventListener('change', () => {
    saveSettingsPatch({ default_accent: setAccent.value });
    applyThemeAndAccentSettings({ ...(lastState?.settings || {}), default_accent: setAccent.value });
  });
}
if (setOpacity) {
  setOpacity.addEventListener('input', () => {
    const pct = Number(setOpacity.value) || 91;
    if (setOpacityVal) setOpacityVal.textContent = `${pct}%`;
    document.body.style.setProperty('--bg-alpha', (pct / 100).toFixed(2));
    syncRangeFill(setOpacity);
  });
  setOpacity.addEventListener('change', () => {
    const pct = Number(setOpacity.value) || 91;
    saveSettingsPatch({ ui_opacity: Number((pct / 100).toFixed(2)) });
  });
}
if (setUiSounds) {
  setUiSounds.addEventListener('change', () => {
    saveSettingsPatch({ ui_sounds: setUiSounds.checked });
  });
}

// Global Filled Track Gradient on All Range Inputs
document.addEventListener('input', (e) => {
  if (e.target && e.target.type === 'range') syncRangeFill(e.target);
});
document.querySelectorAll('input[type="range"]').forEach(syncRangeFill);

// Delegated Fast Glass Tooltip ([data-tip])
let tipTimer = null;
let tipTarget = null;
function hideTooltip() {
  if (tipTimer) {
    clearTimeout(tipTimer);
    tipTimer = null;
  }
  tipTarget = null;
  if (uiTooltip) uiTooltip.classList.add('hidden');
}

document.addEventListener('pointerover', (e) => {
  if (!uiTooltip) return;
  const el = e.target && e.target.closest ? e.target.closest('[data-tip]') : null;
  if (!el || el === tipTarget) return;
  hideTooltip();
  tipTarget = el;
  const msg = el.dataset.tip;
  if (!msg) return;
  tipTimer = setTimeout(() => {
    if (tipTarget !== el || !el.isConnected) return;
    uiTooltip.textContent = msg;
    uiTooltip.classList.remove('hidden');
    const r = el.getBoundingClientRect();
    const tw = uiTooltip.offsetWidth || 120;
    const th = uiTooltip.offsetHeight || 24;
    const left = Math.max(8, Math.min(window.innerWidth - tw - 8, r.left + r.width * 0.5 - tw * 0.5));
    const top = r.top > th + 10 ? r.top - th - 6 : r.bottom + 6;
    uiTooltip.style.left = `${Math.round(left)}px`;
    uiTooltip.style.top = `${Math.round(top)}px`;
  }, 120);
});
document.addEventListener('pointerout', (e) => {
  if (tipTarget && (!e.relatedTarget || !tipTarget.contains(e.relatedTarget))) {
    hideTooltip();
  }
});
document.addEventListener('pointerdown', hideTooltip, true);

// Fluent Pointer Reveal Spotlight & Dynamic Scroll Top Fade
document.addEventListener('pointermove', (e) => {
  const card = e.target && e.target.closest ? e.target.closest('.row-card, .bento-card, .sys-subcard') : null;
  if (!card) return;
  const r = card.getBoundingClientRect();
  card.style.setProperty('--mx', `${Math.round(e.clientX - r.left)}px`);
  card.style.setProperty('--my', `${Math.round(e.clientY - r.top)}px`);
});

document.querySelectorAll('.tab-panel').forEach((panel) => {
  panel.addEventListener('scroll', () => {
    panel.classList.toggle('scrolled-top', panel.scrollTop > 6);
  });
});

refreshMicDevices();
connectWS();
