const $ = (id) => document.getElementById(id);

function formatUptime(seconds) {
  const d = Math.floor(seconds / 86400), h = Math.floor((seconds % 86400) / 3600), m = Math.floor((seconds % 3600) / 60);
  return d ? `${d}d ${h}h` : h ? `${h}h ${m}m` : `${m}m`;
}

async function refresh() {
  try {
    const [status, services, incidents] = await Promise.all([
      fetch('/api/status').then(r => r.json()),
      fetch('/api/services').then(r => r.json()),
      fetch('/api/incidents').then(r => r.json()),
    ]);
    $('globalStatus').textContent = status.healthy ? 'All systems operational' : 'Attention required';
    $('globalStatus').style.color = status.healthy ? '#86efac' : '#fecaca';
    $('serviceCount').textContent = status.service_count;
    $('unhealthyCount').textContent = status.unhealthy_count;
    $('uptime').textContent = formatUptime(status.uptime_seconds);
    $('incidentCount').textContent = incidents.length;
    $('lastUpdated').textContent = `Updated ${new Date(status.timestamp).toLocaleTimeString()}`;
    $('services').innerHTML = services.map(s => `
      <article class="service-card">
        <header><strong>${escapeHtml(s.name)}</strong><span class="dot ${s.status}"></span></header>
        <p title="${escapeHtml(s.url)}">${escapeHtml(s.url)}</p>
        <small>${escapeHtml(s.message)}${s.response_time_ms != null ? ` · ${s.response_time_ms} ms` : ''}</small>
      </article>`).join('');
    $('incidents').innerHTML = incidents.map(i => `
      <tr><td>${new Date(i.created_at).toLocaleString()}</td><td>${escapeHtml(i.service)}</td><td>${escapeHtml(i.message)}</td><td>${escapeHtml(i.status)}</td></tr>`).join('');
  } catch (error) {
    $('globalStatus').textContent = 'Console unavailable';
  }
}

function escapeHtml(value) {
  const node = document.createElement('div');
  node.textContent = value == null ? '' : String(value);
  return node.innerHTML;
}

$('runCheck').addEventListener('click', async () => {
  $('runCheck').disabled = true;
  await fetch('/api/monitor/run', { method: 'POST' });
  await refresh();
  $('runCheck').disabled = false;
});

refresh();
setInterval(refresh, 15000);
