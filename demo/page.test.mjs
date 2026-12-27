// The page in a real browser, spoken to over Chrome's own protocol, so that no package is needed. Without Chrome these
// tests are skipped, except on GitHub, where it is always there. CHROME names another place to look for it.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { existsSync } from 'node:fs';
import { cp, mkdtemp, readdir, readFile, rm, writeFile } from 'node:fs/promises';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { after, before, test } from 'node:test';

import { exportPage } from './export.mjs';
import { createServer } from './server.mjs';

const chrome = [
  process.env.CHROME, '/usr/bin/google-chrome', '/usr/bin/chromium', '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
  'C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe', 'C:\\Program Files (x86)\\Google\\Chrome\\Application\\chrome.exe',
].find((file) => file && existsSync(file));
const skip = !chrome && !process.env.CI && 'Chrome was not found';
const REPO = path.join(import.meta.dirname, '..');
let temp, browser, socket, server, home, calls = 0;
const waiting = new Map(), listeners = new Set();

const send = (method, params = {}, sessionId) => new Promise((resolve, reject) => {
  waiting.set(++calls, { resolve, reject });
  socket.send(JSON.stringify({ id: calls, method, params, sessionId }));
});

const listen = async (given) => {
  given.listen(0, '127.0.0.1');
  await once(given, 'listening');
  return `http://127.0.0.1:${given.address().port}/`;
};

/** Opens an address. run() evaluates code in it; problems collects errors, blocked files and failed requests. */
async function open(url, { width = 1280, height = 900 } = {}) {
  const { targetId } = await send('Target.createTarget', { url: 'about:blank' });
  const { sessionId } = await send('Target.attachToTarget', { targetId, flatten: true });
  const problems = [];
  listeners.add((event) => {
    if (event.sessionId !== sessionId) return;
    if (event.method === 'Runtime.exceptionThrown') problems.push(event.params.exceptionDetails.text);
    if (event.method === 'Log.entryAdded') problems.push(event.params.entry.text);
  });
  await send('Runtime.enable', {}, sessionId);
  await send('Log.enable', {}, sessionId);
  await send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: false }, sessionId);
  await send('Page.navigate', { url }, sessionId);
  const run = async (code) => {
    const { result, exceptionDetails } = await send('Runtime.evaluate', { expression: code, awaitPromise: true, returnByValue: true }, sessionId);
    if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text);
    return result.value;
  };
  const until = async (code) => {
    for (const end = Date.now() + 10_000; Date.now() < end; await new Promise((r) => setTimeout(r, 50))) if (await run(code).catch(() => false)) return;
    throw new Error(`never true: ${code}`);
  };
  const text = (selector) => run(`document.querySelector('${selector}').textContent`);
  const press = (selector) => run(`document.querySelector('${selector}').click()`);
  return { run, until, text, press, problems };
}

const READY = "!document.getElementById('forecast').hidden && document.querySelectorAll('#scores tr').length === 4 && document.querySelector('#saved tr') !== null";

before(async () => {
  if (skip) return;
  temp = await mkdtemp(path.join(os.tmpdir(), 'gridcast-page-'));
  server = createServer();
  home = await listen(server);
  browser = spawn(chrome, ['--headless=new', '--no-sandbox', '--disable-gpu', '--no-first-run', '--disable-background-networking', '--disable-component-update', '--remote-debugging-port=0', `--user-data-dir=${path.join(temp, 'profile')}`, 'about:blank']);
  let output = '';
  const address = await new Promise((resolve, reject) => {
    browser.on('error', reject);
    browser.on('close', () => reject(new Error(`Chrome stopped: ${output}`)));
    browser.stderr.on('data', (chunk) => {
      output += chunk;
      const found = /DevTools listening on (ws:\S+)/.exec(output);
      if (found) resolve(found[1]);
    });
  });
  socket = new WebSocket(address);
  await once(socket, 'open');
  socket.addEventListener('message', ({ data }) => {
    const message = JSON.parse(data);
    const call = waiting.get(message.id);
    if (!call) return listeners.forEach((listener) => listener(message));
    waiting.delete(message.id);
    return message.error ? call.reject(new Error(message.error.message)) : call.resolve(message.result);
  });
});

after(async () => {
  if (skip) return;
  const closed = once(browser, 'close');
  await send('Browser.close').catch(() => browser.kill());
  await closed;
  server.close();
  server.closeAllConnections();
  await rm(temp, { recursive: true, force: true, maxRetries: 10 });
});

test('the page fills without errors and fits a small phone and a desktop', { skip }, async () => {
  for (const width of [320, 390, 1280]) {
    const page = await open(home, { width });
    await page.until(READY);
    assert.ok(await page.run('document.documentElement.scrollWidth <= document.documentElement.clientWidth'), `${width} pixels wide: nothing sticks out`);
    assert.ok(await page.run("[...document.querySelectorAll('#rows tr')].every((tr) => getComputedStyle(tr).display === 'table-row')"), 'the table keeps every hour');
    assert.match(await page.text('#dayTitle'), /^Wednesday, July 15, 2026$/);
    assert.match(await page.text('#recordCount'), /^\d+ days on record, Dec 25, 2026 to [A-Z][a-z]{2} \d+, \d{4}, (none|\d+) missed$/);
    assert.deepEqual(page.problems, [], `${width} pixels wide`);
  }
});

test('what happened is shown on request, and the count of hours is right', { skip }, async () => {
  for (const name of await readdir(path.join(import.meta.dirname, 'fixtures'))) {
    const day = JSON.parse(await readFile(path.join(import.meta.dirname, 'fixtures', name), 'utf8'));
    const page = await open(`${home}?day=${day.date}`);
    await page.until(READY);
    const shown = "document.querySelectorAll('#chart .real circle').length";
    assert.equal(await page.run(shown), 0);
    assert.equal(await page.run("getComputedStyle(document.querySelector('#rows .after')).display"), 'none');
    await page.press('#reveal');
    assert.equal(await page.run(shown), day.hours.length);
    const out = day.hours.filter((r) => r.outcome < r.q05 || r.outcome > r.q95).length;
    assert.equal(await page.run("document.querySelectorAll('#chart .real .out').length"), out);
    assert.ok((await page.text('#verdict')).startsWith(out ? `${day.hours.length - out} of ${day.hours.length} hours` : `All ${day.hours.length} hours`), name);
    assert.equal(await page.run("document.getElementById('rows').rows.length"), day.hours.length);
    await page.press('#reveal');
    assert.equal(await page.run(shown), 0);
  }
});

test('the chart is read with the keyboard, and the hour that comes twice is told apart', { skip }, async () => {
  const page = await open(`${home}?day=2026-11-01`);
  await page.until(READY);
  const key = (name) => page.run(`document.getElementById('chart').dispatchEvent(new KeyboardEvent('keydown', { key: '${name}', cancelable: true }))`);
  await key('Home');
  assert.equal(await page.text('#hour'), '12 AM');
  await key('ArrowRight');
  assert.equal(await page.text('#hour'), '1 AM EDT');
  await key('ArrowRight');
  assert.equal(await page.text('#hour'), '1 AM EST');
  assert.match(await page.run("document.getElementById('chart').getAttribute('aria-valuetext')"), /^1 AM EST: forecast [\d,]+ MW, 90% range/);
  await key('End');
  assert.equal(await page.text('#hour'), '11 PM');
});

test('the CSV holds every hour and says that it is made up', { skip }, async () => {
  const page = await open(home);
  await page.until(READY);
  const csv = await page.run(`new Promise((resolve) => {
    URL.createObjectURL = (blob) => { blob.text().then(resolve); return '#'; };
    document.getElementById('download').click();
  })`);
  const [head, ...rows] = csv.trimEnd().split('\r\n').map((line) => line.split(','));
  assert.equal(rows.length, 24);
  assert.deepEqual(new Set(rows.map((row) => row[head.indexOf('simulated')])), new Set(['true']));
  const { hours } = JSON.parse(await readFile(path.join(import.meta.dirname, 'fixtures', '2026-07-15.json'), 'utf8'));
  assert.deepEqual(rows.map((row) => Number(row[head.indexOf('outcome_mw')])), hours.map((r) => r.outcome));
});

test('the browser finds a changed line in the record', { skip }, async () => {
  const root = path.join(temp, 'changed');
  await cp(path.join(REPO, 'data', 'audit'), path.join(root, 'data', 'audit'), { recursive: true });
  await cp(path.join(REPO, 'forecasts', 'ledger.jsonl'), path.join(root, 'forecasts', 'ledger.jsonl'));
  const other = createServer({ root });
  const url = await listen(other);
  try {
    const verdict = async () => {
      const page = await open(url);
      await page.until(READY);
      const earlier = await page.text('#checked');
      await page.press('#check');
      await page.until(`document.getElementById('checked').textContent !== ${JSON.stringify(earlier)}`);
      return page.text('#checked');
    };
    const file = path.join(root, 'forecasts', 'ledger.jsonl');
    const lines = (await readFile(file, 'utf8')).split('\n');
    assert.ok((await verdict()).startsWith(`All ${lines.length - 1} lines fit together.`));
    lines[2] = lines[2].replace('"by_10am": true', '"by_10am": false');
    await writeFile(file, lines.join('\n'));
    assert.ok((await verdict()).startsWith('Line 4 does not fit the line before it.'));
  } finally {
    other.close();
    other.closeAllConnections();
  }
});

test('a day that cannot be loaded gives a message, and the next choice works', { skip }, async () => {
  const page = await open(home);
  await page.until(READY);
  await page.run("window.realFetch = window.fetch; window.fetch = () => Promise.reject(new Error('offline')); document.querySelector('#days button').click()");
  await page.until("!document.getElementById('error').hidden");
  assert.equal(await page.run("document.getElementById('forecast').hidden"), true);
  await page.run("window.fetch = window.realFetch; document.querySelector('#days button').click()");
  await page.until("!document.getElementById('forecast').hidden && document.getElementById('error').hidden");
  assert.equal(await page.text('#dayTitle'), 'Sunday, March 8, 2026');
});

test('the exported files hold what the server gives and nothing else, and work in a subfolder without the server', { skip }, async () => {
  const folder = path.join(temp, 'export');
  const files = await exportPage(folder);
  const found = (await readdir(folder, { recursive: true, withFileTypes: true })).filter((e) => e.isFile());
  assert.deepEqual(found.map((e) => path.relative(folder, path.join(e.parentPath, e.name)).split(path.sep).join('/')).sort(), files.toSorted());
  for (const file of files) assert.deepEqual(await readFile(path.join(folder, file)), Buffer.from(await (await fetch(home + file)).arrayBuffer()), file);
  await assert.rejects(exportPage(folder), /is not empty/);

  const types = { '.html': 'text/html', '.css': 'text/css', '.js': 'text/javascript', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
  const plain = http.createServer(async (req, res) => { // like GitHub Pages: a file without a known ending has no useful type
    const name = req.url.split('?')[0].replace(/^\/gridcast\//, '') || 'index.html';
    const body = files.includes(name) && (await readFile(path.join(folder, name)));
    res.writeHead(body ? 200 : 404, { 'content-type': types[path.extname(name)] ?? 'application/octet-stream' }).end(body || '');
  });
  const url = await listen(plain);
  try {
    const page = await open(`${url}gridcast/`);
    await page.until(READY);
    assert.deepEqual(page.problems, []);
  } finally {
    plain.close();
    plain.closeAllConnections();
  }
});
