async function loadStats() {
  const history = await window.api.getHistory();
  const today = new Date().toISOString().split('T')[0];
  const todayData = history[today] || { completed: 0, totalWorkMinutes: 0 };

  document.getElementById('stat-completed').textContent = todayData.completed;
  document.getElementById('stat-minutes').textContent = todayData.totalWorkMinutes;

  const historyList = document.getElementById('history-list');
  const dates = Object.keys(history).sort((a, b) => b.localeCompare(a));

  if (dates.length === 0) {
    historyList.innerHTML = '<div class="empty-state">暂无历史记录</div>';
    return;
  }

  historyList.innerHTML = dates.map(date => {
    const data = history[date];
    const isToday = date === today;
    return `
      <div class="history-item">
        <span class="history-date">${isToday ? '今天' : date}</span>
        <span class="history-stats">${data.completed} 个番茄 · ${data.totalWorkMinutes} 分钟</span>
      </div>
    `;
  }).join('');
}

window.loadStats = loadStats;