// node --test demo/server.test.mjs
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { existsSync } from 'node:fs';
import { mkdir, mkdtemp, readdir, readFile, rm, symlink, writeFile } from 'node:fs/promises';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { after, before, test } from 'node:test';

import { createServer } from './server.mjs';

const REAL_FIXTURES = path.join(import.meta.dirname, 'fixtures');
let root, server, port;

const fixture = (date, changes = {}) => ({
  date, issued_at: `${date}T14:00:00Z`, timezone: 'America/New_York', source: 'Gridcast synthetic demo', simulated: true,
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
  for (const name of ['index.html', 'styles.css', 'app.js', 'other.js']) await writeFile(path.join(assets, name), `this is ${name}`);
  server = createServer({ fixtures, assets });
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
  assert.deepEqual(JSON.parse(text), { days: ['2026-03-08', '2026-07-15', '2026-11-01'] });
});

test('a forecast is the fixture, byte for byte', async () => {
  const { status, headers, data } = await ask('/api/forecast/2026-07-15');
  assert.equal(status, 200);
  assert.match(headers['content-type'], /^application\/json/);
  assert.deepEqual(data, await readFile(path.join(root, 'fixtures', '2026-07-15.json')));
});

test('the four pages are served with their types', async () => {
  for (const [route, name, type] of [['/', 'index.html', 'text/html'], ['/index.html', 'index.html', 'text/html'], ['/styles.css', 'styles.css', 'text/css'], ['/app.js', 'app.js', 'text/javascript']]) {
    const { status, headers, text } = await ask(route);
    assert.deepEqual([status, text], [200, `this is ${name}`], route);
    assert.ok(headers['content-type'].startsWith(type) && headers['x-content-type-options'] === 'nosniff', route);
  }
  assert.equal((await ask('/app.js?v=2')).status, 200);
});

test('anything else is not found, however it is written', async () => {
  const routes = [
    '/other.js', '/server.mjs', '/fixtures/2026-07-15.json', '/public/index.html', '/api', '/api/', '/api/days/', '/api/forecast', '/api/forecast/', '/API/days',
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
    const at = Number(/^Gridcast demo with made-up data: http:\/\/127\.0\.0\.1:(\d+)\s*$/.exec(line)[1]);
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

test('the real fixtures keep to the agreed form', { skip: !existsSync(REAL_FIXTURES) && 'demo/fixtures is not there yet' }, async () => {
  const hoursOf = { '2026-03-08': 23, '2026-07-15': 24, '2026-11-01': 25 }; // the clocks change on the first and the last
  assert.deepEqual((await readdir(REAL_FIXTURES)).filter((n) => n.endsWith('.json')).sort(), Object.keys(hoursOf).map((d) => `${d}.json`));
  const local = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', dateStyle: 'short', timeStyle: 'short', hourCycle: 'h23' });
  const utc = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{3})?Z$/;
  for (const [day, count] of Object.entries(hoursOf)) {
    const f = JSON.parse(await readFile(path.join(REAL_FIXTURES, `${day}.json`), 'utf8'));
    assert.deepEqual(Object.keys(f).sort(), ['date', 'hours', 'issued_at', 'simulated', 'source', 'timezone'], day);
    assert.deepEqual([f.date, f.timezone, f.source, f.simulated, f.hours.length], [day, 'America/New_York', 'Gridcast synthetic demo', true, count], day);
    assert.match(f.issued_at, utc);
    assert.ok(Date.parse(f.issued_at) < Date.parse(f.hours[0].start), `${day} was issued before it began`);
    assert.equal(local.format(new Date(f.hours[0].start)), `${day}, 00:00`);
    f.hours.forEach((hour, i) => {
      const levels = [hour.q05, hour.q25, hour.q50, hour.q75, hour.q95];
      assert.deepEqual(Object.keys(hour).sort(), ['baseline', 'q05', 'q25', 'q50', 'q75', 'q95', 'start'], `${day} hour ${i}`);
      assert.match(hour.start, utc);
      assert.equal(Date.parse(hour.start), Date.parse(f.hours[0].start) + i * 3_600_000, `${day} hour ${i}`);
      assert.ok([...levels, hour.baseline].every(Number.isInteger), `${day} hour ${i}: whole MW`);
      assert.deepEqual(levels, levels.toSorted((a, b) => a - b), `${day} hour ${i}: the levels rise`);
    });
  }
});
