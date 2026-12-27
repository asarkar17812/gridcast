// node --test demo/server.test.mjs
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdir, mkdtemp, readdir, readFile, rm, symlink, writeFile } from 'node:fs/promises';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { after, before, test } from 'node:test';

import { createServer } from './server.mjs';

const LEDGER = '{"day": "2026-12-25", "set": "main",  "made_at": "2026-12-24T17:28:42-05:00", "forecast_sha256": "05ff"}\n';
let root, server, port;

const fixture = (date, changes = {}) => ({
  date, name: `Day ${date}`, issued_at: `${date}T14:00:00Z`, timezone: 'America/New_York', source: 'Gridcast synthetic demo', simulated: true,
  hours: [{ start: `${date}T05:00:00Z`, q05: 1, q25: 2, q50: 3, q75: 4, q95: 5, baseline: 3 }], ...changes,
});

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
  root = await mkdtemp(path.join(os.tmpdir(), 'gridcast-demo-'));
  const [fixtures, assets] = [path.join(root, 'fixtures'), path.join(root, 'public')];
  await mkdir(path.join(fixtures, '2026-12-24.json'), { recursive: true }); // a folder with the name of a day
  await mkdir(assets);
  await writeFile(path.join(root, 'secret.json'), '{"secret": 1}');
  // written out of order, and with spacing that a new JSON.stringify would not keep
  for (const day of ['2026-11-01', '2026-03-08', '2026-07-15']) await writeFile(path.join(fixtures, `${day}.json`), `${JSON.stringify(fixture(day), null, 3)}\n\n`);
  await writeFile(path.join(fixtures, 'notes.json'), '{}');
  await writeFile(path.join(fixtures, '2026-07-15.json.bak'), '{}');
  await mkdir(path.join(root, 'forecasts'));
  await writeFile(path.join(root, 'forecasts', 'ledger.jsonl'), LEDGER);
  for (const name of ['index.html', 'styles.css', 'app.js', 'icon.svg', 'other.js']) await writeFile(path.join(assets, name), `this is ${name}`);
  server = createServer({ fixtures, assets, root });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  port = server.address().port;
});

after(async () => {
  server.close();
  await rm(root, { recursive: true, force: true });
});

test('the days are listed in order, and nothing else is', async () => {
  const { status, headers, text } = await ask('/api/days');
  assert.equal(status, 200);
  assert.match(headers['content-type'], /^application\/json/);
  assert.deepEqual(JSON.parse(text), { days: ['2026-03-08', '2026-07-15', '2026-11-01'].map((date) => ({ date, name: `Day ${date}` })) });
});

test('a forecast is the fixture, byte for byte', async () => {
  const { status, headers, data } = await ask('/api/forecast/2026-07-15');
  assert.equal(status, 200);
  assert.match(headers['content-type'], /^application\/json/);
  assert.deepEqual(data, await readFile(path.join(root, 'fixtures', '2026-07-15.json')));
});

test('the ledger is sent byte for byte, and the record is read from it', async () => {
  const { status, headers, text } = await ask('/api/ledger');
  assert.deepEqual([status, headers['content-type'], text], [200, 'text/plain; charset=utf-8', LEDGER]);
  assert.deepEqual(JSON.parse((await ask('/api/record')).text), { days: [{ day: '2026-12-25', saved_at: '2026-12-24T17:28:42-05:00', minutes_before: 391, checksum: '05ff' }], missed: [] });
});

test('the page and its files are served with their types', async () => {
  for (const [route, name, type] of [['/', 'index.html', 'text/html'], ['/index.html', 'index.html', 'text/html'], ['/styles.css', 'styles.css', 'text/css'], ['/app.js', 'app.js', 'text/javascript'], ['/icon.svg', 'icon.svg', 'image/svg+xml']]) {
    const { status, headers, text } = await ask(route);
    assert.deepEqual([status, text], [200, `this is ${name}`], route);
    assert.ok(headers['content-type'].startsWith(type) && headers['x-content-type-options'] === 'nosniff', route);
  }
  assert.equal((await ask('/app.js?v=2')).status, 200);
});

test('anything else is not found, however it is written', async () => {
  const routes = [
    '/other.js', '/server.mjs', '/fixtures/2026-07-15.json', '/public/index.html', '/api', '/api/', '/api/days/', '/api/forecast', '/api/forecast/', '/API/days', '/api/ledger.jsonl', '/forecasts/ledger.jsonl', '/data/audit/load_2026.json',
    '/api/forecast/2026-07-16', '/api/forecast/2026-12-24', '/api/forecast/notes', '/api/forecast/2026-07-15.json', '/api/forecast/2026-07-15/', '/api/forecast/2026-7-15',
    '/../secret.json', '/../fixtures/2026-07-15.json', '/..%2fsecret.json', '/%2e%2e/secret.json', '/..\\secret.json', '//secret.json', '/./app.js', '/app.js%00', '/app.js/', '/%61pp.js',
    '/api/forecast/../../secret', '/api/forecast/..%2f..%2fsecret', '/api/forecast/%2e%2e%5csecret', '/api/forecast/2026-07-15%00', '/api/forecast/2026-07-15%0a',
    '/C:/Windows/win.ini', '/__proto__', '/constructor', 'http://127.0.0.1/app.js', '*',
  ];
  for (const route of routes) {
    const { status, text } = await ask(route);
    assert.deepEqual([status, text], [404, '{"error":"not found"}'], route);
  }
});

test('nothing can be written', async () => {
  const contents = async () => (await readdir(root, { recursive: true })).sort();
  const earlier = await contents();
  for (const method of ['POST', 'PUT', 'PATCH', 'DELETE', 'OPTIONS']) {
    for (const route of ['/', '/api/days', '/api/forecast/2026-07-15', '/api/forecast/2030-01-01', '/../secret.json']) {
      const { status, headers } = await ask(route, { method, body: method === 'OPTIONS' ? undefined : '{"date": "2030-01-01"}' });
      assert.deepEqual([status, headers.allow], [405, 'GET, HEAD'], `${method} ${route}`);
    }
  }
  assert.deepEqual(await contents(), earlier);
});

test('HEAD gives the headers of GET and no body', async () => {
  for (const route of ['/', '/api/days', '/api/forecast/2026-07-15', '/nothing']) {
    const [head, get] = [await ask(route, { method: 'HEAD' }), await ask(route)];
    assert.deepEqual([head.status, head.headers['content-type'], head.headers['content-length'], head.data.length], [get.status, get.headers['content-type'], String(get.data.length), 0], route);
  }
});

test('a file that is not marked as made up is never sent', async () => {
  const folder = path.join(root, 'bad');
  await mkdir(folder);
  const bad = {
    '2026-01-01': JSON.stringify(fixture('2026-01-01', { simulated: false })),
    '2026-01-02': JSON.stringify(fixture('2026-01-02', { simulated: 'true' })),
    '2026-01-03': JSON.stringify(fixture('2026-01-03', { source: 'NYISO' })),
    '2026-01-04': JSON.stringify(fixture('2026-01-05')), // another day's file
    '2026-01-06': '{"date": "2026-01-06", "simul',
    '2026-01-07': 'null',
  };
  for (const [day, text] of Object.entries(bad)) await writeFile(path.join(folder, `${day}.json`), text);
  const other = createServer({ fixtures: folder, assets: folder }).listen(0, '127.0.0.1');
  await once(other, 'listening');
  try {
    assert.equal((await ask('/api/days', { at: other.address().port })).text, '{"days":[]}');
    for (const day of Object.keys(bad)) {
      const { status, text } = await ask(`/api/forecast/${day}`, { at: other.address().port });
      assert.deepEqual([status, text], [500, '{"error":"this file is not a valid demo fixture"}'], day);
    }
  } finally {
    other.close();
  }
});

test('a link to a file elsewhere is not followed', async (t) => {
  const folder = path.join(root, 'linked');
  await mkdir(folder);
  await writeFile(path.join(root, 'outside.json'), JSON.stringify(fixture('2026-02-01')));
  try {
    await symlink(path.join(root, 'outside.json'), path.join(folder, '2026-02-01.json'));
  } catch (error) {
    return t.skip(`no links here: ${error.code}`); // Windows allows them only to some users
  }
  const other = createServer({ fixtures: folder, assets: folder }).listen(0, '127.0.0.1');
  await once(other, 'listening');
  try {
    assert.equal((await ask('/api/days', { at: other.address().port })).text, '{"days":[]}');
    assert.equal((await ask('/api/forecast/2026-02-01', { at: other.address().port })).status, 404);
  } finally {
    other.close();
  }
});

test('missing folders are an empty demo and not a crash', async () => {
  const other = createServer({ fixtures: path.join(root, 'none'), assets: path.join(root, 'none') }).listen(0, '127.0.0.1');
  await once(other, 'listening');
  try {
    const at = other.address().port;
    assert.equal((await ask('/api/days', { at })).text, '{"days":[]}');
    assert.equal((await ask('/', { at })).status, 404);
  } finally {
    other.close();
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
    assert.equal((await ask('/api/days', { at })).status, 200);
    const outside = Object.values(os.networkInterfaces()).flat().find((a) => a.family === 'IPv4' && !a.internal);
    if (outside) await assert.rejects(fetch(`http://${outside.address}:${at}/api/days`, { signal: AbortSignal.timeout(3000) }));
    const second = await start(String(at));
    assert.deepEqual([second.line, second.child.exitCode], [null, 1]);
    assert.match(second.errors, /is in use/);
  } finally {
    child.kill();
  }
  assert.equal((await start('abc')).child.exitCode, 1);
});
