async function loadSettings() {
  const settings = await window.api.storeGet('settings') || {};

  document.getElementById('setting-work').value = settings.work || 25;
  document.getElementById('setting-short').value = settings.shortBreak || 5;
  document.getElementById('setting-long').value = settings.longBreak || 15;
  document.getElementById('setting-auto').checked = settings.autoStartBreak || false;
  document.getElementById('setting-sound').checked = settings.sound !== false;
  document.getElementById('setting-theme').checked = settings.theme === 'dark';
}

window.loadSettings = loadSettings;

document.getElementById('btn-save-settings').addEventListener('click', async () => {
  const newSettings = {
    work: parseInt(document.getElementById('setting-work').value) || 25,
    shortBreak: parseInt(document.getElementById('setting-short').value) || 5,
    longBreak: parseInt(document.getElementById('setting-long').value) || 15,
    autoStartBreak: document.getElementById('setting-auto').checked,
    sound: document.getElementById('setting-sound').checked,
    theme: document.getElementById('setting-theme').checked ? 'dark' : 'light'
  };

  await window.api.storeSet('settings', newSettings);

  // Apply theme immediately
  document.body.setAttribute('data-theme', newSettings.theme);

  // Notify timer to reload settings
  if (typeof window.loadSettingsFromStore === 'function') {
    window.loadSettingsFromStore();
  }

  // Show feedback
  const btn = document.getElementById('btn-save-settings');
  const originalText = btn.textContent;
  btn.textContent = '已保存';
  setTimeout(() => {
    btn.textContent = originalText;
  }, 1500);
});

// Load theme on init
window.api.storeGet('settings').then(s => {
  const theme = s?.theme || 'dark';
  document.body.setAttribute('data-theme', theme);
});