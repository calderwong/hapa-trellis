const $ = (id) => document.getElementById(id);

function setJson(id, value) {
  $(id).textContent = JSON.stringify(value, null, 2);
}

async function api(path, options = {}) {
  const payload = await (await trellisRequest(path, options)).json();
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

function card(...lines) {
  const node = document.createElement('article');
  node.className = 'card';
  lines.forEach((line, index) => {
    const element = document.createElement(index === 0 ? 'strong' : 'p');
    element.textContent = String(line);
    node.appendChild(element);
  });
  return node;
}

async function download(assetId) {
  const response = await trellisRequest('/v1/assets/' + encodeURIComponent(assetId) + '/download');
  const url = URL.createObjectURL(await response.blob());
  try {
    const link = document.createElement('a');
    link.href = url;
    link.download = assetId;
    link.click();
  } finally {
    URL.revokeObjectURL(url);
  }
}

async function refresh() {
  const health = await fetch('/health', { cache: 'no-store', signal: AbortSignal.timeout(10000) }).then(r => r.json());
  $('healthBadge').textContent = health.ok ? 'health ok' : 'health failed';
  $('healthBadge').className = `badge ${health.ok ? 'good' : 'warn'}`;

  const capabilities = await api('/capabilities');
  const engine = await api('/v1/engine/status');
  const status = engine.trellis_mac || {};
  $('engineBadge').textContent = status.ready ? 'trellis ready' : 'trellis setup needed';
  $('engineBadge').className = `badge ${status.ready ? 'good' : 'warn'}`;
  kv($('engineStatus'), [
    ['active engine', capabilities.active_engine],
    ['trellis found', status.found],
    ['trellis ready', status.ready],
    ['engine dir', status.engine_dir],
    ['engine python', status.engine_python],
    ['missing', (status.missing || []).join(', ') || 'none'],
    ['setup', status.setup_command],
  ]);

  const tasks = await api('/v1/tasks?limit=12');
  $('tasks').replaceChildren(...tasks.tasks.map(task =>
    card(task.status, task.stage, task.task_id, Math.round((task.progress || 0) * 100) + '%', task.error || '')
  ));
  if (!tasks.tasks.length) $('tasks').textContent = 'No tasks yet.';

  const assets = await api('/v1/assets?limit=12');
  $('assets').replaceChildren(...assets.assets.map(asset => {
    const row = card(asset.format, asset.kind, asset.asset_id, asset.bytes + ' bytes');
    const button = document.createElement('button');
    button.textContent = 'Download';
    button.addEventListener('click', async () => {
      button.disabled = true;
      button.textContent = 'Downloading…';
      try { await download(asset.asset_id); }
      catch (error) { $('activity').textContent = error.message; }
      finally { button.disabled = false; button.textContent = 'Download'; }
    });
    row.appendChild(button);
    return row;
  }));
  if (!assets.assets.length) $('assets').textContent = 'No assets yet.';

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
  return api('/v1/commands', { method: 'POST', body: JSON.stringify(command) });
}

let refreshing;
let timer;
function update() {
  if (refreshing) return refreshing;
  clearTimeout(timer);
  $('refreshButton').disabled = true;
  $('connection').textContent = 'Refreshing…';
  refreshing = refresh().then(() => {
    $('connection').textContent = 'Connected · ' + new Date().toLocaleTimeString();
    timer = setTimeout(update, 5000);
  }).catch(error => {
    $('connection').textContent = error.message + ' · Data may be stale. Select Refresh Runtime to reconnect.';
    $('healthBadge').textContent = 'refresh stopped';
    $('healthBadge').className = 'badge warn';
  }).finally(() => {
    refreshing = null;
    $('refreshButton').disabled = false;
  });
  return refreshing;
}

async function submit(stub) {
  const path = $('imagePathInput').value.trim();
  if (!path) {
    $('activity').textContent = 'Enter an authorized local image path first.';
    $('imagePathInput').focus();
    return;
  }
  $('generateButton').disabled = $('stubButton').disabled = true;
  $('activity').textContent = 'Submitting a generation task…';
  try {
    const result = await queueGeneration({
      image_path: path, output_format: stub ? 'glb' : $('formatInput').value,
      quality: 'standard', pipeline_type: '512', texture_size: 1024,
      engine: stub ? 'stub' : $('engineInput').value,
    });
    $('activity').textContent = 'Queued ' + result.task.task_id;
    await update();
  } catch (error) {
    $('activity').textContent = error.message + ' · Check Task Queue before submitting again.';
  } finally {
    $('generateButton').disabled = $('stubButton').disabled = false;
  }
}

$('refreshButton').addEventListener('click', update);
$('stubButton').addEventListener('click', () => submit(true));
$('generateButton').addEventListener('click', () => submit(false));
for (const button of document.querySelectorAll('[data-doc]')) {
  button.addEventListener('click', async () => {
    const buttons = document.querySelectorAll('[data-doc]');
    buttons.forEach(b => b.disabled = true);
    $('guide').textContent = 'Loading guide…';
    try {
      const doc = await (await trellisRequest('/v1/docs/' + button.dataset.doc)).json();
      $('guide').textContent = doc.source + '\n\n' + doc.body;
    } catch (error) {
      $('guide').textContent = error.message + ' · Select the guide to retry.';
    } finally { buttons.forEach(b => b.disabled = false); }
  });
}
update();
