// The page in a real browser, spoken to over Chrome's own protocol, so that no package is needed. Without Chrome these
// tests are skipped, except on GitHub, where it is always there. CHROME names another place to look for it.
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { existsSync, readFileSync } from 'node:fs';
import { cp, mkdtemp, readdir, readFile, rm, writeFile } from 'node:fs/promises';
import http from 'node:http';
import os from 'node:os';
import path from 'node:path';
import { after, before, test } from 'node:test';

import { exportPage } from './export.mjs';
import { createServer, FILES } from './server.mjs';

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
  /** A real key press, so that the browser's own handling of its controls is tested too. */
  const key = async (name) => {
    const code = { Tab: 9, ' ': 32, End: 35, Home: 36, ArrowRight: 39 }[name];
    await send('Page.bringToFront', {}, sessionId);
    await send('Input.dispatchKeyEvent', { type: 'keyDown', key: name, windowsVirtualKeyCode: code, ...(name === ' ' && { text: ' ' }) }, sessionId);
    await send('Input.dispatchKeyEvent', { type: 'keyUp', key: name, windowsVirtualKeyCode: code }, sessionId);
  };
  return { run, until, text, press, key, problems };
}

const READY = "document.querySelector('.slider')?.disabled === false && !document.getElementById('check').disabled";
const FIXTURES = path.join(import.meta.dirname, 'fixtures');
const days = (await readdir(FIXTURES)).sort().map((name) => JSON.parse(readFileSync(path.join(FIXTURES, name), 'utf8')));
const choose = (day) => `input[value="${day.date}"]`;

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

test('the page has no errors, fits any screen and grows with the text size', { skip }, async () => {
  for (const [width, size] of [[320, 100], [390, 100], [1280, 100], [390, 200], [1280, 200]]) {
    const page = await open(home, { width });
    await page.until(READY);
    await page.run(`document.documentElement.style.fontSize = '${size}%'; document.querySelectorAll('details').forEach((d) => { d.open = true; })`);
    const at = `${width} pixels wide, text at ${size}%`;
    assert.ok(await page.run('document.documentElement.scrollWidth <= document.documentElement.clientWidth'), `${at}: nothing sticks out`);
    assert.ok(await page.run("[...document.querySelectorAll('button, summary, label, .slider, header a, footer a')].every((e) => e.getBoundingClientRect().height >= 43.9)"), `${at}: easy to hit`);
    const perMegawatt = await page.run("[...document.querySelectorAll('.scores b')].map((b) => b.firstChild.getBoundingClientRect().width / Number(b.textContent))");
    assert.equal(perMegawatt.length, 8);
    assert.ok(Math.max(...perMegawatt) / Math.min(...perMegawatt) < 1.02, `${at}: the bars are as long as their numbers say`);
    assert.deepEqual(page.problems, [], at);
  }
});

test('the browser takes over the example that is already in the page, and does not add a second one', { skip }, async () => {
  const page = await open(home);
  await page.until(READY);
  const count = (selector) => page.run(`document.querySelectorAll('${selector}').length`);
  assert.deepEqual([await count('[type=radio]'), await count('[type=range]'), await count('.forecast'), await count('#example tbody tr')], [days.length, 1, 1, days[0].hours.length]);
});

test('what happened is shown on request, and the count of hours is right', { skip }, async () => {
  const page = await open(home);
  await page.until(READY);
  const circles = (selector) => page.run(`document.querySelectorAll('.actual ${selector}').length`);
  for (const day of days) {
    await page.press(choose(day));
    assert.equal(await page.text('#note'), day.note);
    assert.equal(await circles('circle'), 0);
    await page.press('#shown');
    const out = day.hours.filter((r) => r.outcome < r.q05 || r.outcome > r.q95).length;
    assert.deepEqual([await circles('circle'), await circles('.out')], [day.hours.length, out]);
    assert.ok((await page.text('#note')).startsWith(out ? `${day.hours.length - out} of ${day.hours.length} hours` : `All ${day.hours.length} hours`), day.date);
    assert.equal(await page.run("document.querySelectorAll('#example tbody tr').length"), day.hours.length);
    await page.press('#shown');
  }
});

test('the example is used with the keyboard alone, and the hour that comes twice is told apart', { skip }, async () => {
  const page = await open(home);
  await page.until(READY);
  const focused = () => page.run("document.activeElement.value ?? document.activeElement.textContent");
  const now = async () => (await page.text('.now')).replaceAll('\u202f', ' ');
  await page.key('Tab');
  assert.equal(await focused(), 'Skip to the forecast');
  await page.run("document.querySelector('[type=radio]').focus()");
  for (const day of days.slice(1)) {
    await page.key('ArrowRight');
    assert.equal(await focused(), day.date);
  }
  await page.key('Tab');
  await page.key(' ');
  assert.equal(await page.run("document.getElementById('shown').checked"), true);
  await page.key('Tab');
  await page.key('Home');
  assert.match(await now(), /^12 AM/);
  await page.key('ArrowRight');
  assert.match(await now(), /^1 AM EDT/);
  await page.key('ArrowRight');
  assert.match(await now(), /^1 AM EST/);
  assert.match(await page.run("document.querySelector('.slider').getAttribute('aria-valuetext')"), /^1\sAM EST: [\d,]+ megawatts, 90% range [\d,]+ to [\d,]+, what happened [\d,]+/);
  await page.key('End');
  assert.match(await now(), /^11 PM/);
});

test('the CSV holds every hour and says that it is made up', { skip }, async () => {
  const page = await open(home);
  await page.until(READY);
  const csv = await page.run(`new Promise((resolve) => {
    URL.createObjectURL = (blob) => { blob.text().then(resolve); return '#'; };
    document.querySelector('.download').click();
  })`);
  const [head, ...rows] = csv.trimEnd().split('\r\n').map((line) => line.split(','));
  assert.deepEqual(new Set(rows.map((row) => row[head.indexOf('simulated')])), new Set(['true']));
  assert.deepEqual(rows.map((row) => Number(row[head.indexOf('outcome_mw')])), days[0].hours.map((r) => r.outcome));
});

test('the browser finds a changed entry in the record, and says so if it cannot check', { skip }, async () => {
  const root = path.join(temp, 'changed');
  await cp(path.join(REPO, 'data', 'audit'), path.join(root, 'data', 'audit'), { recursive: true });
  await cp(path.join(REPO, 'forecasts', 'ledger.jsonl'), path.join(root, 'forecasts', 'ledger.jsonl'));
  const other = createServer({ root });
  const url = await listen(other);
  try {
    const page = await open(url);
    await page.until(READY);
    const verdict = async () => {
      await page.press('#check');
      await page.until("!document.getElementById('check').disabled");
      return page.text('#checked');
    };
    const file = path.join(root, 'forecasts', 'ledger.jsonl');
    const lines = (await readFile(file, 'utf8')).split('\n');
    assert.equal(await verdict(), `All ${lines.length - 1} entries fit together.`);
    lines[2] = lines[2].replace('"by_10am": true', '"by_10am": false');
    await writeFile(file, lines.join('\n'));
    assert.match(await verdict(), /^Entry 4 does not fit the one before it\./);
    await rm(file);
    assert.match(await verdict(), /^The record did not load\./);
  } finally {
    other.close();
    other.closeAllConnections();
  }
});

test('the exported files are what the server gives and nothing else, and work in a subfolder without the server', { skip }, async () => {
  const folder = path.join(temp, 'export');
  await exportPage(folder);
  const found = (await readdir(folder, { recursive: true, withFileTypes: true })).filter((e) => e.isFile());
  assert.deepEqual(found.map((e) => path.relative(folder, path.join(e.parentPath, e.name)).split(path.sep).join('/')).sort(), FILES.toSorted());
  for (const file of FILES) assert.deepEqual(await readFile(path.join(folder, file)), Buffer.from(await (await fetch(home + file)).arrayBuffer()), file);
  await assert.rejects(exportPage(folder), /is not empty/);

  const types = { '.html': 'text/html', '.css': 'text/css', '.mjs': 'text/javascript', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
  const plain = http.createServer(async (req, res) => { // like GitHub Pages
    const name = req.url.replace(/^\/gridcast\//, '') || 'index.html';
    const body = FILES.includes(name) && (await readFile(path.join(folder, name)));
    res.writeHead(body ? 200 : 404, { 'content-type': types[path.extname(name)] ?? 'application/octet-stream' }).end(body || '');
  });
  const url = await listen(plain);
  try {
    const page = await open(`${url}gridcast/`);
    await page.until(READY);
    await page.press('#check');
    await page.until("document.getElementById('checked').textContent.endsWith('entries fit together.')");
    assert.deepEqual(page.problems, []);
  } finally {
    plain.close();
    plain.closeAllConnections();
  }
});
