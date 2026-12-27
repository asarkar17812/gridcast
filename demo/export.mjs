// Writes the page as plain files, for a host that only serves files: node demo/export.mjs FOLDER
//
// It asks the server for each answer and saves it unchanged, so the server's rules hold here too: no forecast leaves
// unless it is marked as made up. The record of daily forecasts is the one of this moment; export again to renew it.
import { once } from 'node:events';
import { mkdir, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

import { ASSETS, createServer } from './server.mjs';

/** Returns the names of the files written. The folder must be new or empty, so that nothing old is published with them. */
export async function exportPage(folder) {
  await mkdir(folder, { recursive: true });
  if ((await readdir(folder)).length) throw new Error(`${folder} is not empty`);
  const server = createServer().listen(0, '127.0.0.1');
  await once(server, 'listening');
  const get = async (route) => {
    const response = await fetch(`http://127.0.0.1:${server.address().port}${route}`);
    if (!response.ok) throw new Error(`${route}: ${response.status}`);
    return Buffer.from(await response.arrayBuffer());
  };
  try {
    const { days } = JSON.parse(await get('/api/days'));
    const routes = [...ASSETS.keys()].filter((route) => route !== '/');
    routes.push('/api/days', '/api/results', '/api/record', '/api/ledger', ...days.map(({ date }) => `/api/forecast/${date}`));
    for (const route of routes) {
      const file = path.join(folder, ...route.split('/'));
      await mkdir(path.dirname(file), { recursive: true });
      await writeFile(file, await get(route));
    }
    return routes.map((route) => route.slice(1));
  } finally {
    server.close();
    server.closeAllConnections();
  }
}

if (import.meta.main) {
  const folder = process.argv[2];
  if (!folder) {
    console.error('Usage: node demo/export.mjs FOLDER');
    process.exit(1);
  }
  console.log(`${(await exportPage(folder)).length} files in ${path.resolve(folder)}`);
}
