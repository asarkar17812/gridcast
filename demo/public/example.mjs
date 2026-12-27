// The example forecast as a function of what is chosen. page.mjs runs it once to write the page, so that the chart is
// there without JavaScript; app.mjs runs it again in the browser after every choice.
import htm from './vendor/htm.mjs';
import { h } from './vendor/preact.mjs';

export const html = htm.bind(h);

export const number = (n) => n.toLocaleString('en-US');
export const outside = (row) => row.outcome < row.q05 || row.outcome > row.q95;
export const peak = (day) => day.hours.reduce((best, row, i, all) => (row.q50 > all[best].q50 ? i : best), 0);

const clock = (row, options) => new Date(row.start).toLocaleString('en-US', { timeZone: 'America/New_York', hour: 'numeric', ...options });
const range = (row) => `${number(row.q05)} to ${number(row.q95)}`;

/** "5 PM". On the day the clocks go back, the hour that comes twice also gets its time zone. */
export function hourName(day, row) {
  const twice = day.hours.filter((r) => clock(r) === clock(row)).length > 1;
  return clock(row, twice ? { timeZoneName: 'short' } : {});
}

function verdict(day) {
  const inside = day.hours.filter((row) => !outside(row)).length;
  return `${inside === day.hours.length ? `All ${inside}` : `${inside} of ${day.hours.length}`} hours landed in the range. ${day.outcome_note ?? ''}`;
}

/** All days share one scale, so that they can be compared. Places are in percent, so the drawing fits any width by itself. */
function Chart({ days, day, hour, shown, onHour }) {
  const loads = days.flatMap((d) => d.hours.flatMap((r) => [r.q05, r.q95, r.outcome]));
  const [min, max] = [Math.floor(Math.min(...loads) / 1000), Math.ceil(Math.max(...loads) / 1000)];
  const x = (i) => (100 * i) / (day.hours.length - 1);
  const y = (mw) => (100 * (max - mw / 1000)) / (max - min);
  const line = (key) => day.hours.map((row, i) => `${x(i).toFixed(2)},${y(row[key]).toFixed(2)}`);
  const top = day.hours[peak(day)];
  const low = day.hours.reduce((a, b) => (b.q50 < a.q50 ? b : a));
  const point = (event) => {
    if (event.type === 'pointermove' && event.pointerType !== 'mouse' && !event.buttons) return;
    const box = event.currentTarget.getBoundingClientRect();
    const i = Math.round(((event.clientX - box.left) / box.width) * (day.hours.length - 1));
    onHour(Math.max(0, Math.min(i, day.hours.length - 1)));
  };
  return html`<svg class="chart" role="img" onPointerDown=${onHour && point} onPointerMove=${onHour && point}
      aria-label=${`Line chart. Demand is lowest at ${hourName(day, low)}, ${number(low.q50)} megawatts, and highest at ${hourName(day, top)}, ${number(top.q50)} megawatts. All hours are in the table below.`}>
    <rect class="area" width="100%" height="100%"/>
    ${[2000, 4000, 6000, 8000, 10000, 12000].filter((mw) => mw >= min * 1000 && mw <= max * 1000).map((mw) => html`
      <line class="grid" x2="100%" y1=${`${y(mw)}%`} y2=${`${y(mw)}%`}/><text class="mw" x="-10" y=${`${y(mw)}%`} dy=".35em">${number(mw)}</text>`)}
    ${day.hours.map((row, i) => Number(clock(row, { hourCycle: 'h23' })) % 3 === 0
      && html`<text class=${Number(clock(row, { hourCycle: 'h23' })) % 6 ? 'hour minor' : 'hour'} x=${`${x(i)}%`} y="100%" dy="2.3em">${clock(row)}</text>`)}
    <svg viewBox="0 0 100 100" preserveAspectRatio="none">
      <polygon class="range" points=${[...line('q95'), ...line('q05').reverse()].join(' ')}/>
      <polyline class="forecast" points=${line('q50').join(' ')}/>
    </svg>
    <line class="cursor" x1=${`${x(hour)}%`} x2=${`${x(hour)}%`} y2="100%"/>
    <circle class="dot" cx=${`${x(hour)}%`} cy=${`${y(day.hours[hour].q50)}%`} r="7"/>
    ${shown && html`<g class="actual" key=${day.date}>
      <svg viewBox="0 0 100 100" preserveAspectRatio="none"><polyline points=${line('outcome').join(' ')}/></svg>
      ${day.hours.map((row, i) => html`<circle class=${outside(row) ? 'out' : ''} cx=${`${x(i)}%`} cy=${`${y(row.outcome)}%`} r=${outside(row) ? 5.5 : 3.5}/>`)}
    </g>`}
  </svg>`;
}

/** choose() takes what changes: a day, an hour, or whether to show what happened. Without it the controls are off. */
export function Example({ days, day, hour, shown, choose, save }) {
  const row = day.hours[hour];
  const happened = shown ? `${number(row.outcome)}${outside(row) ? ', outside the range' : ''}` : '';
  return html`
    <div class="controls">
      <fieldset><legend>Choose a day</legend>
        ${days.map((d) => html`<label><input type="radio" name="day" value=${d.date} checked=${d === day} disabled=${!choose}
          onChange=${() => choose({ day: d, hour: peak(d) })}/>${d.name}</label>`)}
      </fieldset>
      <label><input id="shown" type="checkbox" checked=${shown} disabled=${!choose} onChange=${() => choose({ shown: !shown })}/>Show what happened</label>
    </div>
    <p id="note" role="status">${shown ? verdict(day) : day.note}</p>
    <div class="now">
      <p>${hourName(day, row)}${hour === peak(day) ? ', the peak' : ''}</p>
      <p><strong>${number(row.q50)}</strong> megawatts</p>
      <p><span>90% range: ${range(row)}</span> ${shown && html`<span>What happened: ${happened}</span>`}</p>
    </div>
    <div class="plot">
      <${Chart} days=${days} day=${day} hour=${hour} shown=${shown} onHour=${choose && ((i) => i !== hour && choose({ hour: i }))}/>
      <input class="slider" type="range" min="0" max=${day.hours.length - 1} value=${hour} disabled=${!choose} aria-label="Hour of the day"
        aria-valuetext=${`${hourName(day, row)}: ${number(row.q50)} megawatts, 90% range ${range(row)}${shown ? `, what happened ${happened}` : ''}`}
        onInput=${(event) => choose({ hour: Number(event.currentTarget.value) })}/>
    </div>
    <ul class="key">
      <li><i class="k-forecast"></i>Forecast</li>
      <li><i class="k-range"></i>90% range: should hold the real figure 9 times in 10</li>
      ${shown && html`<li><i class="k-actual"></i>What happened</li><li><i class="k-out"></i>Outside the range</li>`}
    </ul>
    <details>
      <summary>All hours as a table</summary>
      <div class="scroll" tabindex="0" role="region" aria-label="All hours as a table"><table>
        <thead><tr><th scope="col">Hour</th><th scope="col">Forecast (MW)</th><th scope="col">90% range</th><th scope="col">Happened</th></tr></thead>
        <tbody>${day.hours.map((r) => html`<tr><th scope="row">${hourName(day, r)}</th><td>${number(r.q50)}</td><td>${range(r)}</td><td>${number(r.outcome)}</td></tr>`)}</tbody>
      </table></div>
      <button class="download" disabled=${!save} onClick=${() => save(day)}>Download as CSV</button>
    </details>`;
}
