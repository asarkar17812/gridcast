// Writes the page as plain files, for a host that only serves files: node demo/export.mjs FOLDER
//
// The record of daily forecasts is the one of this moment; export again to renew it.
import { mkdir, readdir, writeFile } from 'node:fs/promises';
import path from 'node:path';

import { file, FILES } from './server.mjs';

/** The folder must be new or empty, so that nothing old is published with the page. */
export async function exportPage(folder) {
  await mkdir(folder, { recursive: true });
  if ((await readdir(folder)).length) throw new Error(`${folder} is not empty`);
  for (const name of FILES) {
    const to = path.join(folder, ...name.split('/'));
    await mkdir(path.dirname(to), { recursive: true });
    await writeFile(to, await file(name));
  }
}

if (import.meta.main) {
  const folder = process.argv[2];
  if (!folder) {
    console.error('Usage: node demo/export.mjs FOLDER');
    process.exit(1);
  }
  await exportPage(folder);
  console.log(`${FILES.length} files in ${path.resolve(folder)}`);
}
