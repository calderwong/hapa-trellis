const { app, BrowserWindow, dialog } = require('electron');
const { spawn, spawnSync } = require('node:child_process');
const fs = require('node:fs');
const http = require('node:http');
const net = require('node:net');
const path = require('node:path');

const ROOT = path.resolve(__dirname, '..');
const DEFAULT_HOST = '127.0.0.1';
const DEFAULT_PORT = 8750;
const HOST = String(process.env.HAPA_TRELLIS_HOST || DEFAULT_HOST);
const requestedPort = Number.parseInt(String(process.env.HAPA_TRELLIS_PORT || DEFAULT_PORT), 10);
let activePort = Number.isFinite(requestedPort) && requestedPort > 0 ? requestedPort : DEFAULT_PORT;
let serverProcess = null;
let mainWindow = null;
let startupError = '';

function baseUrl() {
  return 'http://' + (HOST === '::1' ? '[::1]' : HOST) + ':' + activePort;
}

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function canListen(port) {
  return new Promise((resolve) => {
    const tester = net.createServer();
    tester.unref();
    tester.once('error', () => resolve(false));
    tester.once('listening', () => tester.close(() => resolve(true)));
    tester.listen({ host: HOST, port, exclusive: true });
  });
}

function requestJson(endpoint, method = 'GET', cookie = '') {
  return new Promise((resolve, reject) => {
    const req = http.request(
      {
        hostname: HOST,
        port: activePort,
        path: endpoint,
        method,
        headers: {
          Origin: baseUrl(),
          'Sec-Fetch-Site': 'same-origin',
          'X-Hapa-Intent': 'trellis-dashboard',
          ...(cookie ? { Cookie: cookie } : {}),
        },
      },
      (res) => {
        const issued = res.headers['set-cookie']?.[0]?.split(';')[0];
        let raw = '';
        res.setEncoding('utf8');
        res.on('data', (chunk) => {
          if (raw.length + chunk.length > 65536) {
            req.destroy(new Error('Unexpected response size'));
            return;
          }
          raw += chunk;
        });
        res.on('end', () => {
          let payload = {};
          if (raw) {
            try {
              payload = JSON.parse(raw);
            } catch {
              reject(new Error(`Invalid JSON from ${endpoint}`));
              return;
            }
          }
          if (Number(res.statusCode || 0) >= 200 && Number(res.statusCode || 0) < 300) {
            resolve({ payload, issued });
            return;
          }
          reject(new Error(`HTTP ${res.statusCode} from ${endpoint}`));
        });
      },
    );
    req.setTimeout(2000, () => req.destroy(new Error('Local request timed out')));
    req.on('error', reject);
    req.end();
  });
}

function pythonVersion(bin) {
  const result = spawnSync(bin, ['-c', 'import sys; print(".".join(map(str, sys.version_info[:3])))'], {
    cwd: ROOT,
    encoding: 'utf8',
  });
  if (result.status !== 0) return null;
  return String(result.stdout || '').trim();
}

function versionAtLeast(version, major, minor) {
  const parts = String(version || '').split('.').map((part) => Number.parseInt(part, 10));
  return parts[0] > major || (parts[0] === major && parts[1] >= minor);
}

function resolvePython() {
  const candidates = [
    process.env.HAPA_TRELLIS_PYTHON,
    path.join(ROOT, '.venv', 'bin', 'python'),
    'python3.11',
    'python3',
  ].filter(Boolean);
  for (const candidate of candidates) {
    const version = pythonVersion(candidate);
    if (version && versionAtLeast(version, 3, 11)) return candidate;
  }
  throw new Error('Python 3.11+ is required. Run scripts/launch_hapa_trellis.sh --setup with a Python 3.11 interpreter.');
}

function ensureVenv() {
  const cli = path.join(ROOT, '.venv', 'bin', 'hapa-trellis');
  if (fs.existsSync(cli)) return;
  const python = resolvePython();
  const setup = spawnSync('bash', [path.join(ROOT, 'scripts', 'launch_hapa_trellis.sh'), '--setup'], {
    cwd: ROOT,
    env: { ...process.env, PYTHON_BIN: python, HAPA_TRELLIS_ROOT: ROOT },
    encoding: 'utf8',
  });
  if (setup.status !== 0) {
    throw new Error(`Failed to setup hapa-trellis venv.\n${setup.stdout || ''}${setup.stderr || ''}`.trim());
  }
}

function healthLooksLikeTrellis(health) {
  const pyVersion = health && health.runtime && health.runtime.python_version;
  return Boolean(
    health &&
      health.ok === true &&
      health.service === 'hapa-trellis' &&
      health.node === '.hapaTrellis' &&
      health.auth &&
      health.auth.local_session === '/local/session' &&
      health.auth.session_method === 'POST' &&
      versionAtLeast(pyVersion, 3, 11),
  );
}

async function existingServerIsUsable() {
  try {
    const { payload: health } = await requestJson('/health');
    if (!healthLooksLikeTrellis(health)) return false;
    const { issued } = await requestJson('/local/session', 'POST');
    if (!issued || !issued.startsWith('hapa_trellis_' + activePort + '=')) return false;
    const { payload: capabilities } = await requestJson('/capabilities', 'GET', issued);
    return Boolean(capabilities && capabilities.hapa_protocol && capabilities.hapa_protocol.ui_cli_api_parity);
  } catch {
    return false;
  }
}

function startServer() {
  ensureVenv();
  startupError = '';
  const cli = path.join(ROOT, '.venv', 'bin', 'hapa-trellis');
  serverProcess = spawn(cli, ['serve'], {
    cwd: ROOT,
    env: {
      ...process.env,
      HAPA_TRELLIS_ROOT: ROOT,
      HAPA_TRELLIS_HOST: HOST,
      HAPA_TRELLIS_PORT: String(activePort),
    },
    stdio: 'pipe',
  });
  serverProcess.stdout.on('data', (chunk) => process.stdout.write(`[hapa-trellis] ${chunk}`));
  serverProcess.stderr.on('data', (chunk) => {
    const text = String(chunk || '').trim();
    if (text) startupError = text;
    process.stderr.write(`[hapa-trellis] ${chunk}`);
  });
  serverProcess.on('exit', (code, signal) => {
    if (!startupError && code && code !== 0) startupError = `hapa-trellis exited early with code=${code} signal=${signal || 'none'}`;
    serverProcess = null;
  });
}

async function waitForServer(timeoutMs = 45000) {
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    if (!serverProcess && startupError) throw new Error(startupError);
    if (await existingServerIsUsable()) return;
    await sleep(500);
  }
  throw new Error(startupError || `Timed out waiting for ${baseUrl()}`);
}

async function ensureServer() {
  if (!['127.0.0.1', '::1'].includes(HOST)) throw new Error('Use a literal loopback host.');
  if (await existingServerIsUsable()) return;
  if (!(await canListen(activePort))) {
    throw new Error('Port in use by an incompatible or unavailable service. Check it before starting a second worker.');
  }
  startServer();
  await waitForServer();
}

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 1440,
    height: 940,
    minWidth: 1100,
    minHeight: 720,
    title: '.hapaTrellis Desktop',
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: true,
    },
  });
  mainWindow.loadURL(`${baseUrl()}/?desktop=electron&cacheBust=${Date.now()}`);
  mainWindow.on('closed', () => {
    mainWindow = null;
  });
}

function stopServer() {
  if (!serverProcess) return;
  serverProcess.kill('SIGTERM');
  serverProcess = null;
}

app.whenReady().then(async () => {
  try {
    await ensureServer();
  } catch (err) {
    dialog.showErrorBox('Hapa Trellis Startup Failed', String(err && err.message ? err.message : err));
    app.quit();
    return;
  }
  createWindow();
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});

app.on('before-quit', () => {
  stopServer();
});
