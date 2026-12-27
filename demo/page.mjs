// Writes the page: public/index.html with the example, the scores and the record filled in, so that all of it can be
// read before any script has run, or without one.
import { readdir, readFile } from 'node:fs/promises';
import path from 'node:path';

import { record, results } from './facts.mjs';
import { Example, html, peak } from './public/example.mjs';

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

const whole = (x) => Math.abs(Math.round(x));
const change = (x) => (Math.round(x) ? `${whole(x)}% ${x < 0 ? 'better' : 'worse'}` : 'the same');

/** Better or worse only if the whole 95% interval says so. */
export const verdict = ({ change: middle, low, high }) => (low < 0 && high > 0 ? 'No clear difference' : change(middle));
export const interval = ({ low, high }) => ((low < 0) === (high < 0)
  ? `${[whole(low), whole(high)].sort((a, b) => a - b).join(' to ')}% ${low < 0 ? 'better' : 'worse'}` : `${change(low)} to ${change(high)}`);

function Scores({ groups }) {
  const most = Math.max(...groups.flatMap((g) => [g.operator_mw, g.gridcast_mw]));
  const bar = (who, name, mw) => html`<p class=${who}><span>${name}</span> <b><svg aria-hidden="true" width=${`${(100 * mw) / most}%`}></svg>${mw.toFixed(0)}</b></p>`;
  return html`<ul class="scores">${groups.map((g) => html`<li>
    <div><h3>${g.name}</h3><p>${verdict(g)}</p></div>
    <div>${bar('operator', 'Grid operator', g.operator_mw)}${bar('gridcast', 'Gridcast', g.gridcast_mw)}</div>
  </li>`)}</ul>`;
}

const dates = new Intl.DateTimeFormat('en-US', { dateStyle: 'long', timeZone: 'UTC' });

export function recordLine({ days, first, last, missed }) {
  if (!days) return 'No day is on record yet.';
  return `${days} ${days === 1 ? 'day' : 'days'} on record, ${dates.formatRange(new Date(first), new Date(last))}. ${missed || 'None'} missed.`;
}

export async function writePage({ template, fixtures, root }) {
  const [days, { groups }, saved] = [await examples(fixtures), await results(root), await record(root)];
  const parts = {
    example: toText(html`<${Example} days=${days} day=${days[0]} hour=${peak(days[0])} shown=${false}/>`),
    scores: toText(html`<${Scores} groups=${groups}/>`),
    intervals: `With 95% certainty: ${groups.map((g) => `${g.name.toLowerCase()} ${interval(g)}`).join('; ')}.`,
    record: recordLine(saved),
  };
  const data = `<script type="application/json" id="days">${JSON.stringify(days).replaceAll('<', '\\u003c')}</script>`;
  return template.replace(/<!-- (\w+) -->/g, (_, name) => parts[name]).replace('</body>', () => `${data}\n</body>`);
}
