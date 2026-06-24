let timerState = {
  mode: 'work',
  timeLeft: 25 * 60,
  totalTime: 25 * 60,
  isRunning: false,
  interval: null,
  startTime: null
};

let settings = {
  work: 25,
  shortBreak: 5,
  longBreak: 15,
  autoStartBreak: false,
  sound: true
};

const timeText = document.getElementById('time-text');
const progressRing = document.querySelector('.progress-ring-fg');
const btnStart = document.getElementById('btn-start');
const btnPause = document.getElementById('btn-pause');
const btnReset = document.getElementById('btn-reset');
const btnSkip = document.getElementById('btn-skip');
const modeButtons = document.querySelectorAll('.mode-btn');
const todayCountEl = document.getElementById('today-count');

const CIRCUMFERENCE = 2 * Math.PI * 54;

progressRing.style.strokeDasharray = `${CIRCUMFERENCE} ${CIRCUMFERENCE}`;

function formatTime(seconds) {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return `${m.toString().padStart(2, '0')}:${s.toString().padStart(2, '0')}`;
}

function updateDisplay() {
  timeText.textContent = formatTime(timerState.timeLeft);
  const progress = timerState.totalTime > 0
    ? (timerState.totalTime - timerState.timeLeft) / timerState.totalTime
    : 0;
  const offset = CIRCUMFERENCE - progress * CIRCUMFERENCE;
  progressRing.style.strokeDashoffset = offset;
}

function setMode(mode) {
  timerState.mode = mode;
  timerState.timeLeft = settings[mode] * 60;
  timerState.totalTime = settings[mode] * 60;
  timerState.isRunning = false;
  clearInterval(timerState.interval);

  // Update UI
  modeButtons.forEach(btn => {
    btn.classList.toggle('active', btn.dataset.mode === mode);
  });

  // Update progress ring color
  progressRing.style.stroke = mode === 'work' ? 'var(--accent)' : 'var(--accent-secondary)';

  updateDisplay();
  updateControls();
}

function toggleTimer() {
  if (timerState.isRunning) {
    pauseTimer();
  } else {
    startTimer();
  }
}

function startTimer() {
  if (timerState.isRunning) return;

  timerState.isRunning = true;
  timerState.startTime = new Date();

  timerState.interval = setInterval(() => {
    if (timerState.timeLeft > 0) {
      timerState.timeLeft--;
      updateDisplay();
    } else {
      completeTimer();
    }
  }, 1000);

  updateControls();
}

function pauseTimer() {
  timerState.isRunning = false;
  clearInterval(timerState.interval);
  updateControls();
}

function resetTimer() {
  timerState.isRunning = false;
  clearInterval(timerState.interval);
  timerState.timeLeft = timerState.totalTime;
  updateDisplay();
  updateControls();
}

function skipTimer() {
  timerState.isRunning = false;
  clearInterval(timerState.interval);
  if (timerState.mode === 'work') {
    setMode('shortBreak');
  } else {
    setMode('work');
  }
}

function completeTimer() {
  timerState.isRunning = false;
  clearInterval(timerState.interval);

  if (settings.sound) {
    playSound();
  }

  const isWork = timerState.mode === 'work';
  window.api.showNotification(
    isWork ? '专注完成！' : '休息结束！',
    isWork ? '该休息一下了' : '准备开始新的专注'
  );

  if (isWork) {
    const session = {
      type: 'work',
      start: timerState.startTime.toISOString(),
      end: new Date().toISOString(),
      duration: settings.work
    };
    const today = new Date().toISOString().split('T')[0];
    window.api.addSession(today, session).then(() => {
      loadTodayCount();
    });
  }

  if (timerState.mode === 'work' && settings.autoStartBreak) {
    setMode('shortBreak');
    startTimer();
  } else if (timerState.mode !== 'work') {
    setMode('work');
  } else {
    updateControls();
  }
}

function playSound() {
  try {
    const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
    const oscillator = audioCtx.createOscillator();
    const gainNode = audioCtx.createGain();

    oscillator.connect(gainNode);
    gainNode.connect(audioCtx.destination);

    oscillator.frequency.value = 800;
    oscillator.type = 'sine';

    gainNode.gain.setValueAtTime(0.3, audioCtx.currentTime);
    gainNode.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.5);

    oscillator.start(audioCtx.currentTime);
    oscillator.stop(audioCtx.currentTime + 0.5);
  } catch (e) {
    // Ignore audio errors
  }
}

function updateControls() {
  if (timerState.isRunning) {
    btnStart.classList.add('hidden');
    btnPause.classList.remove('hidden');
  } else {
    btnStart.classList.remove('hidden');
    btnPause.classList.add('hidden');
  }
}

function loadTodayCount() {
  const today = new Date().toISOString().split('T')[0];
  window.api.getHistory().then(history => {
    const todayData = history[today];
    todayCountEl.textContent = todayData ? todayData.completed : 0;
  });
}

function loadSettingsFromStore() {
  window.api.storeGet('settings').then(s => {
    if (s) {
      settings = { ...settings, ...s };
      setMode(timerState.mode);
    }
    loadTodayCount();
  });
}

// Events
btnStart.addEventListener('click', startTimer);
btnPause.addEventListener('click', pauseTimer);
btnReset.addEventListener('click', resetTimer);
btnSkip.addEventListener('click', skipTimer);

modeButtons.forEach(btn => {
  btn.addEventListener('click', () => {
    if (!timerState.isRunning) {
      setMode(btn.dataset.mode);
    }
  });
});

// Expose for other modules
window.toggleTimer = toggleTimer;
window.loadSettingsFromStore = loadSettingsFromStore;

// Init
loadSettingsFromStore();
updateDisplay();