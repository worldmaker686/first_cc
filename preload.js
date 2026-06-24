const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('api', {
  storeGet: (key) => ipcRenderer.invoke('store:get', key),
  storeSet: (key, value) => ipcRenderer.invoke('store:set', key, value),
  getHistory: () => ipcRenderer.invoke('store:get-history'),
  addSession: (date, session) => ipcRenderer.invoke('store:add-session', date, session),
  showNotification: (title, body) => ipcRenderer.invoke('notification:show', title, body),
  minimizeToTray: () => ipcRenderer.send('window:minimize'),
  quitApp: () => ipcRenderer.send('window:quit'),
  onTrayToggle: (callback) => ipcRenderer.on('tray-toggle', callback),
  removeTrayToggle: (callback) => ipcRenderer.removeListener('tray-toggle', callback)
});