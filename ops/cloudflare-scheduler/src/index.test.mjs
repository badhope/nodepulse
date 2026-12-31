import test from 'node:test';
import assert from 'node:assert/strict';
import worker, { FORMAT_FILES, pickFormat, resolveSubFormat } from './index.js';

const HOST_URL = (path) => new URL(`https://nodepulse.badhope.top${path}`);

test('format table exposes every fixed subscription file including shadowrocket.txt', () => {
  const files = new Set(Object.values(FORMAT_FILES));
  assert.equal(files.size, 21);
  assert.ok(files.has('shadowrocket.txt'));
  assert.ok(files.has('shadowrocket.conf'));
  assert.ok(files.has('clash-asia-fast.yaml'));
  assert.ok(files.has('singbox.json'));
});

test('pickFormat routes common client User-Agents', () => {
  assert.equal(pickFormat('ClashMetaForAndroid/2.10').file, 'clash.yaml');
  assert.equal(pickFormat('Surge iOS/3300').file, 'surge.conf');
  assert.equal(pickFormat('Shadowrocket/2070 CFNetwork').file, 'shadowrocket.conf');
  assert.equal(pickFormat('sing-box 1.11').file, 'singbox.json');
  assert.equal(pickFormat('v2rayNG/1.9').file, 'v2ray.txt');
  assert.equal(pickFormat('curl/8.0'), null);
});

test('resolveSubFormat handles aliases, unknown formats and browser redirect', () => {
  assert.deepEqual(resolveSubFormat(HOST_URL('/sub?format=asia-fast'), ''), { name: 'asia-fast', file: 'clash-asia-fast.yaml' });
  assert.deepEqual(resolveSubFormat(HOST_URL('/sub?format=shadowrocket-txt'), ''), { name: 'shadowrocket-txt', file: 'shadowrocket.txt' });
  assert.deepEqual(resolveSubFormat(HOST_URL('/sub?format=shadowrocket.txt'), ''), { name: 'shadowrockettxt', file: 'shadowrocket.txt' });
  assert.equal(resolveSubFormat(HOST_URL('/sub?format=unknown'), '').status, 400);
  assert.match(resolveSubFormat(HOST_URL('/sub'), 'Mozilla/5.0 Chrome/130').redirect, /#subscribe$/);
  assert.equal(resolveSubFormat(HOST_URL('/sub'), 'curl/8.0').file, 'clash.yaml');
});

test('/sub/formats lists all 21 fixed files', async () => {
  const res = await worker.fetch(new Request('https://nodepulse.badhope.top/sub/formats'), {});
  assert.equal(res.status, 200);
  const body = await res.json();
  assert.equal(body.formats.length, 21);
  assert.ok(body.formats.includes('shadowrocket.txt'));
  assert.match(body.hint, /shadowrocket-txt/);
});

test('/sub?format=shadowrocket-txt proxies to shadowrocket.txt with format headers', async () => {
  const originalFetch = globalThis.fetch;
  let upstream = '';
  globalThis.fetch = async (url) => {
    upstream = String(url);
    return new Response('# links', { status: 200, headers: { 'content-type': 'text/plain' } });
  };
  try {
    const res = await worker.fetch(
      new Request('https://nodepulse.badhope.top/sub?format=shadowrocket-txt', { headers: { 'user-agent': 'curl/8.0' } }),
      { SUB_ORIGIN: 'https://pages.example.test' },
    );
    assert.equal(res.status, 200);
    assert.equal(upstream, 'https://pages.example.test/shadowrocket.txt');
    assert.equal(res.headers.get('X-NodePulse-Format'), 'shadowrocket-txt');
    assert.equal(res.headers.get('X-NodePulse-File'), 'shadowrocket.txt');
    assert.equal(await res.text(), '# links');
  } finally {
    globalThis.fetch = originalFetch;
  }
});
