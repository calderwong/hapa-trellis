const bootstrap = window.__HAPA_TRELLIS_BOOTSTRAP__ || {};
const baseUrl = bootstrap.baseUrl || window.location.origin;
const token = bootstrap.token || '';

const $ = (id) => document.getElementById(id);

function setJson(id, value) {
  $(id).textContent = JSON.stringify(value, null, 2);
}

async function api(path, options = {}) {
  const response = await fetch(`${baseUrl}${path}`, {
    ...options,
    cache: 'no-store',
    headers: {
      ...(options.headers || {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
    },
  });
  const text = await response.text();
  const payload = text ? JSON.parse(text) : {};
  if (!response.ok) {
    throw new Error(payload.detail || response.statusText);
  }
  setJson('response', payload);
  return payload;
}

function kv(target, pairs) {
  target.innerHTML = '';
  for (const [key, value] of pairs) {
    const dt = document.createElement('dt');
    const dd = document.createElement('dd');
    dt.textContent = key;
    dd.textContent = value == null ? '—' : String(value);
    target.append(dt, dd);
  }
}

function card(html) {
  const node = document.createElement('article');
  node.className = 'card';
  node.innerHTML = html;
  return node;
}

async function refresh() {
  const health = await fetch(`${baseUrl}/health`, { cache: 'no-store' }).then((r) => r.json());
  $('healthBadge').textContent = health.ok ? 'health ok' : 'health failed';
  $('healthBadge').className = `badge ${health.ok ? 'good' : 'warn'}`;

  const engine = await api('/v1/engine/status');
  const status = engine.trellis_mac || {};
  $('engineBadge').textContent = status.ready ? 'trellis ready' : 'trellis setup needed';
  $('engineBadge').className = `badge ${status.ready ? 'good' : 'warn'}`;
  kv($('engineStatus'), [
    ['active engine', bootstrap.engine],
    ['trellis found', status.found],
    ['trellis ready', status.ready],
    ['engine dir', status.engine_dir],
    ['engine python', status.engine_python],
    ['missing', (status.missing || []).join(', ') || 'none'],
    ['setup', status.setup_command],
  ]);

  const tasks = await api('/v1/tasks?limit=12');
  $('tasks').replaceChildren(...(tasks.tasks || []).map((task) => card(`
    <strong>${task.status}</strong> <span class="muted">${task.stage}</span>
    <p>${task.task_id}</p>
    <p>${Math.round((task.progress || 0) * 100)}%</p>
    ${task.error ? `<p class="muted">${task.error}</p>` : ''}
  `)));

  const assets = await api('/v1/assets?limit=12');
  $('assets').replaceChildren(...(assets.assets || []).map((asset) => card(`
    <strong>${asset.format}</strong> <span class="muted">${asset.kind}</span>
    <p>${asset.asset_id}</p>
    <p>${asset.bytes} bytes</p>
    <button data-download-asset="${asset.asset_id}">download</button>
  `)));
  for (const button of document.querySelectorAll('[data-download-asset]')) {
    button.addEventListener('click', async () => {
      const assetId = button.getAttribute('data-download-asset');
      const response = await fetch(`${baseUrl}/v1/assets/${assetId}/download`, {
        headers: token ? { Authorization: `Bearer ${token}` } : {},
      });
      const blob = await response.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${assetId}`;
      a.click();
      URL.revokeObjectURL(url);
    });
  }

  const events = await api('/v1/events?limit=20');
  setJson('events', events.events || []);
}

async function queueGeneration(payload) {
  const command = {
    api_version: 'v1',
    command_id: crypto.randomUUID(),
    actor: 'web:hapa-trellis',
    kind: 'generate.3d_asset',
    mode: 'forge',
    payload,
    provenance: { surface: 'web' },
    options: {},
  };
  await api('/v1/commands', { method: 'POST', body: JSON.stringify(command) });
  await refresh();
}

$('refreshButton').addEventListener('click', () => refresh().catch((error) => setJson('response', { ok: false, error: String(error) })));

$('stubButton').addEventListener('click', () => {
  queueGeneration({
    image_path: '/Users/calderwong/Desktop/hapa-trellis/data/test_inputs/hapa_trellis_gradient.png',
    output_format: 'glb',
    quality: 'standard',
    pipeline_type: '512',
    texture_size: 1024,
    engine: 'stub',
  }).catch((error) => setJson('response', { ok: false, error: String(error) }));
});

$('generateButton').addEventListener('click', () => {
  queueGeneration({
    image_path: $('imagePathInput').value,
    output_format: $('formatInput').value,
    quality: 'standard',
    pipeline_type: '512',
    texture_size: 1024,
    engine: $('engineInput').value,
  }).catch((error) => setJson('response', { ok: false, error: String(error) }));
});

refresh().catch((error) => setJson('response', { ok: false, error: String(error) }));
setInterval(() => refresh().catch(() => {}), 5000);
