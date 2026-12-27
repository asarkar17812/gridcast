// The parts of the page that are made from data, as functions of that data. page.mjs runs each once to write the page,
// so that all can be read without JavaScript. app.mjs runs the example and the record again in the browser, with controls.
import htm from './vendor/htm.mjs';
import { h } from './vendor/preact.mjs';

export const html = htm.bind(h);

const number = (n) => n.toLocaleString('en-US');
const outside = (row) => row.outcome < row.q05 || row.outcome > row.q95;
const between = (low, high) => `${number(low)} to ${number(high)}`;
const clock = (row, options) => new Date(row.start).toLocaleString('en-US', { timeZone: 'America/New_York', hour: 'numeric', ...options });
export const peak = (day) => day.hours.reduce((best, row, i, all) => (row.q50 > all[best].q50 ? i : best), 0);

/** "5 PM". On the day the clocks go back, the hour that comes twice also gets its time zone. */
function hourName(day, row) {
  const twice = day.hours.filter((r) => clock(r) === clock(row)).length > 1;
  return clock(row, twice ? { timeZoneName: 'short' } : {});
}

// The example ---------------------------------------------------------------------------------------------------------

/** Places are in percent of the drawing, so it fits any width by itself. */
function Chart({ day, hour, shown }) {
  const { hours } = day;
  // The scale leaves room for what happened from the start, so that nothing moves when it is shown.
  const loads = hours.flatMap((r) => [r.q05, r.q95, r.baseline, r.outcome]);
  const unit = Math.max(...loads) - Math.min(...loads) > 3200 ? 1000 : 500;
  const [min, max] = [Math.floor(Math.min(...loads) / unit) * unit, Math.ceil(Math.max(...loads) / unit) * unit];
  const x = (i) => (100 * i) / (hours.length - 1);
  const y = (mw) => (100 * (max - mw)) / (max - min);
  const line = (key) => hours.map((row, i) => `${x(i).toFixed(2)},${y(row[key]).toFixed(2)}`);
  const band = (low, high) => [...line(high), ...line(low).reverse()].join(' ');
  const above = (row) => `${y(Math.max(row.q95, shown ? row.outcome : 0))}%`;
  const [top, low] = [hours[peak(day)], hours.reduce((a, b) => (b.q50 < a.q50 ? b : a))];
  return html`<svg class="chart" role="img" aria-label=${`Line chart. Demand is lowest at ${hourName(day, low)}, ${number(low.q50)} MW, and highest at ${hourName(day, top)}, ${number(top.q50)} MW. A table with all hours follows.`}>
    ${Array.from({ length: (max - min) / unit + 1 }, (_, i) => min + i * unit).map((mw) => html`
      <line class="grid" x2="100%" y1=${`${y(mw)}%`} y2=${`${y(mw)}%`}/><text class="mw" x="-8" y=${`${y(mw)}%`} dy=".35em">${number(mw)}</text>`)}
    <text class="mw" x="-8" dy="-1.1em">MW</text>
    ${hours.map((row, i) => {
      const at = Number(clock(row, { hourCycle: 'h23' }));
      return at % 3 === 0 && html`<text class=${at % 6 ? 'hour minor' : 'hour'} x=${`${x(i)}%`} y="100%" dy="1.6em">${clock(row)}</text>`;
    })}
    <svg viewBox="0 0 100 100" preserveAspectRatio="none">
      <polygon class="b90" points=${band('q05', 'q95')}/><polygon class="b50" points=${band('q25', 'q75')}/>
      <polyline class="start" points=${line('baseline').join(' ')}/><polyline class="ours" points=${line('q50').join(' ')}/>
    </svg>
    <text class="peak" x=${`${x(peak(day))}%`} y=${above(top)} dy="-.6em">Peak ${number(top.q50)}</text>
    <line class="cursor" x1=${`${x(hour)}%`} x2=${`${x(hour)}%`} y1=${above(hours[hour])} y2="100%"/>
    <circle class="dot" cx=${`${x(hour)}%`} cy=${`${y(hours[hour].q50)}%`} r="5.5"/>
    ${shown && html`<g class="real" key=${day.date}>
      <svg viewBox="0 0 100 100" preserveAspectRatio="none"><polyline points=${line('outcome').join(' ')}/></svg>
      ${hours.map((row, i) => html`<circle class=${outside(row) ? 'out' : ''} cx=${`${x(i)}%`} cy=${`${y(row.outcome)}%`} r=${outside(row) ? 5 : 3}/>`)}
    </g>`}
  </svg>`;
}

function verdict(day) {
  const miss = (row) => Math.abs(row.outcome - row.q50);
  const worst = day.hours.reduce((a, b) => (miss(b) > miss(a) ? b : a));
  const inside = day.hours.filter((row) => !outside(row)).length;
  return `${inside === day.hours.length ? `All ${inside}` : `${inside} of ${day.hours.length}`} hours landed in the 90% range. `
    + `Largest miss: ${number(miss(worst))} MW, at ${hourName(day, worst)}. ${day.outcome_note ?? ''}`;
}

/** choose() takes what changes: a day, an hour, or whether to show what happened. Without it the controls are off. */
export function Example({ days, day, hour, shown, choose, save }) {
  const row = day.hours[hour];
  const happened = `${number(row.outcome)}${outside(row) ? ', outside' : ''}`;
  const point = (event) => { // a mouse need not be pressed; all else the slider does by itself
    if (event.pointerType !== 'mouse' || event.buttons) return;
    const box = event.currentTarget.getBoundingClientRect();
    const i = Math.round(((event.clientX - box.left) / box.width) * (day.hours.length - 1));
    if (i !== hour) choose({ hour: Math.max(0, Math.min(i, day.hours.length - 1)) });
  };
  return html`
    <fieldset class="days"><legend class="hide">Example day</legend>
      ${days.map((d) => html`<label><input type="radio" name="day" value=${d.date} checked=${d === day} disabled=${!choose}
        onChange=${() => choose({ day: d, hour: peak(d), shown: false })}/><span>${d.name}</span></label>`)}
    </fieldset>
    <h2 id="dayTitle">${clock(day.hours[0], { hour: undefined, weekday: 'long', month: 'long', day: 'numeric', year: 'numeric' })}</h2>
    <p>${day.note}</p>
    <ul class="legend">
      <li><i class="k-line"></i>Forecast</li><li><i class="k-50"></i>50% range</li><li><i class="k-90"></i>90% range</li><li><i class="k-start"></i>Starting forecast</li>
      ${shown && html`<li><i class="k-real"></i>What happened</li><li><i class="k-out"></i>Outside the 90% range</li>`}
    </ul>
    <div class="plot"><div>
      <div class="drawing">
        <input id="hour" type="range" min="0" max=${day.hours.length - 1} value=${hour} disabled=${!choose} aria-label="Hour of the day"
          aria-valuetext=${`${hourName(day, row)}: forecast ${number(row.q50)} MW, 90% range ${between(row.q05, row.q95)}${shown ? `, what happened ${happened}` : ''}`}
          onInput=${(event) => choose({ hour: Number(event.currentTarget.value) })} onPointerMove=${choose && point}/>
        <${Chart} day=${day} hour=${hour} shown=${shown}/>
      </div>
      <div class="now">
        <div><p>${hourName(day, row)}${hour === peak(day) ? ', the peak' : ''}</p><p><strong>${number(row.q50)}</strong> MW</p></div>
        <dl>
          <div><dt>50% range</dt><dd>${between(row.q25, row.q75)}</dd></div>
          <div><dt>90% range</dt><dd>${between(row.q05, row.q95)}</dd></div>
          <div><dt>Starting forecast</dt><dd>${number(row.baseline)}</dd></div>
          ${shown && html`<div><dt>What happened</dt><dd>${happened}</dd></div>`}
        </dl>
      </div>
    </div></div>
    <div class="reveal">
      <button id="reveal" class="main" disabled=${!choose} onClick=${() => choose({ shown: !shown })}>${shown ? 'Hide' : 'Show'} what happened</button>
      <p id="verdict" role="status">${shown ? verdict(day) : 'To see an hour, point at the chart, tap it or use the arrow keys.'}</p>
    </div>
    <details>
      <summary>How to read the chart</summary>
      <p>Demand should land in the darker band about 5 hours in 10, and in the whole band about 9 in 10.</p>
      <p>The starting forecast stands in for the grid operator's, which Gridcast corrects. What happened was drawn at random, and lowered for the storm, so it says nothing about the real model.</p>
    </details>
    <details>
      <summary>All hours as a table</summary>
      <div class="scroll" tabindex="0" role="region" aria-label="All hours as a table"><table class="hours">
        <thead><tr><th scope="col">Hour</th><th scope="col">Forecast</th><th scope="col">50% range</th><th scope="col">90% range</th><th scope="col">Starting</th>${shown && html`<th scope="col">Happened</th>`}</tr></thead>
        <tbody>${day.hours.map((r, i) => html`<tr class=${i === hour ? 'current' : ''}><th scope="row">${hourName(day, r)}</th><td>${number(r.q50)}</td><td>${between(r.q25, r.q75)}</td><td>${between(r.q05, r.q95)}</td><td>${number(r.baseline)}</td>${shown && html`<td>${number(r.outcome)}</td>`}</tr>`)}</tbody>
      </table></div>
      <p class="soft">In MW, New York time. <button class="link" disabled=${!save} onClick=${() => save(day)}>Download as CSV</button></p>
    </details>`;
}

// The scores of the 2026 test -----------------------------------------------------------------------------------------

export const signed = (x) => (Math.round(x) > 0 ? '+' : Math.round(x) < 0 ? '\u2212' : '') + Math.abs(Math.round(x));

export function Scores({ groups }) {
  const most = Math.max(...groups.flatMap((g) => [g.operator_mw, g.gridcast_mw]));
  const bar = (who, name, mw) => html`<p class=${who}><span class="hide">${name} </span><b><svg aria-hidden="true" width=${`${(100 * mw) / most}%`}></svg>${mw.toFixed(0)}</b></p>`;
  return html`<ul class="scores">${groups.map((g) => html`<li>
    <div class="name"><h3>${g.name}</h3><p>${g.note}</p></div>
    <div class="change"><p>${signed(g.change)}%</p><p>(${signed(g.low)} to ${signed(g.high)}%)</p></div>
    <div class="bars">${bar('operator', 'Grid operator', g.operator_mw)}${bar('gridcast', 'Gridcast', g.gridcast_mw)}</div>
  </li>`)}</ul>`;
}

// The record of daily forecasts ---------------------------------------------------------------------------------------

const SHOWN = 5;
const long = new Intl.DateTimeFormat('en-US', { dateStyle: 'long', timeZone: 'UTC' });
const short = new Intl.DateTimeFormat('en-US', { weekday: 'short', month: 'short', day: 'numeric', timeZone: 'UTC' });

export function Record({ days, missed, answer, check }) {
  if (!days.length) return html`<p class="chartTitle">No day is on record yet.</p>`;
  const span = long.formatRange(new Date(days[0].day), new Date(days.at(-1).day));
  return html`
    <p class="chartTitle" id="recordCount">${days.length} ${days.length === 1 ? 'day' : 'days'} on record, ${span}. ${missed.length || 'None'} missed.</p>
    <div class="scroll" tabindex="0" role="region" aria-label="The latest days on record"><table class="saved">
      <thead><tr><th scope="col">Forecast for</th><th scope="col">Saved before it began</th><th scope="col">Fingerprint</th></tr></thead>
      <tbody>${days.slice(-SHOWN).reverse().map((d) => html`<tr><th scope="row">${short.format(new Date(d.day))}</th>
        <td>${d.minutes_before > 0 ? `${Math.floor(d.minutes_before / 60)} h ${d.minutes_before % 60} min` : 'No, too late'}</td><td><code>${d.checksum.slice(0, 12)}</code></td></tr>`)}</tbody>
    </table></div>
    <div class="reveal">
      <button id="check" disabled=${!check} onClick=${check}>Check the record</button>
      <p id="checked" role="status">${answer ?? 'Your browser can check that no entry was changed.'}</p>
    </div>`;
}
