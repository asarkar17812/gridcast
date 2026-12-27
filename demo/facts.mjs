// The two real parts of the page, read from files that are public in this repository: the scores of the 2026 test and
// the record of daily forecasts. Neither holds a load, price or forecast value of NYISO's.
import { readFile } from 'node:fs/promises';
import path from 'node:path';

const ROOT = path.join(import.meta.dirname, '..');
const OPERATOR = 'ISO as published';
const SIMPLE = 'ISO, stronger simple rule';
const GRIDCAST = 'FINAL MODEL (average of three)';
const GROUPS = [ // name in the scores, label, note: the same four as in the README's chart
  ['all hours', 'All hours', 'January to November'],
  ['other months', 'Outside summer', 'January to May, September to November'],
  ['June-August', 'Summer', 'June to August'],
  ['5% of hours forecast highest', 'Busiest hours', 'The 5% of hours the operator forecast highest'],
];
const HOTTEST = '9,000 MW or more';

const json = async (root, name) => JSON.parse(await readFile(path.join(root, 'data', 'audit', name), 'utf8'));

/** Change in the average miss and its 95% interval, in percent. Minus means smaller misses. */
const change = ([cut, low, high]) => ({ change: -100 * cut, low: -100 * high, high: -100 * low });

export async function results(root = ROOT) {
  const scores = await json(root, 'load_2026.json');
  const hottest = (await json(root, 'load_days_2026.json'))[HOTTEST];
  const [operator, simple] = [scores['against ISO as published'], scores['against ISO, stronger simple rule']];
  return {
    groups: GROUPS.map(([key, name, note]) => ({
      name, note, operator_mw: operator[key][OPERATOR].mae, gridcast_mw: operator[key][GRIDCAST].mae, ...change(operator[key][GRIDCAST].mae_gain),
    })),
    simple_rule: { mw: simple['all hours'][SIMPLE].mae, ...change(simple['all hours'][GRIDCAST].mae_gain) },
    inside_90: operator['all hours'][GRIDCAST].cover_90,
    hottest: { days: hottest.days, inside_90: hottest.model.cover_90 },
  };
}

const clock = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/New_York', dateStyle: 'short', timeStyle: 'short', hourCycle: 'h23' });

/** The moment a day begins in New York, in milliseconds. */
export function midnight(day) {
  const at = ['-04:00', '-05:00'].map((offset) => Date.parse(`${day}T00:00:00${offset}`)).find((t) => clock.format(t) === `${day}, 00:00`);
  if (at === undefined) throw new Error(`not a day: ${day}`);
  return at;
}

export const ledger = (root = ROOT) => readFile(path.join(root, 'forecasts', 'ledger.jsonl'));

/** Each day's first line for the main forecast. The daily run may be adding a line just now, so a cut-off last line is left out. */
export async function record(root = ROOT) {
  const lines = (await ledger(root)).toString().split('\n').slice(0, -1);
  const days = new Map();
  for (const line of lines) {
    const { day, set, made_at, forecast_sha256 } = JSON.parse(line);
    if (set !== 'main' || days.has(day)) continue;
    days.set(day, { day, saved_at: made_at, minutes_before: Math.floor((midnight(day) - Date.parse(made_at)) / 60_000), checksum: forecast_sha256 });
  }
  const saved = [...days.values()].sort((a, b) => a.day.localeCompare(b.day));
  const missed = [];
  for (let t = Date.parse(saved[0]?.day), end = Date.parse(saved.at(-1)?.day); t <= end; t += 86_400_000) {
    const day = new Date(t).toISOString().slice(0, 10);
    if (!(days.get(day)?.minutes_before > 0)) missed.push(day);
  }
  return { days: saved, missed };
}
