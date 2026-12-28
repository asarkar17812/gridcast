// The record checked by the reader's own browser: it asks GitHub, not this app's service, and works every code out again.
import type { Letter } from './api';

const GITHUB = 'https://raw.githubusercontent.com/asarkar17812/gridcast/';

async function read(file: string) {
  const answer = await fetch(GITHUB + file, { cache: 'no-store' });
  if (!answer.ok) throw new Error(`${file}: ${answer.status}`);
  return answer.arrayBuffer();
}

async function codeOf(bytes: BufferSource) {
  return Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), (byte) => byte.toString(16).padStart(2, '0')).join('');
}

/** A list's entries, and the first one that doesn't hold the code of the one before. */
async function list(file: string) {
  const lines = new TextDecoder().decode(await read(file)).split('\n').slice(0, -1);
  const entries = lines.map((line) => JSON.parse(line));
  let before: string | null = null;
  for (const [i, line] of lines.entries()) {
    if (entries[i].previous_line_sha256 !== before) return { entries, wrong: i + 1 };
    before = await codeOf(new TextEncoder().encode(line));
  }
  return { entries, wrong: 0 };
}

export type Checked = Record<string, { good: boolean; code: string }>;

/** The outcome in a few words, how it was reached, and the code of each file. */
export type Result = { answer: string; how?: string; checked: Checked };

/** Reads both lists and the public files of these days. */
export async function check(shown: Letter[]): Promise<Result> {
  const [open, full] = await Promise.all([list('public-forecast/ledger.jsonl'), list('main/forecasts/ledger.jsonl')]);
  const checked: Checked = {};
  await Promise.all(shown.map(async ({ day, public: known }) => {
    if (!known) return;
    const code = await codeOf(await read(`public-forecast/${known.file}`));
    const entry = open.entries.find((each) => each.file === known.file);
    checked[day] = { code, good: entry?.file_sha256 === code && full.entries.some((each) => each.day === day && each.forecast_sha256 === entry.record_sha256) };
  }));
  const files = Object.values(checked), bad = files.filter(({ good }) => !good).length;
  const wrong = [open, full].find((each) => each.wrong);
  const one = files.length === 1;
  return {
    checked,
    answer: wrong ? `Entry ${wrong.wrong} of ${wrong === open ? 'the list' : 'the list of full files'} doesn't fit the one before it.`
      : bad ? `${bad} of ${files.length} files ${bad === 1 ? "doesn't" : "don't"} match the list.`
        : `${one ? 'This file matches' : `All ${files.length} files match`} the list, and each entry of the list fits the one before.`,
    how: `Your browser read ${one ? 'it from GitHub and worked out the code. See it under Week' : 'them from GitHub and worked out the codes. See them under Week'}.`,
  };
}
