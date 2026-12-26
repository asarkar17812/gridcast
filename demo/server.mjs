// Read-only server for the Gridcast demo. It serves made-up data only and needs nothing but Node 24.
//
//     node demo/server.mjs              http://127.0.0.1:4173, reachable from this computer only
//     PORT=5000 node demo/server.mjs    another port
//
// GET /api/days                   {"days": ["2026-03-08", ...]}
// GET /api/forecast/YYYY-MM-DD    demo/fixtures/YYYY-MM-DD.json, byte for byte
// GET /, /index.html, /styles.css, /app.js    from demo/public
//
// A requested path is only ever compared with these, never turned into a file name, so no path leads elsewhere.
import { readdir, readFile } from 'node:fs/promises';
import http from 'node:http';
import path from 'node:path';

const HOST = '127.0.0.1';
const PORT = 4173;
const FIXTURE = /^(\d{4}-\d{2}-\d{2})\.json$/;
const FORECAST = /^\/api\/forecast\/(\d{4}-\d{2}-\d{2})$/;
const JSON_TYPE = 'application/json; charset=utf-8';
const ASSETS = new Map([
  ['/', ['index.html', 'text/html; charset=utf-8']],
  ['/index.html', ['index.html', 'text/html; charset=utf-8']],
  ['/styles.css', ['styles.css', 'text/css; charset=utf-8']],
  ['/app.js', ['app.js', 'text/javascript; charset=utf-8']],
]);

function send(req, res, status, type, body, headers = {}) {
  const data = Buffer.isBuffer(body) ? body : Buffer.from(body);
  res.writeHead(status, {
    'content-type': type,
    'content-length': data.length,
    'cache-control': 'no-store',
    'x-content-type-options': 'nosniff',
    ...headers,
  });
  res.end(req.method === 'HEAD' ? undefined : data);
}

const sendJson = (req, res, status, value, headers) => send(req, res, status, JSON_TYPE, JSON.stringify(value), headers);

/** The file, or null if there is none. */
async function read(file) {
  try {
    return await readFile(file);
  } catch (error) {
    if (error.code === 'ENOENT') return null;
    throw error;
  }
}

/** The days that have a fixture. Links are left out, because they could lead anywhere. */
async function listDays(folder) {
  let entries;
  try {
    entries = await readdir(folder, { withFileTypes: true });
  } catch (error) {
    if (error.code === 'ENOENT') return [];
    throw error;
  }
  return entries.filter((e) => e.isFile()).map((e) => FIXTURE.exec(e.name)?.[1]).filter(Boolean).sort();
}

/** Real forecasts hold values that may not be shown, so a file that does not call itself simulated is never sent. */
function isDemo(bytes, day) {
  try {
    const fixture = JSON.parse(bytes);
    return fixture?.simulated === true && fixture.source === 'Gridcast synthetic demo' && fixture.date === day;
  } catch {
    return false;
  }
}

export function createServer({ fixtures = path.join(import.meta.dirname, 'fixtures'), assets = path.join(import.meta.dirname, 'public') } = {}) {
  async function answer(req, res) {
    if (req.method !== 'GET' && req.method !== 'HEAD') {
      return sendJson(req, res, 405, { error: 'read-only' }, { allow: 'GET, HEAD', connection: 'close' });
    }
    const route = req.url.split('?', 1)[0]; // compared as sent, without decoding

    if (route === '/api/days') return sendJson(req, res, 200, { days: await listDays(fixtures) });

    const day = FORECAST.exec(route)?.[1];
    if (day && (await listDays(fixtures)).includes(day)) {
      const bytes = await read(path.join(fixtures, `${day}.json`));
      if (bytes && !isDemo(bytes, day)) return sendJson(req, res, 500, { error: 'this file is not a valid demo fixture' });
      if (bytes) return send(req, res, 200, JSON_TYPE, bytes);
    }

    const asset = ASSETS.get(route);
    const bytes = asset && (await read(path.join(assets, asset[0])));
    if (bytes) return send(req, res, 200, asset[1], bytes);

    return sendJson(req, res, 404, { error: 'not found' });
  }

  return http.createServer((req, res) => {
    answer(req, res).catch((error) => {
      console.error(error);
      if (res.headersSent) res.destroy();
      else sendJson(req, res, 500, { error: 'internal error' }); // details stay in the console
    });
  });
}

if (import.meta.main) {
  const port = Number(process.env.PORT || PORT);
  if (!Number.isInteger(port) || port < 0 || port > 65535) {
    console.error(`PORT must be a number from 0 to 65535, not ${process.env.PORT}`);
    process.exit(1);
  }
  const server = createServer();
  server.on('error', (error) => {
    console.error(error.code === 'EADDRINUSE' ? `Port ${port} is in use. Stop the other program or set PORT.` : error.message);
    process.exit(1);
  });
  server.listen(port, HOST, () => console.log(`Gridcast demo with made-up data: http://${HOST}:${server.address().port}`));
}
