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
  const [all, , summer] = groups;
  assert.deepEqual([all.name, summer.name], ['All hours', 'Summer']);
  assert.ok(all.high < 0, 'better is claimed only while the whole interval says so');
  assert.ok(summer.low < 0 && summer.high > 0, 'the heading says that summer is no better');
  assert.equal(inside('leadGain'), `${whole(all.change)}%`);
  assert.ok(inside('scoresTitle').startsWith(`${whole(all.change)}% better than the grid operator, but not in summer`));
  assert.equal(inside('simple'), `${whole(simple.change)}% better (${whole(simple.high)} to ${whole(simple.low)}%)`);
  assert.equal(inside('inside'), `${whole(100 * inside_90)}%`);
  assert.equal(inside('hottest'), `${whole(100 * hottest.inside_90)}% on the ${hottest.days} days`);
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

test('the record counts gaps and late days, takes the first line of a day, and leaves out a line still being written', async (t) => {
  const root = await mkdtemp(path.join(os.tmpdir(), 'gridcast-record-'));
  t.after(() => rm(root, { recursive: true, force: true }));
  await mkdir(path.join(root, 'forecasts'));
  const line = (day, made_at, set = 'main') => `${JSON.stringify({ day, set, made_at })}\n`;
  const file = path.join(root, 'forecasts', 'ledger.jsonl');
  await writeFile(file, [
    line('2027-01-01', '2026-12-31T09:30:30-05:00'),
    line('2027-01-01', '2026-12-31T09:31:00-05:00', 'filter'),
    line('2027-01-03', '2027-01-03T00:00:00-05:00'), // the 2nd is missing, and this one is a moment late
    line('2027-01-03', '2027-01-02T13:00:00-05:00'),
    line('2027-01-04', '2027-01-03T21:00:00-05:00'),
    line('2027-01-05', '2027-01-04T21:00:00-05:00', 'filter'),
    '{"day": "2027-01-06", "set": "ma',
  ].join(''));
  assert.deepEqual(await record(root), { days: 3, first: '2027-01-01', last: '2027-01-04', missed: 2 });
  await writeFile(file, '');
  assert.equal((await record(root)).days, 0);
});
