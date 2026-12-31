// The record checked by the reader's own browser: it asks GitHub, not this app's service, and works every code out again.
import { type Letter, within } from './api';

const GITHUB = 'https://raw.githubusercontent.com/asarkar17812/gridcast/';

async function read(file: string) {
  const answer = await fetch(GITHUB + file, { cache: 'no-store', signal: within(30) });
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

/** Where a model's public files and their list are, and the list of its full files. */
export const BACKUP = { files: 'public-forecast', full: 'main/forecasts/ledger.jsonl' }, OFFICIAL = { files: 'public-forecast-combined', full: 'combined-record/ledger.jsonl' };

/** Reads the public files of these days, and both lists of each model that made one of them. */
export async function check(shown: Letter[]): Promise<Result> {
  const checked: Checked = {};
  const wrongs = await Promise.all([OFFICIAL, BACKUP].map(async (model) => {
    const mine = shown.filter((letter) => letter.public && !!letter.public.official === (model === OFFICIAL));
    if (!mine.length) return;
    const [open, full] = await Promise.all([list(`${model.files}/ledger.jsonl`), list(model.full)]);
    await Promise.all(mine.map(async ({ day, public: known }) => {
      const code = await codeOf(await read(`${model.files}/${known!.file}`));
      const entry = open.entries.find((each) => each.file === known!.file);
      checked[day] = { code, good: entry?.file_sha256 === code && full.entries.some((each) => each.day === day && each.forecast_sha256 === entry.record_sha256) };
    }));
    return open.wrong ? { entry: open.wrong, of: 'the list' } : full.wrong ? { entry: full.wrong, of: 'the list of full files' } : undefined;
  }));
  const files = Object.values(checked), bad = files.filter(({ good }) => !good).length;
  const wrong = wrongs.find((each) => each);
  const one = files.length === 1;
  return {
    checked,
    answer: wrong ? `Entry ${wrong.entry} of ${wrong.of} doesn't fit the one before it.`
      : bad ? `${bad} of ${files.length} files ${bad === 1 ? "doesn't" : "don't"} match the list.`
        : `${one ? 'This file matches' : `All ${files.length} files match`} the list, and each entry of the list fits the one before.`,
    how: `Your browser read ${one ? 'it from GitHub and worked out the code. See it under Week' : 'them from GitHub and worked out the codes. See them under Week'}.`,
  };
}
