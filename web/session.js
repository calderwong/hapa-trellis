// No browser-readable credentials. Only the typed dependency failure precedes dispatch.
const trellisRequest = (() => {
  const intent = { 'X-Hapa-Intent': 'trellis-dashboard' };
  const base = { cache: 'no-store', credentials: 'same-origin', mode: 'same-origin', redirect: 'error' };
  let generation = 0;
  let pending;
  async function establish() {
    const response = await fetch('/local/session', {
      ...base, method: 'POST', headers: intent, signal: AbortSignal.timeout(10000),
    });
    if (!response.ok || (await response.json()).ok !== true) {
      throw new Error('Session unavailable. Open the dashboard at its literal loopback address and refresh.');
    }
    generation += 1;
  }
  function connect() {
    if (!pending) pending = establish().finally(() => { pending = undefined; });
    return pending;
  }
  return async function request(path, options = {}) {
    if (!generation || pending) await connect();
    const observed = generation;
    const send = () => fetch(path, {
      ...base, method: options.method || 'GET', body: options.body,
      headers: { ...intent, ...(options.body ? { 'Content-Type': 'application/json' } : {}) },
      signal: AbortSignal.timeout(30000),
    });
    let response = await send();
    if (response.status === 401) {
      const detail = (await response.json()).detail;
      if (detail?.code === 'session_required' && detail.phase === 'pre_dispatch') {
        if (generation === observed) await connect();
        response = await send();
      }
    }
    if (!response.ok) throw new Error('Request failed (HTTP ' + response.status + ')');
    return response;
  };
})();
