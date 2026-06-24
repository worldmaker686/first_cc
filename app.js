// Navigation
const navButtons = document.querySelectorAll('.nav-btn');
const pages = document.querySelectorAll('.page');

navButtons.forEach(btn => {
  btn.addEventListener('click', () => {
    const pageName = btn.dataset.page;

    // Update nav
    navButtons.forEach(b => b.classList.remove('active'));
    btn.classList.add('active');

    // Update pages
    pages.forEach(p => p.classList.remove('active'));
    document.getElementById(`page-${pageName}`).classList.add('active');

    // Refresh data when entering stats/settings
    if (pageName === 'stats' && typeof window.loadStats === 'function') {
      window.loadStats();
    } else if (pageName === 'settings' && typeof window.loadSettings === 'function') {
      window.loadSettings();
    }
  });
});

// Window controls
document.getElementById('minimize-btn').addEventListener('click', () => {
  window.api.minimizeToTray();
});

document.getElementById('close-btn').addEventListener('click', () => {
  window.api.quitApp();
});

// Tray toggle
window.api.onTrayToggle(() => {
  if (typeof window.toggleTimer === 'function') {
    window.toggleTimer();
  }
});