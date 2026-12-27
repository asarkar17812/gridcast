import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';

import { midnight, record, results } from './facts.mjs';

const page = await readFile(path.join(import.meta.dirname, 'public', 'index.html'), 'utf8');
const whole = (x) => String(Math.abs(Math.round(x)));
const inside = (id) => new RegExp(`id="${id}">([^<]*)<`).exec(page)[1];

test('the numbers written in the page are the saved scores', async () => {
  const { groups, simple_rule: simple, inside_90, hottest } = await results();
  assert.deepEqual(groups.map((g) => g.name), ['All hours', 'Outside summer', 'Summer', 'Busiest hours']);
  const [all, , summer] = groups;
  assert.ok(all.high < 0, 'a smaller miss is claimed only while its interval stays below zero');
  assert.ok(summer.low < 0 && summer.high > 0, 'the heading says there is no gain in summer');
  assert.match(page, new RegExp(`missed by <a href="#results">${whole(all.change)}% less than the grid operator's</a>`));
  assert.match(inside('resultsTitle'), new RegExp(`^${whole(all.change)}% smaller misses`));
  assert.equal(inside('factSimple'), `${whole(simple.change)}% smaller (${whole(simple.high)} to ${whole(simple.low)}%)`);
  assert.equal(inside('factInside'), `${whole(100 * inside_90)}%`);
  assert.equal(inside('factHottest'), `${whole(100 * hottest.inside_90)}% on the ${hottest.days} days`);
});

test('every file of the project that the page links to exists', () => {
  const links = [...page.matchAll(/href="https:\/\/github\.com\/asarkar17812\/gridcast\/blob\/main\/([^"#]+)/g)].map((m) => m[1]);
  assert.ok(links.length >= 4);
  for (const file of links) assert.ok(existsSync(path.join(import.meta.dirname, '..', file)), file);
});

test('a day begins at midnight in New York, also when the clocks change', () => {
  const utc = (day) => new Date(midnight(day)).toISOString();
  assert.equal(utc('2027-01-01'), '2027-01-01T05:00:00.000Z');
  assert.equal(utc('2027-03-14'), '2027-03-14T05:00:00.000Z'); // the clocks change two hours later
  assert.equal(utc('2027-07-04'), '2027-07-04T04:00:00.000Z');
  assert.equal(utc('2027-11-07'), '2027-11-07T04:00:00.000Z');
  assert.throws(() => midnight('2027-02-30'));
});

test('the record shows gaps and late days, takes the first line of a day, and leaves out a line still being written', async (t) => {
  const root = await mkdtemp(path.join(os.tmpdir(), 'gridcast-record-'));
  t.after(() => rm(root, { recursive: true, force: true }));
  await mkdir(path.join(root, 'forecasts'));
  const line = (day, made_at, forecast_sha256, set = 'main') => `${JSON.stringify({ day, set, made_at, forecast_sha256 })}\n`;
  const file = path.join(root, 'forecasts', 'ledger.jsonl');
  await writeFile(file, [
    line('2027-01-01', '2026-12-31T09:30:30-05:00', 'a'),
    line('2027-01-01', '2026-12-31T09:31:00-05:00', 'b', 'filter'),
    line('2027-01-01', '2026-12-31T13:00:00-05:00', 'c'),
    line('2027-01-03', '2027-01-03T00:00:00-05:00', 'd'), // the 2nd is missing, and this one is a moment late
    line('2027-01-04', '2027-01-03T21:00:00-05:00', 'e'),
    '{"day": "2027-01-05", "set": "ma',
  ].join(''));
  assert.deepEqual(await record(root), {
    days: [
      { day: '2027-01-01', saved_at: '2026-12-31T09:30:30-05:00', minutes_before: 869, checksum: 'a' },
      { day: '2027-01-03', saved_at: '2027-01-03T00:00:00-05:00', minutes_before: 0, checksum: 'd' },
      { day: '2027-01-04', saved_at: '2027-01-03T21:00:00-05:00', minutes_before: 180, checksum: 'e' },
    ],
    missed: ['2027-01-02', '2027-01-03'],
  });
  await writeFile(file, '');
  assert.deepEqual(await record(root), { days: [], missed: [] });
});
