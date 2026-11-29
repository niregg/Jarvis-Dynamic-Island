const { app, BrowserWindow, screen, ipcMain, globalShortcut, Tray, Menu, nativeImage, clipboard } = require('electron');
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

  const windowWidth = 760;
  const windowHeight = 448;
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

  ipcMain.on('focus-window', () => {
    if (mainWindow && !mainWindow.isDestroyed()) {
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
    ensureOllamaRunning();
    ensureBackendRunning();

    globalShortcut.register('Alt+Space', () => openJarvisChannel('open-jarvis'));
    globalShortcut.register('Alt+Shift+Space', () => openJarvisChannel('open-jarvis-voice'));
    globalShortcut.register('Alt+K', () => openJarvisChannel('open-omni'));
  });

  app.on('will-quit', () => {
    isShuttingDown = true;
    if (watchdogTimer) clearInterval(watchdogTimer);
    if (roamingWindow && !roamingWindow.isDestroyed()) {
      try {
        roamingWindow.close();
      } catch {
        // Ignore close errors
      }
    }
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
