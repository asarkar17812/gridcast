'use strict';

const el = (id) => document.getElementById(id);
const number = (n) => n.toLocaleString('en-US');
const local = (time, options) => new Date(time).toLocaleString('en-US', { timeZone: 'America/New_York', ...options });
const between = (low, high) => `${number(low)} to ${number(high)}`;
const outside = (row) => row.outcome < row.q05 || row.outcome > row.q95;

/** A new element with text, never with markup. */
function make(tag, text = '', className = '') {
  const node = document.createElement(tag);
  node.textContent = text;
  node.className = className;
  return node;
}

async function get(route) {
  const response = await fetch(route);
  if (!response.ok) throw new Error(`${route}: ${response.status}`);
  return response;
}
const json = async (route) => (await get(route)).json();

// The example days ----------------------------------------------------------------------------------------------------

const chart = el('chart');
let day, selected, peak, revealed = false, request = 0;
let place; // where an hour and a load lie in the drawing

/** "5 PM". On the day the clocks go back, the hour that comes twice also gets its time zone. */
function hourName(row) {
  const name = local(row.start, { hour: 'numeric' });
  const twice = day.hours.filter((r) => local(r.start, { hour: 'numeric' }) === name).length > 1;
  return twice ? local(row.start, { hour: 'numeric', timeZoneName: 'short' }) : name;
}

function select(index) {
  selected = Math.max(0, Math.min(index, day.hours.length - 1));
  const row = day.hours[selected];
  el('hour').textContent = hourName(row) + (selected === peak ? ', the peak' : '');
  el('value').textContent = number(row.q50);
  el('r50').textContent = between(row.q25, row.q75);
  el('r90').textContent = between(row.q05, row.q95);
  el('base').textContent = number(row.baseline);
  el('real').textContent = number(row.outcome) + (outside(row) ? ', outside' : '');
  chart.setAttribute('aria-valuenow', selected);
  chart.setAttribute('aria-valuetext', `${hourName(row)}: forecast ${number(row.q50)} MW, 90% range ${between(row.q05, row.q95)}`
    + (revealed ? `, what happened ${number(row.outcome)}${outside(row) ? ', outside the range' : ''}` : ''));
  [...el('rows').rows].forEach((tr, i) => tr.classList.toggle('current', i === selected));
  if (!place) return;
  const [x, y] = [place.x(selected), place.y(row.q50)];
  el('cursor').setAttribute('transform', `translate(${x} 0)`);
  el('dot').setAttribute('cy', y);
  el('cursor').firstChild.setAttribute('y1', Math.abs(x - place.x(peak)) < 48 ? place.label + 6 : place.top); // not through the label
}

function draw(wipe = false) {
  const width = chart.clientWidth, height = chart.clientHeight;
  if (!day || !width) return;
  const h = day.hours;
  const [left, right, top, bottom] = [48, width - 14, 34, height - 28];
  const step = (right - left) / (h.length - 1);
  // The scale leaves room for what happened from the start, so that nothing moves when it is shown.
  const all = h.flatMap((r) => [r.q05, r.q95, r.baseline, r.outcome]);
  const unit = Math.max(...all) - Math.min(...all) > 3200 ? 1000 : 500;
  const [min, max] = [Math.floor(Math.min(...all) / unit) * unit, Math.ceil(Math.max(...all) / unit) * unit];
  const x = (i) => left + i * step;
  const y = (mw) => bottom - ((mw - min) / (max - min)) * (bottom - top);
  const label = y(Math.max(h[peak].q95, revealed ? h[peak].outcome : 0)) - 9;
  place = { x, y, left, step, top, label };

  const line = (key) => h.map((r, i) => `${x(i).toFixed(1)},${y(r[key]).toFixed(1)}`);
  const band = (low, high) => [...line(high), ...line(low).reverse()].join(' ');
  const parts = ['<svg aria-hidden="true">'];
  for (let mw = min; mw <= max; mw += unit) {
    parts.push(`<line class="grid" x1="${left}" x2="${right}" y1="${y(mw)}" y2="${y(mw)}"/><text x="${left - 8}" y="${y(mw) + 4}" text-anchor="end">${number(mw)}</text>`);
  }
  parts.push(`<text x="${left - 8}" y="${top - 18}" text-anchor="end">MW</text>`);
  h.forEach((r, i) => {
    if (Number(local(r.start, { hour: 'numeric', hourCycle: 'h23' })) % (width < 560 ? 6 : 3) === 0) {
      parts.push(`<text x="${x(i)}" y="${height - 6}" text-anchor="middle">${local(r.start, { hour: 'numeric' })}</text>`);
    }
  });
  const end = x(peak) > right - 90 ? 'end' : x(peak) < left + 90 ? 'start' : 'middle';
  parts.push(`<polygon class="b90" points="${band('q05', 'q95')}"/><polygon class="b50" points="${band('q25', 'q75')}"/>
    <polyline class="start" points="${line('baseline').join(' ')}"/><polyline class="ours" points="${line('q50').join(' ')}"/>
    <text class="peak" x="${x(peak)}" y="${label}" text-anchor="${end}">Peak ${number(h[peak].q50)}</text>
    <g id="cursor"><line y2="${bottom}"/><circle id="dot" r="5.5"/></g>`);
  if (revealed) {
    parts.push(`<g class="real${wipe ? ' wipe' : ''}"><polyline points="${line('outcome').join(' ')}"/>
      ${h.map((r, i) => `<circle cx="${x(i)}" cy="${y(r.outcome)}" ${outside(r) ? 'r="4.5" class="out"' : 'r="3"'}/>`).join('')}</g>`);
  }
  chart.innerHTML = `${parts.join('')}</svg>`; // numbers and hours only
  chart.setAttribute('aria-valuemax', h.length - 1);
  select(selected);
}

function reveal(show) {
  revealed = show;
  el('forecast').classList.toggle('revealed', show);
  el('reveal').textContent = show ? 'Hide what happened' : 'Show what happened';
  el('reveal').setAttribute('aria-expanded', show);
  if (show) {
    const miss = (r) => Math.abs(r.outcome - r.q50);
    const worst = day.hours.reduce((a, b) => (miss(b) > miss(a) ? b : a));
    const inside = day.hours.filter((r) => !outside(r)).length;
    el('verdict').textContent = `${inside === day.hours.length ? `All ${inside}` : `${inside} of ${day.hours.length}`} hours landed inside the 90% range. `
      + `The largest miss was ${number(miss(worst))} MW, at ${hourName(worst)}. ${day.outcome_note ?? ''}`;
  } else {
    el('verdict').textContent = 'Point at the chart, or use the arrow keys, to read an hour.';
  }
  draw(show);
}

function render() {
  const h = day.hours;
  const loads = h.map((r) => r.q50);
  const at = (value) => loads.indexOf(value);
  peak = selected = at(Math.max(...loads));
  const low = at(Math.min(...loads));
  el('dayTitle').textContent = local(h[0].start, { weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' });
  el('note').textContent = day.note;
  el('summary').textContent = `Expected peak ${number(loads[peak])} MW at ${hourName(h[peak])}, low ${number(loads[low])} MW at ${hourName(h[low])}, `
    + `${(loads.reduce((a, b) => a + b, 0) / 1000).toFixed(1)} GWh over ${h.length} hours.`;
  el('rows').replaceChildren(...h.map((r) => {
    const tr = make('tr');
    const name = make('th', hourName(r));
    name.scope = 'row';
    tr.append(name, make('td', number(r.q50)), make('td', between(r.q25, r.q75)), make('td', between(r.q05, r.q95)), make('td', number(r.baseline)), make('td', number(r.outcome), 'after'));
    return tr;
  }));
  el('forecast').hidden = false;
  reveal(false);
}

async function load(date) {
  const id = ++request;
  for (const button of el('days').children) button.setAttribute('aria-pressed', button.value === date);
  el('error').hidden = true;
  el('forecast').classList.add('waiting'); // the last day stays in view until the next one is here
  try {
    const next = await json(`api/forecast/${date}`);
    if (id !== request) return;
    if (next.simulated !== true || next.date !== date || !next.hours.length) throw new Error('not an example day');
    day = next;
    render();
  } catch {
    if (id === request) failed();
  }
  if (id === request) el('forecast').classList.remove('waiting');
}

function failed() {
  el('forecast').hidden = true;
  el('error').textContent = 'This example could not be loaded. Choose another day or reload the page.';
  el('error').hidden = false;
}

async function example() {
  try {
    const { days } = await json('api/days');
    el('days').replaceChildren(...days.map(({ date, name }) => {
      const button = make('button', name);
      button.value = date;
      button.onclick = () => {
        history.replaceState(null, '', `?day=${date}`);
        load(date);
      };
      return button;
    }));
    const asked = new URLSearchParams(location.search).get('day');
    await load([asked, '2026-07-15', days[0].date].find((d) => days.some(({ date }) => date === d)));
  } catch {
    failed();
  }
}

function csv() {
  const keys = ['start', 'q05', 'q25', 'q50', 'q75', 'q95', 'baseline', 'outcome'];
  const lines = ['date,source,issued_at,simulated,start_utc,q05_mw,q25_mw,q50_mw,q75_mw,q95_mw,baseline_mw,outcome_mw',
    ...day.hours.map((r) => [day.date, day.source, day.issued_at, true, ...keys.map((k) => r[k])].join(','))];
  const a = make('a');
  a.href = URL.createObjectURL(new Blob([`${lines.join('\r\n')}\r\n`], { type: 'text/csv' }));
  a.download = `gridcast-simulated-${day.date}.csv`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

el('reveal').onclick = () => reveal(!revealed);
el('download').onclick = csv;
chart.onpointerdown = chart.onpointermove = (event) => {
  if (!place || (event.type === 'pointermove' && event.pointerType !== 'mouse' && !event.buttons)) return;
  const index = Math.round((event.clientX - chart.getBoundingClientRect().left - place.left) / place.step);
  if (index !== selected) select(index);
};
chart.onkeydown = (event) => {
  const to = { ArrowLeft: selected - 1, ArrowDown: selected - 1, ArrowRight: selected + 1, ArrowUp: selected + 1, Home: 0, End: day.hours.length - 1 };
  if (!Object.hasOwn(to, event.key)) return;
  event.preventDefault();
  select(to[event.key]);
};
new ResizeObserver(() => draw()).observe(chart);

// The scores of the 2026 test -----------------------------------------------------------------------------------------

const signed = (x) => (Math.round(x) > 0 ? '+' : Math.round(x) < 0 ? '\u2212' : '') + Math.abs(Math.round(x));

async function scores() {
  try {
    const { groups } = await json('api/results');
    const full = Math.max(...groups.flatMap((g) => [g.operator_mw, g.gridcast_mw]));
    const bar = (mw, className, who) => {
      const node = make('div', '', `score ${className}`);
      const fill = make('i');
      fill.style.width = `${(78 * mw) / full}%`; // the rest is for the number
      node.append(make('span', `${who} `, 'hide'), fill, make('b', mw.toFixed(0)));
      return node;
    };
    el('scores').replaceChildren(...groups.map((g) => {
      const tr = make('tr');
      const name = make('th', g.name);
      name.scope = 'row';
      name.append(make('small', g.note));
      const bars = make('td');
      bars.append(bar(g.operator_mw, 'operator', 'Grid operator'), bar(g.gridcast_mw, 'gridcast', 'Gridcast'));
      const change = make('td', `${signed(g.change)}%`, 'change');
      change.append(make('small', `(${signed(g.low)} to ${signed(g.high)}%)`));
      tr.append(name, bars, change);
      return tr;
    }));
  } catch {
    el('scores').rows[0].cells[0].textContent = 'The scores could not be loaded. They are also in the README on GitHub.';
  }
}

// The record of daily forecasts ---------------------------------------------------------------------------------------

const SHOWN = 7;

async function record() {
  try {
    const { days, missed } = await json('api/record');
    if (!days.length) throw new Error('empty');
    const date = (d) => local(`${d}T12:00:00Z`, { month: 'short', day: 'numeric', year: 'numeric' });
    el('recordCount').textContent = `${days.length} ${days.length === 1 ? 'day' : 'days'} on record, ${date(days[0].day)} to ${date(days.at(-1).day)}, ${missed.length || 'none'} missed`;
    el('saved').replaceChildren(...days.slice(-SHOWN).reverse().map((d) => {
      const early = d.minutes_before > 0 ? `${Math.floor(d.minutes_before / 60)} h ${d.minutes_before % 60} min` : 'No, too late';
      const print = make('td');
      print.append(make('code', d.checksum.slice(0, 12)));
      print.title = d.checksum;
      const tr = make('tr');
      const name = make('th', local(`${d.day}T12:00:00Z`, { weekday: 'short', month: 'short', day: 'numeric' }));
      name.scope = 'row';
      tr.append(name, make('td', early), print);
      return tr;
    }));
  } catch {
    el('recordCount').textContent = 'The record could not be loaded. It is forecasts/ledger.jsonl on GitHub.';
    el('check').disabled = true;
  }
}

const hex = (buffer) => [...new Uint8Array(buffer)].map((b) => b.toString(16).padStart(2, '0')).join('');

/** Recomputes the fingerprint of every line here and compares it with the one that the next line holds. */
async function check() {
  el('check').disabled = true;
  try {
    const lines = (await (await get('api/ledger')).text()).split('\n').slice(0, -1);
    const prints = await Promise.all(lines.map(async (line) => hex(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(line)))));
    const broken = lines.findIndex((line, i) => JSON.parse(line).previous_line_sha256 !== (i ? prints[i - 1] : null));
    el('checked').textContent = broken === -1
      ? `All ${lines.length} lines fit together. None was changed after the next one was written, unless every later line was rewritten too.`
      : `Line ${broken + 1} does not fit the line before it. One of the two was changed.`;
  } catch {
    el('checked').textContent = 'The record could not be checked here. Reload the page and try again.';
  }
  el('check').disabled = false;
}
el('check').onclick = check;

example();
scores();
record();
