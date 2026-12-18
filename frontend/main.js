const { app, BrowserWindow, screen, ipcMain, globalShortcut, Tray, Menu, nativeImage, clipboard, shell, dialog } = require('electron');
const { spawn, execFile } = require('child_process');
const fs = require('fs');
const path = require('path');
const http = require('http');

const ROOT_DIR = path.resolve(__dirname, '..');
const BACKEND_DIR = path.join(ROOT_DIR, 'backend');
const ASSETS_DIR = path.join(ROOT_DIR, 'assets');
const ICON_ICO = path.join(ASSETS_DIR, 'cyber-island.ico');
const ICON_PNG = path.join(ASSETS_DIR, 'cyber-island.png');
const STARTUP_SHORTCUT = path.join(
  app.getPath('appData'),
  'Microsoft',
  'Windows',
  'Start Menu',
  'Programs',
  'Startup',
  'Cyber Island.lnk'
);

let mainWindow = null;
let roamingWindow = null;
let wallpaperWindow = null;
let wallpaperWatcher = null;
let fsEdgeWatcher = null;
let isWindowFsHidden = false;
let lastFootprintKey = '';
let wallpaperSyncInFlight = false;
let lastWallpaperHash = '';
const skinWindows = new Map();
const skinDragSessions = new Map();
let tray = null;
let backendProc = null;
let watchdogTimer = null;
let watchdogFailures = 0;
let isShuttingDown = false;
let currentMonitorIndex = 0;

// Single-instance lock so clicking the pinned taskbar / Desktop icon focuses the existing island
const gotTheLock = app.requestSingleInstanceLock();
if (!gotTheLock) {
  app.quit();
}

function createFallbackTrayIcon() {
  const size = 16;
  const buf = Buffer.alloc(size * size * 4, 0);
  for (let y = 0; y < size; y++) {
    for (let x = 0; x < size; x++) {
      const idx = (y * size + x) * 4;
      const inPill = y >= 4 && y <= 11 && x >= 1 && x <= 14 &&
        !((y === 4 || y === 11) && (x === 1 || x === 14));
      if (inPill) {
        const isCore = y >= 6 && y <= 9 && x >= 4 && x <= 7;
        const isEdge = y === 4 || y === 11 || x === 1 || x === 14;
        if (isCore) {
          buf[idx] = 56; buf[idx + 1] = 242; buf[idx + 2] = 254; buf[idx + 3] = 255;
        } else if (isEdge) {
          buf[idx] = 56; buf[idx + 1] = 189; buf[idx + 2] = 248; buf[idx + 3] = 230;
        } else {
          buf[idx] = 14; buf[idx + 1] = 18; buf[idx + 2] = 28; buf[idx + 3] = 255;
        }
      }
    }
  }
  return nativeImage.createFromBuffer(buf, { width: size, height: size });
}

function getTrayIcon() {
  if (fs.existsSync(ICON_PNG)) {
    const img = nativeImage.createFromPath(ICON_PNG);
    if (!img.isEmpty()) {
      return img.resize({ width: 16, height: 16 });
    }
  }
  return createFallbackTrayIcon();
}

function createDragBadgeIcon() {
  if (fs.existsSync(ICON_PNG)) {
    const img = nativeImage.createFromPath(ICON_PNG);
    if (!img.isEmpty()) {
      return img.resize({ width: 24, height: 24 });
    }
  }
  return createFallbackTrayIcon();
}

function isBackendAlive() {
  return new Promise((resolve) => {
    const req = http.get(
      { hostname: '127.0.0.1', port: 8765, path: '/api/health', timeout: 2500 },
      (res) => {
        res.resume();
        resolve(res.statusCode === 200);
      }
    );
    req.on('error', () => resolve(false));
    req.on('timeout', () => {
      req.destroy();
      resolve(false);
    });
  });
}

function isOllamaAlive() {
  return new Promise((resolve) => {
    const req = http.get(
      { hostname: '127.0.0.1', port: 11434, path: '/api/tags', timeout: 800 },
      (res) => {
        res.resume();
        resolve(res.statusCode === 200);
      }
    );
    req.on('error', () => resolve(false));
    req.on('timeout', () => {
      req.destroy();
      resolve(false);
    });
  });
}

async function ensureOllamaRunning() {
  if (await isOllamaAlive()) return;
  const localOllama = path.join(app.getPath('localAppData'), 'Programs', 'Ollama', 'ollama.exe');
  if (!fs.existsSync(localOllama)) return;

  const env = { ...process.env };
  if (!env.OLLAMA_MODELS && fs.existsSync('D:\\AI-Storage\\ollama-models')) {
    env.OLLAMA_MODELS = 'D:\\AI-Storage\\ollama-models';
  }
  try {
    const child = spawn(localOllama, ['serve'], {
      windowsHide: true,
      detached: true,
      stdio: 'ignore',
      env,
    });
    child.unref();
  } catch {
    // Ignore spawn errors if Ollama is unavailable
  }
}

async function ensureBackendRunning() {
  if (await isBackendAlive()) return;

  const pythonw = path.join(BACKEND_DIR, '.venv', 'Scripts', 'pythonw.exe');
  const python = path.join(BACKEND_DIR, '.venv', 'Scripts', 'python.exe');
  const exePath = fs.existsSync(pythonw) ? pythonw : python;
  const serverScript = path.join(BACKEND_DIR, 'server.py');

  if (!fs.existsSync(exePath) || !fs.existsSync(serverScript)) return;

  backendProc = spawn(exePath, [serverScript], {
    cwd: BACKEND_DIR,
    windowsHide: true,
    detached: false,
    stdio: 'ignore',
    env: { ...process.env, PYTHONUTF8: '1' },
  });
  backendProc.on('exit', () => {
    backendProc = null;
  });
}

function shutdownBackend() {
  return new Promise((resolve) => {
    const req = http.request(
      {
        hostname: '127.0.0.1',
        port: 8765,
        path: '/api/shutdown',
        method: 'POST',
        timeout: 1000,
      },
      () => {
        if (backendProc && !backendProc.killed) {
          backendProc.kill();
        }
        resolve();
      }
    );
    req.on('error', () => {
      if (backendProc && !backendProc.killed) {
        backendProc.kill();
      }
      resolve();
    });
    req.on('timeout', () => {
      req.destroy();
      if (backendProc && !backendProc.killed) {
        backendProc.kill();
      }
      resolve();
    });
    req.end();
  });
}

function isStartupEnabled() {
  return fs.existsSync(STARTUP_SHORTCUT);
}

function setStartupEnabled(enable) {
  return new Promise((resolve) => {
    if (!enable) {
      try {
        if (fs.existsSync(STARTUP_SHORTCUT)) fs.unlinkSync(STARTUP_SHORTCUT);
      } catch {
        // Ignore removal errors if locked
      }
      resolve();
      return;
    }

    const electronExe = process.execPath;
    const frontendDir = __dirname;
    const psScript = [
      '$ws = New-Object -ComObject WScript.Shell',
      `$sc = $ws.CreateShortcut('${STARTUP_SHORTCUT.replace(/'/g, "''")}')`,
      `$sc.TargetPath = '${electronExe.replace(/'/g, "''")}'`,
      `$sc.Arguments = '"${frontendDir.replace(/'/g, "''")}"'`,
      `$sc.WorkingDirectory = '${frontendDir.replace(/'/g, "''")}'`,
      `$sc.IconLocation = '${ICON_ICO.replace(/'/g, "''")},0'`,
      '$sc.Description = "Cyber Island - Living Dynamic Island HUD & Jarvis AI"',
      '$sc.Save()',
    ].join('; ');

    execFile(
      'powershell.exe',
      ['-NoProfile', '-WindowStyle', 'Hidden', '-Command', psScript],
      { windowsHide: true },
      () => resolve()
    );
  });
}

function startBackendWatchdog() {
  if (watchdogTimer) clearInterval(watchdogTimer);
  watchdogTimer = setInterval(async () => {
    if (isShuttingDown) return;
    const ok = await isBackendAlive();
    if (ok) {
      watchdogFailures = 0;
      return;
    }
    watchdogFailures += 1;
    if (watchdogFailures >= 3) {
      watchdogFailures = 0;
      if (backendProc && !backendProc.killed) {
        try {
          backendProc.kill();
        } catch {
          // Ignore kill error
        }
        backendProc = null;
      }
      await ensureBackendRunning();
      if (mainWindow && !mainWindow.isDestroyed()) {
        mainWindow.webContents.send('backend-restarted');
      }
    }
  }, 8000);
}

function positionWindowOnMonitor(monitorIdx = 0) {
  if (!mainWindow || mainWindow.isDestroyed()) return;
  const displays = screen.getAllDisplays();
  const clamped = Math.max(0, Math.min(displays.length - 1, Number(monitorIdx) || 0));
  currentMonitorIndex = clamped;
  const target = displays[clamped] || screen.getPrimaryDisplay();
  const { x: workX, y: workY, width: screenWidth } = target.workArea;
  const [windowWidth] = mainWindow.getSize();
  const nextX = Math.round(workX + (screenWidth - windowWidth) / 2);
  mainWindow.setPosition(nextX, workY);
}

function createWindow() {
  const primaryDisplay = screen.getPrimaryDisplay();
  const { width: screenWidth } = primaryDisplay.workAreaSize;

  const windowWidth = 820;
  const windowHeight = 524;
  const x = Math.round((screenWidth - windowWidth) / 2);

  mainWindow = new BrowserWindow({
    width: windowWidth,
    height: windowHeight,
    x,
    y: 0,
    icon: fs.existsSync(ICON_ICO) ? ICON_ICO : undefined,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    skipTaskbar: true,
    hasShadow: false,
    resizable: false,
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
    },
  });

  mainWindow.setAlwaysOnTop(true, 'screen-saver');
  mainWindow.setVisibleOnAllWorkspaces(true);
  mainWindow.setIgnoreMouseEvents(true, { forward: true });
  mainWindow.loadFile(path.join(__dirname, 'src', 'index.html'));

  ipcMain.on('set-ignore-mouse-events', (event, ignore, options) => {
    const win = BrowserWindow.fromWebContents(event.sender);
    if (win && !win.isDestroyed()) {
      win.setIgnoreMouseEvents(Boolean(ignore), options || { forward: true });
    }
  });

  ipcMain.on('set-island-footprint', (_event, payload) => {
    if (!mainWindow || mainWindow.isDestroyed() || !payload) return;
    const hideFs = Boolean(payload.fsHide);
    const height = Math.max(48, Math.min(524, Number(payload.height) || 524));
    const key = `${hideFs ? 1 : 0}:${height}`;
    if (key === lastFootprintKey) return;
    lastFootprintKey = key;

    if (hideFs) {
      if (!isWindowFsHidden) {
        isWindowFsHidden = true;
        if (mainWindow.isVisible()) mainWindow.hide();
        if (!fsEdgeWatcher) {
          fsEdgeWatcher = setInterval(() => {
            if (isShuttingDown || !mainWindow || mainWindow.isDestroyed() || !isWindowFsHidden) return;
            const displays = screen.getAllDisplays();
            const target = displays[currentMonitorIndex] || screen.getPrimaryDisplay();
            const { x: wx, y: wy, width: sw } = target.workArea;
            const pt = screen.getCursorScreenPoint();
            const inTopZone = pt.y <= wy + 4 && pt.x >= wx + sw / 2 - 140 && pt.x <= wx + sw / 2 + 140;
            if (inTopZone && !mainWindow.isVisible()) {
              mainWindow.showInactive();
              mainWindow.webContents.send('fs-edge-reveal', true);
            } else if (!inTopZone && pt.y > wy + 68 && mainWindow.isVisible()) {
              mainWindow.webContents.send('fs-edge-reveal', false);
              mainWindow.hide();
            }
          }, 220);
        }
      }
      return;
    }

    isWindowFsHidden = false;
    if (fsEdgeWatcher) {
      clearInterval(fsEdgeWatcher);
      fsEdgeWatcher = null;
    }
    if (!mainWindow.isVisible()) {
      mainWindow.showInactive();
    }
    const b = mainWindow.getBounds();
    if (b.height !== height) {
      mainWindow.setBounds({ x: b.x, y: b.y, width: 820, height });
    }
  });

  ipcMain.on('focus-window', () => {
    if (mainWindow && !mainWindow.isDestroyed()) {
      isWindowFsHidden = false;
      if (fsEdgeWatcher) {
        clearInterval(fsEdgeWatcher);
        fsEdgeWatcher = null;
      }
      const b = mainWindow.getBounds();
      if (b.height !== 524) {
        mainWindow.setBounds({ x: b.x, y: b.y, width: 820, height: 524 });
        lastFootprintKey = '0:524';
      }
      mainWindow.show();
      mainWindow.focus();
    }
  });

  ipcMain.on('copy-text', (_event, text) => {
    if (typeof text === 'string' && text.length > 0) {
      clipboard.writeText(text);
    }
  });

  ipcMain.on('start-file-drag', (event, filePath) => {
    if (typeof filePath === 'string' && filePath.length > 0) {
      event.sender.startDrag({
        file: filePath,
        icon: createDragBadgeIcon(),
      });
    }
  });

  ipcMain.handle('get-displays', () => {
    return screen.getAllDisplays().map((d, idx) => ({
      index: idx,
      label: d.label || `Display ${idx + 1}`,
      width: d.bounds.width,
      height: d.bounds.height,
      primary: d.id === screen.getPrimaryDisplay().id,
    }));
  });

  ipcMain.on('set-monitor', (_event, monitorIdx) => {
    positionWindowOnMonitor(monitorIdx);
  });

  ipcMain.on('set-roaming', (_event, enabled) => {
    setRoamingEnabled(Boolean(enabled));
  });

  ipcMain.on('toggle-island', () => {
    openJarvisChannel('toggle-island');
  });

  ipcMain.on('open-external', (_event, rawUrl) => {
    const url = String(rawUrl || '').trim();
    if (/^https?:\/\//i.test(url)) {
      shell.openExternal(url).catch(() => {});
    }
  });

  ipcMain.on('handle-context-menu', (_event, state = {}) => {
    if (!mainWindow || mainWindow.isDestroyed()) return;
    const sendCmd = (channel) => {
      if (mainWindow && !mainWindow.isDestroyed()) {
        mainWindow.webContents.send(channel);
      }
    };
    const menu = Menu.buildFromTemplate([
      { label: 'Buka / Tutup Cyber Island', click: () => sendCmd('toggle-island') },
      {
        label: 'Pin Tetap Terbuka',
        type: 'checkbox',
        checked: Boolean(state.pinned),
        click: () => sendCmd('toggle-pin-open'),
      },
      {
        label: 'Mode Presentasi',
        type: 'checkbox',
        checked: Boolean(state.presentation),
        click: () => sendCmd('toggle-presentation'),
      },
      { label: 'Mute / Unmute Audio', click: () => sendCmd('quick-mute-toggle') },
      { label: 'Tray Boost (Tutup Hidden Icons)', click: () => sendCmd('quick-tray-boost') },
      { type: 'separator' },
      { label: 'Buka Pengaturan', click: () => sendCmd('open-settings-drawer') },
      {
        label: 'Restart Backend',
        click: async () => {
          stopBackendProcess();
          await ensureBackendRunning();
          sendCmd('backend-restarted');
        },
      },
    ]);
    menu.popup({ window: mainWindow });
  });

  ipcMain.on('roaming-move', (_event, dx, dy) => {
    if (!roamingWindow || roamingWindow.isDestroyed()) return;
    const [wx, wy] = roamingWindow.getPosition();
    roamingWindow.setPosition(Math.round(wx + Number(dx || 0)), Math.round(wy + Number(dy || 0)));
  });

  ipcMain.on('roaming-menu', () => {
    if (!roamingWindow || roamingWindow.isDestroyed()) return;
    const menu = Menu.buildFromTemplate([
      { label: 'Buka Cyber Island', click: () => openJarvisChannel('toggle-island') },
      {
        label: 'Snap ke Pojok Kanan Bawah',
        click: () => {
          const primary = screen.getPrimaryDisplay().workArea;
          roamingWindow.setPosition(
            Math.round(primary.x + primary.width - 144),
            Math.round(primary.y + primary.height - 136)
          );
        },
      },
      { type: 'separator' },
      { label: 'Tutup Roaming Pet', click: () => setRoamingEnabled(false) },
    ]);
    menu.popup({ window: roamingWindow });
  });

  ipcMain.on('skins-sync', () => {
    syncDesktopSkins();
  });

  ipcMain.on('wallpaper-sync', () => {
    syncLiveWallpaper(false);
  });

  ipcMain.on('wallpaper-error', (_event, msg) => {
    if (mainWindow && !mainWindow.isDestroyed() && msg) {
      mainWindow.webContents.send('wallpaper-error', String(msg));
    }
  });

  ipcMain.handle('wallpaper-pick-file', async () => {
    const res = await dialog.showOpenDialog(mainWindow && !mainWindow.isDestroyed() ? mainWindow : undefined, {
      title: 'Pilih Video atau Gambar Wallpaper',
      properties: ['openFile'],
      filters: [
        { name: 'Wallpaper Media', extensions: ['mp4', 'webm', 'mov', 'mkv', 'm4v', 'gif', 'jpg', 'jpeg', 'png', 'webp'] },
      ],
    });
    if (res.canceled || !Array.isArray(res.filePaths) || !res.filePaths[0]) {
      return null;
    }
    return res.filePaths[0];
  });

  ipcMain.on('skin-drag-start', (_event, skinId) => {
    const entry = skinWindows.get(skinId);
    if (!entry || !entry.win || entry.win.isDestroyed()) return;
    stopSkinDragTimer(skinId);

    const cursor = screen.getCursorScreenPoint();
    const bounds = entry.win.getBounds();
    const session = {
      offsetX: cursor.x - bounds.x,
      offsetY: cursor.y - bounds.y,
      width: bounds.width,
      height: bounds.height,
      startX: bounds.x,
      startY: bounds.y,
      lastSetX: bounds.x,
      lastSetY: bounds.y,
      moved: false,
      timer: null,
    };

    const tick = () => {
      if (!entry.win || entry.win.isDestroyed() || !skinDragSessions.has(skinId)) {
        stopSkinDragTimer(skinId);
        return;
      }
      const now = screen.getCursorScreenPoint();
      let nx = Math.round(now.x - session.offsetX);
      let ny = Math.round(now.y - session.offsetY);

      // Soft snap (10px threshold) to display workArea margins so placement is crisp
      const disp = screen.getDisplayNearestPoint(now);
      const wa = disp.workArea;
      const snap = 10;
      const pad = 16;
      if (Math.abs(nx - (wa.x + pad)) <= snap) nx = wa.x + pad;
      else if (Math.abs((nx + session.width) - (wa.x + wa.width - pad)) <= snap) nx = wa.x + wa.width - pad - session.width;

      if (Math.abs(ny - (wa.y + pad)) <= snap) ny = wa.y + pad;
      else if (Math.abs((ny + session.height) - (wa.y + wa.height - pad)) <= snap) ny = wa.y + wa.height - pad - session.height;

      if (nx !== session.lastSetX || ny !== session.lastSetY) {
        if (Math.abs(nx - session.startX) > 2 || Math.abs(ny - session.startY) > 2) {
          session.moved = true;
        }
        session.lastSetX = nx;
        session.lastSetY = ny;
        entry.win.setBounds({ x: nx, y: ny, width: session.width, height: session.height });
      }
    };

    session.timer = setInterval(tick, 14);
    skinDragSessions.set(skinId, session);
  });

  ipcMain.on('skin-drag-delta', (_event, skinId, dx, dy) => {
    const entry = skinWindows.get(skinId);
    if (!entry || !entry.win || entry.win.isDestroyed()) return;
    const b = entry.win.getBounds();
    entry.win.setBounds({ x: Math.round(b.x + Number(dx || 0)), y: Math.round(b.y + Number(dy || 0)), width: b.width, height: b.height });
  });

  ipcMain.on('skin-drag-end', async (_event, skinId) => {
    await finishSkinDrag(skinId);
  });

  ipcMain.on('skin-context-menu', (_event, skinId) => {
    const entry = skinWindows.get(skinId);
    if (!entry || !entry.win || entry.win.isDestroyed()) return;
    const cfg = entry.config;
    const menu = Menu.buildFromTemplate([
      {
        label: cfg.click_through ? 'Buka Kunci Skin' : 'Kunci Skin (Click-Through)',
        click: async () => {
          await backendJson('POST', '/api/skins/update', {
            id: skinId,
            patch: { click_through: !cfg.click_through },
          });
          await syncDesktopSkins();
        },
      },
      {
        label: 'Atur di Cyber Island',
        click: () => openJarvisChannel('open-skins-tab'),
      },
      { type: 'separator' },
      {
        label: `Sembunyikan ${cfg.name || skinId}`,
        click: async () => {
          await backendJson('POST', '/api/skins/update', {
            id: skinId,
            patch: { active: false },
          });
          await syncDesktopSkins();
        },
      },
    ]);
    menu.popup({ window: entry.win });
  });
}

function backendJson(method, apiPath, bodyObj = null) {
  return new Promise((resolve) => {
    const payload = bodyObj ? JSON.stringify(bodyObj) : null;
    const req = http.request(
      {
        hostname: '127.0.0.1',
        port: 8765,
        path: apiPath,
        method,
        timeout: 2500,
        headers: payload
          ? { 'Content-Type': 'application/json', 'Content-Length': Buffer.byteLength(payload) }
          : undefined,
      },
      (res) => {
        let data = '';
        res.setEncoding('utf8');
        res.on('data', (chunk) => { data += chunk; });
        res.on('end', () => {
          try {
            resolve(JSON.parse(data || '{}'));
          } catch {
            resolve({});
          }
        });
      }
    );
    req.on('error', () => resolve({}));
    req.on('timeout', () => {
      req.destroy();
      resolve({});
    });
    if (payload) req.write(payload);
    req.end();
  });
}

function getNativeHwndInt(win) {
  if (!win || win.isDestroyed()) return 0;
  try {
    const buf = win.getNativeWindowHandle();
    if (buf.length >= 8) return Number(buf.readBigUInt64LE(0));
    if (buf.length >= 4) return buf.readUInt32LE(0);
  } catch {
    return 0;
  }
  return 0;
}

async function pinSkinWindowLayer(win, alwaysOnTop) {
  const hwnd = getNativeHwndInt(win);
  if (!hwnd) return;
  await backendJson('POST', '/api/skins/pin-hwnd', { hwnd, always_on_top: Boolean(alwaysOnTop) });
}

function stopSkinDragTimer(skinId) {
  const s = skinDragSessions.get(skinId);
  if (s && s.timer) {
    clearInterval(s.timer);
    s.timer = null;
  }
}

async function finishSkinDrag(skinId) {
  const s = skinDragSessions.get(skinId);
  stopSkinDragTimer(skinId);
  skinDragSessions.delete(skinId);

  const entry = skinWindows.get(skinId);
  if (!entry || !entry.win || entry.win.isDestroyed()) return;
  const b = entry.win.getBounds();
  entry.config.x = b.x;
  entry.config.y = b.y;
  if (!s || s.moved) {
    await backendJson('POST', '/api/skins/update', { id: skinId, patch: { x: b.x, y: b.y } });
    if (mainWindow && !mainWindow.isDestroyed()) {
      mainWindow.webContents.send('skins-changed');
    }
  }
}

async function syncDesktopSkins() {
  if (isShuttingDown) return;
  const data = await backendJson('GET', '/api/skins');
  const skins = Array.isArray(data.skins) ? data.skins : [];
  const activeIds = new Set();

  for (const skin of skins) {
    if (!skin.active) continue;
    activeIds.add(skin.id);
    const w = Math.max(80, Math.round(Number(skin.width || 240) * Math.max(1.0, Number(skin.scale || 1.0))));
    const h = Math.max(60, Math.round(Number(skin.height || 120) * Math.max(1.0, Number(skin.scale || 1.0))));
    const x = Math.round(Number(skin.x || 48));
    const y = Math.round(Number(skin.y || 54));

    const existing = skinWindows.get(skin.id);
    if (existing && existing.win && !existing.win.isDestroyed()) {
      existing.config = skin;
      if (!skinDragSessions.has(skin.id)) {
        existing.win.setBounds({ x, y, width: w, height: h });
      }
      existing.win.setAlwaysOnTop(Boolean(skin.always_on_top));
      existing.win.setIgnoreMouseEvents(Boolean(skin.click_through));
      existing.win.webContents.send('skin-config', skin);
      await pinSkinWindowLayer(existing.win, skin.always_on_top);
      continue;
    }

    const win = new BrowserWindow({
      width: w,
      height: h,
      x,
      y,
      frame: false,
      transparent: true,
      alwaysOnTop: Boolean(skin.always_on_top),
      skipTaskbar: true,
      resizable: false,
      hasShadow: false,
      focusable: !skin.click_through,
      show: false,
      webPreferences: {
        nodeIntegration: true,
        contextIsolation: false,
      },
    });

    skinWindows.set(skin.id, { win, config: skin });
    win.setIgnoreMouseEvents(Boolean(skin.click_through));
    win.loadFile(skin.entry_path);

    win.once('ready-to-show', async () => {
      if (win.isDestroyed()) return;
      win.showInactive();
      await pinSkinWindowLayer(win, skin.always_on_top);
    });
    win.webContents.on('did-finish-load', () => {
      if (!win.isDestroyed()) win.webContents.send('skin-config', skin);
    });
    win.on('blur', async () => {
      if (skinDragSessions.has(skin.id)) {
        await finishSkinDrag(skin.id);
      }
      const curr = skinWindows.get(skin.id);
      if (curr && !curr.config.always_on_top) {
        await pinSkinWindowLayer(win, false);
      }
    });
    win.on('closed', () => {
      stopSkinDragTimer(skin.id);
      skinDragSessions.delete(skin.id);
      skinWindows.delete(skin.id);
    });
  }

  for (const [id, entry] of skinWindows.entries()) {
    if (!activeIds.has(id)) {
      try {
        if (entry.win && !entry.win.isDestroyed()) entry.win.close();
      } catch {
        // Ignore close errors
      }
      skinWindows.delete(id);
    }
  }
}

async function closeLiveWallpaperWindow(refreshDesktop = true) {
  if (wallpaperWatcher) {
    clearInterval(wallpaperWatcher);
    wallpaperWatcher = null;
  }
  lastWallpaperHash = '';
  if (wallpaperWindow && !wallpaperWindow.isDestroyed()) {
    try {
      wallpaperWindow.close();
    } catch {
      // Ignore close errors
    }
  }
  wallpaperWindow = null;
  if (refreshDesktop && !isShuttingDown) {
    await backendJson('POST', '/api/wallpaper/refresh-desktop').catch(() => {});
  }
}

async function syncLiveWallpaper(silentTick = false) {
  if (isShuttingDown || wallpaperSyncInFlight) return;
  wallpaperSyncInFlight = true;
  try {
    const existingHwnd = wallpaperWindow && !wallpaperWindow.isDestroyed() ? getNativeHwndInt(wallpaperWindow) : 0;
    const rt = await backendJson('GET', `/api/wallpaper/runtime${existingHwnd ? `?hwnd=${existingHwnd}` : ''}`);
    if (!rt || !rt.enabled || !rt.file_url || rt.native_active) {
      const hadWindow = Boolean(wallpaperWindow && !wallpaperWindow.isDestroyed());
      await closeLiveWallpaperWindow(hadWindow || (!silentTick && !rt?.native_active));
      return;
    }

    const nextHash = JSON.stringify([
      rt.file_url,
      rt.media_type,
      Boolean(rt.paused),
      rt.speed,
      rt.volume,
      Boolean(rt.muted),
      rt.fit,
      rt.pos_x,
      rt.pos_y,
      rt.dim,
      rt.revision,
    ]);

    if (!wallpaperWindow || wallpaperWindow.isDestroyed()) {
      const b = screen.getPrimaryDisplay().bounds;
      const win = new BrowserWindow({
        x: b.x,
        y: b.y,
        width: b.width,
        height: b.height,
        frame: false,
        thickFrame: false,
        transparent: false,
        backgroundColor: '#000000',
        skipTaskbar: true,
        focusable: false,
        resizable: false,
        hasShadow: false,
        enableLargerThanScreen: true,
        show: false,
        webPreferences: {
          nodeIntegration: true,
          contextIsolation: false,
        },
      });
      wallpaperWindow = win;
      lastWallpaperHash = nextHash;

      win.webContents.once('did-finish-load', async () => {
        if (win.isDestroyed()) return;
        win.webContents.send('wallpaper-config', rt);
        win.showInactive();
        const hwnd = getNativeHwndInt(win);
        if (hwnd) {
          await backendJson('POST', '/api/wallpaper/attach', { hwnd }).catch(() => {});
        }
        await syncDesktopSkins().catch(() => {});
      });
      win.on('closed', () => {
        if (wallpaperWindow === win) {
          wallpaperWindow = null;
          lastWallpaperHash = '';
        }
      });
      win.loadFile(path.join(__dirname, 'src', 'wallpaper.html'));
    } else {
      if (existingHwnd && rt.attached === false) {
        await backendJson('POST', '/api/wallpaper/attach', { hwnd: existingHwnd }).catch(() => {});
        await syncDesktopSkins().catch(() => {});
      }
      if (nextHash !== lastWallpaperHash) {
        lastWallpaperHash = nextHash;
        wallpaperWindow.webContents.send('wallpaper-config', rt);
        if (mainWindow && !mainWindow.isDestroyed() && silentTick) {
          mainWindow.webContents.send('wallpaper-runtime-changed');
        }
      }
    }

    if (!wallpaperWatcher) {
      wallpaperWatcher = setInterval(() => {
        syncLiveWallpaper(true);
      }, 450);
    }
  } catch {
    // Ignore transient backend poll errors during startup/shutdown
  } finally {
    wallpaperSyncInFlight = false;
  }
}

async function bootSkinsWhenBackendReady() {
  for (let i = 0; i < 30; i += 1) {
    if (isShuttingDown) return;
    if (await isBackendAlive()) {
      await syncDesktopSkins();
      await syncLiveWallpaper(false);
      return;
    }
    await new Promise((r) => setTimeout(r, 400));
  }
}

function setRoamingEnabled(enabled) {
  if (!enabled) {
    if (roamingWindow && !roamingWindow.isDestroyed()) {
      roamingWindow.close();
    }
    roamingWindow = null;
    return;
  }
  if (roamingWindow && !roamingWindow.isDestroyed()) return;
  const primary = screen.getPrimaryDisplay().workArea;
  roamingWindow = new BrowserWindow({
    width: 116,
    height: 116,
    x: Math.round(primary.x + primary.width - 144),
    y: Math.round(primary.y + primary.height - 136),
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: false,
    hasShadow: false,
    webPreferences: {
      nodeIntegration: true,
      contextIsolation: false,
    },
  });
  roamingWindow.setAlwaysOnTop(true, 'screen-saver');
  roamingWindow.loadFile(path.join(__dirname, 'src', 'roaming.html'));
  roamingWindow.on('closed', () => {
    roamingWindow = null;
  });
}

function openJarvisChannel(channel) {
  if (!mainWindow || mainWindow.isDestroyed()) return;
  if (!mainWindow.isVisible()) mainWindow.show();
  mainWindow.setIgnoreMouseEvents(false);
  mainWindow.focus();
  mainWindow.webContents.send(channel);
}

function createTray() {
  tray = new Tray(getTrayIcon());
  tray.setToolTip('Cyber Island — Living Desktop HUD & Jarvis');

  const buildMenu = () =>
    Menu.buildFromTemplate([
      {
        label: 'Show / Hide Island',
        click: () => {
          if (!mainWindow) return;
          if (mainWindow.isVisible()) mainWindow.hide();
          else mainWindow.show();
        },
      },
      {
        label: 'Ask Jarvis (Alt+Space)',
        click: () => openJarvisChannel('open-jarvis'),
      },
      {
        label: 'Omni-Search Palette (Alt+K)',
        click: () => openJarvisChannel('open-omni'),
      },
      {
        label: 'Voice Jarvis (Alt+Shift+Space)',
        click: () => openJarvisChannel('open-jarvis-voice'),
      },
      { type: 'separator' },
      {
        label: 'Auto-start with Windows',
        type: 'checkbox',
        checked: isStartupEnabled(),
        click: async (menuItem) => {
          await setStartupEnabled(menuItem.checked);
          tray.setContextMenu(buildMenu());
        },
      },
      { type: 'separator' },
      {
        label: 'Quit Cyber Island',
        click: async () => {
          isShuttingDown = true;
          await shutdownBackend();
          app.quit();
        },
      },
    ]);

  tray.setContextMenu(buildMenu());
  tray.on('click', () => {
    openJarvisChannel('toggle-island');
  });
}

if (gotTheLock) {
  app.on('second-instance', () => {
    openJarvisChannel('toggle-island');
  });

  app.whenReady().then(() => {
    createWindow();
    createTray();
    startBackendWatchdog();
    ensureBackendRunning();
    bootSkinsWhenBackendReady();

    globalShortcut.register('Alt+Space', () => openJarvisChannel('open-jarvis'));
    globalShortcut.register('Alt+Shift+Space', () => openJarvisChannel('open-jarvis-voice'));
    globalShortcut.register('Alt+K', () => openJarvisChannel('open-omni'));
  });

  app.on('will-quit', () => {
    isShuttingDown = true;
    if (watchdogTimer) clearInterval(watchdogTimer);
    if (wallpaperWatcher) clearInterval(wallpaperWatcher);
    if (fsEdgeWatcher) clearInterval(fsEdgeWatcher);
    if (wallpaperWindow && !wallpaperWindow.isDestroyed()) {
      try {
        wallpaperWindow.close();
      } catch {
        // Ignore close errors
      }
      wallpaperWindow = null;
    }
    if (roamingWindow && !roamingWindow.isDestroyed()) {
      try {
        roamingWindow.close();
      } catch {
        // Ignore close errors
      }
    }
    for (const id of skinDragSessions.keys()) {
      stopSkinDragTimer(id);
    }
    skinDragSessions.clear();
    for (const entry of skinWindows.values()) {
      try {
        if (entry.win && !entry.win.isDestroyed()) entry.win.close();
      } catch {
        // Ignore close errors
      }
    }
    skinWindows.clear();
    globalShortcut.unregisterAll();
    if (backendProc && !backendProc.killed) {
      try {
        backendProc.kill();
      } catch {
        // Ignore if already exited
      }
    }
  });

  app.on('window-all-closed', () => {
    if (process.platform !== 'darwin') app.quit();
  });
}
