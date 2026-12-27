// Fills in "what happened" on the example days: node demo/outcomes.mjs
//
// Nobody picks these numbers. Each outcome is drawn at random from the forecast's own ranges, with the day as the seed,
// and neighbouring hours miss together, as real ones do. So a 90% range holds about nine hours in ten by construction:
// that says nothing about the real model, whose scores are in data/audit. One day is spoiled on purpose: an evening
// storm ends the heat and load falls below the forecast, which is a known weakness of the real model.
import { readdir, readFile, writeFile } from 'node:fs/promises';
import path from 'node:path';

const FOLDER = path.join(import.meta.dirname, 'fixtures');
const CARRY = 0.9; // how much of one hour's miss the next hour keeps
const LEVELS = [['q05', -1.645], ['q25', -0.674], ['q50', 0], ['q75', 0.674], ['q95', 1.645]]; // in standard deviations
const STORM = { '2026-08-12': { 18: 0.03, 19: 0.09, 20: 0.11, 21: 0.09, 22: 0.07, 23: 0.05 } }; // share of load lost, by hour

/** Random numbers from 0 to 1 that are the same on every computer (mulberry32). */
function uniform(seed) {
  let a = seed;
  return () => {
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 2 ** 32;
  };
}

/** The load that lies z standard deviations from the middle: a straight line between the levels, and on beyond them. */
function load(row, z) {
  const inner = LEVELS.slice(1, -1).findIndex(([, at]) => z <= at);
  const i = inner === -1 ? LEVELS.length - 1 : inner + 1;
  const [[low, from], [high, to]] = [LEVELS[i - 1], LEVELS[i]];
  return row[low] + ((z - from) / (to - from)) * (row[high] - row[low]);
}

export function outcomes(day) {
  const random = uniform(Number(day.date.replaceAll('-', '')));
  const normal = () => Math.sqrt(-2 * Math.log(1 - random())) * Math.cos(2 * Math.PI * random());
  const hour = new Intl.DateTimeFormat('en-US', { timeZone: day.timezone, hour: 'numeric', hourCycle: 'h23' });
  let z = normal();
  return day.hours.map((row, i) => {
    if (i) z = CARRY * z + Math.sqrt(1 - CARRY ** 2) * normal();
    const lost = STORM[day.date]?.[Number(hour.format(new Date(row.start)))] ?? 0;
    return Math.round(load(row, z) * (1 - lost));
  });
}

if (import.meta.main) {
  for (const name of (await readdir(FOLDER)).filter((n) => n.endsWith('.json'))) {
    const day = JSON.parse(await readFile(path.join(FOLDER, name), 'utf8'));
    const drawn = outcomes(day);
    day.hours.forEach((row, i) => { row.outcome = drawn[i]; });
    await writeFile(path.join(FOLDER, name), `${JSON.stringify(day, null, 2)}\n`);
    console.log(name, day.hours.filter((r) => r.outcome >= r.q05 && r.outcome <= r.q95).length, 'of', day.hours.length, 'hours inside the 90% range');
  }
}
