// node --test demo/server.test.mjs
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { readFile } from 'node:fs/promises';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { after, before, test } from 'node:test';

import { createServer, FILES } from './server.mjs';

let server, port;

/** A request with the path exactly as written. fetch() would tidy "/../" away before sending it. */
function ask(route, { method = 'GET', body, at = port } = {}) {
  return new Promise((resolve, reject) => {
    const req = http.request({ host: '127.0.0.1', port: at, path: route, method, agent: false }, async (res) => {
      const chunks = [];
      for await (const chunk of res) chunks.push(chunk);
      const data = Buffer.concat(chunks);
      resolve({ status: res.statusCode, headers: res.headers, data, text: data.toString() });
    });
    req.on('error', reject);
    req.end(body);
  });
}

before(async () => {
  server = createServer().listen(0, '127.0.0.1');
  await once(server, 'listening');
  port = server.address().port;
});

after(() => server.close());

test('every file is served with its type, and the ledger byte for byte', async () => {
  const types = { html: 'text/html', css: 'text/css', mjs: 'text/javascript', svg: 'image/svg+xml', woff2: 'font/woff2', txt: 'text/plain', jsonl: 'text/plain' };
  for (const name of FILES) {
    const { status, headers, data } = await ask(`/${name}`);
    assert.deepEqual([status, headers['content-type'].split(';')[0], headers['x-content-type-options']], [200, types[name.split('.').at(-1)], 'nosniff'], name);
    if (name !== 'index.html') assert.deepEqual(data, await readFile(name === 'ledger.jsonl' ? path.join(import.meta.dirname, '..', 'forecasts', name) : path.join(import.meta.dirname, 'public', name)), name);
  }
  assert.deepEqual((await ask('/?a=b')).data, (await ask('/index.html')).data);
});

test('anything else is not found, however it is written', async () => {
  const routes = [
    '/server.mjs', '/fixtures/2026-07-15.json', '/public/index.html', '/vendor', '/vendor/', '/vendor/other.mjs', '/forecasts/ledger.jsonl', '/data/audit/load_2026.json', '/INDEX.HTML',
    '/../server.mjs', '/..%2fserver.mjs', '/%2e%2e/server.mjs', '/..\\server.mjs', '//app.mjs', '/./app.mjs', '/app.mjs%00', '/app.mjs/', '/%61pp.mjs', '/vendor/../../server.mjs',
    '/C:/Windows/win.ini', '/__proto__', '/constructor', 'http://127.0.0.1/app.mjs', '*',
  ];
  for (const route of routes) {
    const { status, text } = await ask(route);
    assert.deepEqual([status, text], [404, 'not found'], route);
  }
});

test('nothing can be written', async () => {
  for (const method of ['POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS']) {
    const { status, headers } = await ask('/ledger.jsonl', { method, body: method === 'OPTIONS' ? undefined : '{}' });
    assert.deepEqual([status, headers.allow], [405, 'GET, HEAD'], method);
  }
});

test('HEAD gives the headers of GET and no body', async () => {
  for (const route of ['/', '/app.mjs', '/nothing']) {
    const [head, get] = [await ask(route, { method: 'HEAD' }), await ask(route)];
    assert.deepEqual([head.status, head.headers['content-type'], head.headers['content-length'], head.data.length], [get.status, get.headers['content-type'], String(get.data.length), 0], route);
  }
});

/** Starts the program itself. Resolves with its first line of output, or with its exit code and errors. */
async function start(PORT) {
  const child = spawn(process.execPath, [path.join(import.meta.dirname, 'server.mjs')], { env: { ...process.env, PORT } });
  let errors = '';
  child.stderr.on('data', (chunk) => { errors += chunk; });
  const line = await Promise.race([once(child.stdout, 'data').then(([chunk]) => String(chunk)), once(child, 'close').then(() => null)]);
  return { child, line, errors };
}

test('started as a program it listens on this computer only, and says so if the port is taken', async () => {
  const { child, line } = await start('0');
  try {
    const at = Number(/^Gridcast, with made-up forecasts: http:\/\/127\.0\.0\.1:(\d+)\s*$/.exec(line)[1]);
    assert.equal((await ask('/', { at })).status, 200);
    const outside = Object.values(os.networkInterfaces()).flat().find((a) => a.family === 'IPv4' && !a.internal);
    if (outside) await assert.rejects(fetch(`http://${outside.address}:${at}/`, { signal: AbortSignal.timeout(3000) }));
    const second = await start(String(at));
    assert.deepEqual([second.line, second.child.exitCode], [null, 1]);
    assert.match(second.errors, /is in use/);
  } finally {
    child.kill();
  }
  assert.equal((await start('abc')).child.exitCode, 1);
});
