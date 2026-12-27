// Read-only server for the Gridcast page. It needs nothing but Node 24. The forecasts on the page are made up. The scores
// and the record of daily forecasts are real, and come from files that are public in this repository (facts.mjs).
//
//     node demo/server.mjs              http://127.0.0.1:4173, reachable from this computer only
//     PORT=5000 node demo/server.mjs    another port
//
// export.mjs writes the same files to a folder, for a host that only serves files.
//
// A requested path is only ever compared with the names in FILES, never turned into a file name, so no path leads elsewhere.
import { readFile } from 'node:fs/promises';
import http from 'node:http';
import path from 'node:path';

import { ledger } from './facts.mjs';
import { writePage } from './page.mjs';

const HOST = '127.0.0.1';
const PORT = 4173;
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8', '.svg': 'image/svg+xml',
  '.woff2': 'font/woff2', '.txt': 'text/plain; charset=utf-8', '.jsonl': 'text/plain; charset=utf-8',
};
export const FILES = [
  'index.html', 'styles.css', 'app.mjs', 'example.mjs', 'icon.svg', 'archivo.woff2', 'archivo-licence.txt', 'ledger.jsonl',
  'vendor/preact.mjs', 'vendor/preact-licence.txt', 'vendor/htm.mjs', 'vendor/htm-licence.txt',
];
const PUBLIC = path.join(import.meta.dirname, 'public');

/** One of FILES, as it is now. */
export async function file(name, { fixtures = path.join(import.meta.dirname, 'fixtures'), root } = {}) {
  if (name === 'ledger.jsonl') return ledger(root);
  const bytes = await readFile(path.join(PUBLIC, ...name.split('/')));
  return name === 'index.html' ? Buffer.from(await writePage({ template: bytes.toString(), fixtures, root })) : bytes;
}

export function createServer(options) {
  function send(req, res, status, type, body, headers = {}) {
    res.writeHead(status, { 'content-type': type, 'content-length': body.length, 'cache-control': 'no-store', 'x-content-type-options': 'nosniff', ...headers });
    res.end(req.method === 'HEAD' ? undefined : body);
  }

  return http.createServer(async (req, res) => {
    const say = (status, text, headers) => send(req, res, status, TYPES['.txt'], Buffer.from(text), headers);
    if (req.method !== 'GET' && req.method !== 'HEAD') return say(405, 'read-only', { allow: 'GET, HEAD', connection: 'close' });
    const route = req.url.split('?', 1)[0]; // compared as sent, without decoding
    const name = route === '/' ? 'index.html' : FILES.find((n) => route === `/${n}`);
    if (!name) return say(404, 'not found');
    try {
      return send(req, res, 200, TYPES[path.extname(name)], await file(name, options));
    } catch (error) {
      console.error(error);
      return say(500, 'internal error'); // details stay in the console
    }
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
  server.listen(port, HOST, () => console.log(`Gridcast, with made-up forecasts: http://${HOST}:${server.address().port}`));
}
