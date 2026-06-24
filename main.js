const { app, BrowserWindow, Tray, Menu, Notification, ipcMain, nativeImage } = require('electron');
const path = require('path');
const Store = require('electron-store');

const store = new Store({
  defaults: {
    settings: {
      work: 25,
      shortBreak: 5,
      longBreak: 15,
      autoStartBreak: false,
      sound: true,
      theme: 'dark'
    },
    history: {}
  }
});

// Generate a simple 16x16 red circle BMP icon buffer as fallback
function generateIconBuffer() {
  const width = 16;
  const height = 16;
  const rowSize = Math.ceil((3 * width) / 4) * 4;
  const imageSize = rowSize * height;
  const fileSize = 54 + imageSize;

  const buf = Buffer.alloc(fileSize);

  // BMP Header
  buf.write('BM', 0);
  buf.writeUInt32LE(fileSize, 2);
  buf.writeUInt32LE(0, 6);
  buf.writeUInt32LE(54, 10);

  // DIB Header
  buf.writeUInt32LE(40, 14);
  buf.writeInt32LE(width, 18);
  buf.writeInt32LE(height, 24);
  buf.writeUInt16LE(1, 28);
  buf.writeUInt16LE(24, 30);
  buf.writeUInt32LE(0, 32);
  buf.writeUInt32LE(imageSize, 36);
  buf.writeInt32LE(2835, 40);
  buf.writeInt32LE(2835, 44);
  buf.writeUInt32LE(0, 48);
  buf.writeUInt32LE(0, 52);

  const red = Buffer.from([0x00, 0x00, 0xFF]);
  const black = Buffer.from([0x00, 0x00, 0x00]);

  for (let y = 0; y < height; y++) {
    for (let x = 0; x < width; x++) {
      const offset = 54 + y * rowSize + x * 3;
      const cx = 7.5, cy = 7.5, r = 7;
      const dist = Math.sqrt((x - cx) ** 2 + (y - cy) ** 2);
      if (dist < r) {
        red.copy(buf, offset);
      } else {
        black.copy(buf, offset);
      }
    }
  }

  return buf;
}

let mainWindow;
let tray;
let trayIcon;

function getTrayIcon() {
  if (trayIcon) return trayIcon;
  try {
    const iconPath = path.join(__dirname, 'assets', 'icon.png');
    const img = nativeImage.createFromPath(iconPath);
    if (!img.isEmpty()) {
      trayIcon = img.resize({ width: 16, height: 16 });
      return trayIcon;
    }
  } catch (e) {}
  // Fallback: generate BMP icon
  trayIcon = nativeImage.createFromBuffer(generateIconBuffer()).resize({ width: 16, height: 16 });
  return trayIcon;
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 400,
    height: 600,
    resizable: false,
    maximizable: false,
    minimizable: true,
    show: false,
    frame: false,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false
    }
  });

  mainWindow.loadFile('index.html');

  mainWindow.once('ready-to-show', () => {
    mainWindow.show();
  });

  mainWindow.on('close', (event) => {
    if (!app.isQuiting) {
      event.preventDefault();
      mainWindow.hide();
    }
  });
}

function createTray() {
  const icon = getTrayIcon();
  tray = new Tray(icon);

  const contextMenu = Menu.buildFromTemplate([
    { label: '显示', click: () => mainWindow.show() },
    { label: '开始/暂停', click: () => mainWindow.webContents.send('tray-toggle') },
    { type: 'separator' },
    { label: '退出', click: () => {
      app.isQuiting = true;
      app.quit();
    }}
  ]);

  tray.setToolTip('番茄钟');
  tray.setContextMenu(contextMenu);

  tray.on('click', () => {
    if (mainWindow.isVisible()) {
      mainWindow.hide();
    } else {
      mainWindow.show();
    }
  });
}

// IPC handlers
ipcMain.handle('store:get', (event, key) => {
  return store.get(key);
});

ipcMain.handle('store:set', (event, key, value) => {
  store.set(key, value);
});

ipcMain.handle('store:get-history', () => {
  return store.get('history') || {};
});

ipcMain.handle('store:add-session', (event, date, session) => {
  const history = store.get('history') || {};
  if (!history[date]) {
    history[date] = { completed: 0, totalWorkMinutes: 0, sessions: [] };
  }
  history[date].sessions.push(session);
  if (session.type === 'work') {
    history[date].completed += 1;
    history[date].totalWorkMinutes += session.duration;
  }
  store.set('history', history);
  return history[date];
});

ipcMain.handle('notification:show', (event, title, body) => {
  if (Notification.isSupported()) {
    new Notification({ title, body }).show();
  }
});

ipcMain.on('window:minimize', () => {
  if (mainWindow) mainWindow.hide();
});

ipcMain.on('window:quit', () => {
  app.isQuiting = true;
  app.quit();
});

app.whenReady().then(() => {
  createWindow();
  createTray();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  // Keep app running for tray on Windows
});

app.on('before-quit', () => {
  app.isQuiting = true;
});