// ═══════════════════════════════════
// AttendX – Main JavaScript
// ═══════════════════════════════════

document.addEventListener('DOMContentLoaded', function () {

  // ── Sidebar Toggle ──
  const sidebarToggle = document.getElementById('sidebarToggle');
  const sidebar = document.getElementById('sidebar');
  const mainWrapper = document.getElementById('mainWrapper');

  let overlay = document.createElement('div');
  overlay.className = 'sidebar-overlay';
  document.body.appendChild(overlay);

  function isMobile() { return window.innerWidth < 768; }

  if (sidebarToggle) {
    sidebarToggle.addEventListener('click', function () {
      if (isMobile()) {
        sidebar.classList.toggle('open');
        overlay.classList.toggle('show');
      } else {
        const isCollapsed = sidebar.style.transform === 'translateX(-100%)';
        sidebar.style.transform = isCollapsed ? '' : 'translateX(-100%)';
        mainWrapper.style.marginLeft = isCollapsed ? 'var(--sidebar-width)' : '0';
      }
    });
  }

  overlay.addEventListener('click', function () {
    sidebar.classList.remove('open');
    overlay.classList.remove('show');
  });

  // ── Auto-dismiss alerts ──
  setTimeout(function () {
    document.querySelectorAll('.alert.show').forEach(function (el) {
      let bsAlert = bootstrap.Alert.getOrCreateInstance(el);
      bsAlert.close();
    });
  }, 5000);

  // ── Mark attendance status radio ──
  document.querySelectorAll('.status-radio-label input').forEach(function (radio) {
    radio.addEventListener('change', function () {
      const group = this.closest('.status-radio-group');
      group.querySelectorAll('.status-radio-label').forEach(l => l.classList.remove('selected'));
      this.closest('.status-radio-label').classList.add('selected');
    });
  });

  // ── Notifications ──
  window.markAllRead = function () {
    fetch('/notifications/read-all/', {
      method: 'GET',
      headers: { 'X-CSRFToken': getCookie('csrftoken') }
    }).then(() => {
      document.querySelectorAll('.notif-item.unread').forEach(el => el.classList.remove('unread'));
      document.querySelector('.notif-dot')?.remove();
    });
  };

  // ── Attendance Chart (student dashboard) ──
  const chartCanvas = document.getElementById('attendanceChart');
  if (chartCanvas) {
    const rawData = JSON.parse(chartCanvas.dataset.stats || '{}');
    const labels = Object.keys(rawData);
    const present = labels.map(l => rawData[l].present || 0);
    const absent = labels.map(l => rawData[l].absent || 0);
    const late = labels.map(l => rawData[l].late || 0);

    new Chart(chartCanvas, {
      type: 'bar',
      data: {
        labels,
        datasets: [
          { label: 'Present', data: present, backgroundColor: '#10b981', borderRadius: 6 },
          { label: 'Absent', data: absent, backgroundColor: '#ef4444', borderRadius: 6 },
          { label: 'Late', data: late, backgroundColor: '#f59e0b', borderRadius: 6 },
        ]
      },
      options: {
        responsive: true,
        plugins: {
          legend: { position: 'top' },
          tooltip: { mode: 'index', intersect: false }
        },
        scales: {
          x: { stacked: false, grid: { display: false } },
          y: { beginAtZero: true, grid: { color: '#f1f5f9' } }
        }
      }
    });
  }

  // ── Session summary donut chart ──
  const donutCanvas = document.getElementById('sessionDonut');
  if (donutCanvas) {
    const data = JSON.parse(donutCanvas.dataset.summary || '{}');
    new Chart(donutCanvas, {
      type: 'doughnut',
      data: {
        labels: ['Present', 'Absent', 'Late', 'Excused'],
        datasets: [{
          data: [data.present || 0, data.absent || 0, data.late || 0, data.excused || 0],
          backgroundColor: ['#10b981', '#ef4444', '#f59e0b', '#2563eb'],
          borderWidth: 2,
          borderColor: '#fff',
        }]
      },
      options: {
        responsive: true,
        cutout: '70%',
        plugins: {
          legend: { position: 'bottom' }
        }
      }
    });
  }

  // ── Select All / None for attendance ──
  const selectAllBtn = document.getElementById('markAllPresent');
  if (selectAllBtn) {
    selectAllBtn.addEventListener('click', function () {
      document.querySelectorAll('input[value="present"]').forEach(r => {
        r.checked = true;
        r.dispatchEvent(new Event('change'));
      });
    });
  }

  const selectAllAbsent = document.getElementById('markAllAbsent');
  if (selectAllAbsent) {
    selectAllAbsent.addEventListener('click', function () {
      document.querySelectorAll('input[value="absent"]').forEach(r => {
        r.checked = true;
        r.dispatchEvent(new Event('change'));
      });
    });
  }

  // ── Search filter table ──
  const tableSearch = document.getElementById('tableSearch');
  if (tableSearch) {
    tableSearch.addEventListener('input', function () {
      const val = this.value.toLowerCase();
      document.querySelectorAll('.searchable-row').forEach(function (row) {
        row.style.display = row.textContent.toLowerCase().includes(val) ? '' : 'none';
      });
    });
  }

  // ── CSRF helper ──
  function getCookie(name) {
    let cookieValue = null;
    if (document.cookie && document.cookie !== '') {
      document.cookie.split(';').forEach(function (cookie) {
        cookie = cookie.trim();
        if (cookie.startsWith(name + '=')) {
          cookieValue = decodeURIComponent(cookie.slice(name.length + 1));
        }
      });
    }
    return cookieValue;
  }

  // ── Percentage bar animation on load ──
  document.querySelectorAll('.pct-bar-fill').forEach(function (bar) {
    const target = bar.style.width;
    bar.style.width = '0';
    setTimeout(() => { bar.style.width = target; }, 100);
  });

  // ── Tooltip init ──
  document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach(function (el) {
    new bootstrap.Tooltip(el);
  });

});
