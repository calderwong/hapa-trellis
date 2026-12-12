// Exercise the shipped request helper without a network, timer loop or DOM.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../web/session.js'), 'utf8');
const expired = () => Response.json({detail: {code:'session_required',phase:'pre_dispatch'}}, {status:401});
const post = {method:'POST',body:'{"kind":"test"}'};

function client(responses) {
  const calls = [];
  const fetch = async (route, options) => {
    calls.push(route);
    assert.equal(options.credentials,'same-origin');
    assert.equal(options.headers['X-Hapa-Intent'],'trellis-dashboard');
    assert(!options.headers.Authorization);
    if (route === '/local/session') {
      assert.equal(options.method,'POST');
      assert.equal(options.body, undefined);
      return Response.json({ok:true});
    }
    assert.equal(options.body,post.body);
    const reply = responses.shift();
    if (reply instanceof Error) throw reply;
    return reply;
  };
  const request = vm.runInNewContext(source + '\ntrellisRequest', { fetch, AbortSignal });
  return {calls, send: () => request('/v1/commands',post)};
}

(async () => {
  const one = client([expired(), Response.json({ok:true})]);
  await one.send();
  assert.deepEqual(one.calls,['/local/session','/v1/commands','/local/session','/v1/commands']);
  const second = client([expired(),expired()]);
  await assert.rejects(second.send, /401/);
  assert.equal(second.calls.length,4);
  for (const reply of [new Error('ambiguous'), new Response('',{status:500}),
      Response.json({detail:{code:'session_required'}},{status:401}),
      new Response('',{status:403})]) {
    const stop = client([reply]);
    await assert.rejects(stop.send);
    assert.equal(stop.calls.length,2);
  }
  const pair = client([expired(),expired(),Response.json({}),Response.json({})]);
  await Promise.all([pair.send(),pair.send()]);
  assert.equal(pair.calls.filter(s=>s==='/local/session').length,2);
  console.log('PASS · shared session, coalesced recovery, one retry, no ambiguous replay');
})().catch(error => {console.error(error);process.exitCode=1;});
