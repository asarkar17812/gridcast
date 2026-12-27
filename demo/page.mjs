// Writes the page: public/index.html with the example, the scores and the record filled in, so that all of it can be
// read before any script has run, or without one.
import { readdir, readFile } from 'node:fs/promises';
import path from 'node:path';

import { record, results } from './facts.mjs';
import { Example, html, peak, Record, Scores } from './public/parts.mjs';

const FIXTURE = /^(\d{4}-\d{2}-\d{2})\.json$/;
const VOID = new Set(['input']); // the tags used here that have no end tag

const escape = (text) => String(text).replace(/[&<>"]/g, (c) => `&#${c.charCodeAt(0)};`);

/** What html`...` describes, as text. */
export function toText(node) {
  if (node === null || node === undefined || typeof node === 'boolean') return '';
  if (Array.isArray(node)) return node.map(toText).join('');
  if (typeof node !== 'object') return escape(node);
  if (typeof node.type === 'function') return toText(node.type(node.props));
  const { children, ...rest } = node.props;
  const attributes = Object.entries(rest).filter(([, value]) => !['function', 'undefined'].includes(typeof value) && value !== false && value !== null);
  const start = [node.type, ...attributes.map(([name, value]) => (value === true ? name : `${name}="${escape(value)}"`))].join(' ');
  return `<${start}>${VOID.has(node.type) ? '' : `${toText(children)}</${node.type}>`}`;
}

/** The example days. Real forecasts hold values that may not be shown, so a file that does not call itself simulated stops everything. */
export async function examples(folder) {
  const files = (await readdir(folder, { withFileTypes: true })).filter((e) => e.isFile() && FIXTURE.test(e.name)); // a link could lead anywhere
  return Promise.all(files.map((e) => e.name).sort().map(async (name) => {
    const day = JSON.parse(await readFile(path.join(folder, name), 'utf8'));
    if (day?.simulated !== true || day.source !== 'Gridcast synthetic demo' || `${day.date}.json` !== name) throw new Error(`${name} is not marked as made up`);
    return day;
  }));
}

const FIRST = '2026-07-15'; // the day shown first, if it is there

export async function writePage({ template, fixtures, root }) {
  const [days, { groups }, saved] = [await examples(fixtures), await results(root), await record(root)];
  const day = days.find(({ date }) => date === FIRST) ?? days[0];
  const parts = {
    example: html`<${Example} days=${days} day=${day} hour=${peak(day)} shown=${false}/>`,
    scores: html`<${Scores} groups=${groups}/>`,
    record: html`<${Record} ...${saved}/>`,
  };
  const data = JSON.stringify({ days, saved }).replaceAll('<', '\\u003c');
  return template.replace(/<!-- (\w+) -->/g, (_, name) => toText(parts[name])).replace('</body>', () => `<script type="application/json" id="data">${data}</script>\n</body>`);
}
