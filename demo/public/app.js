'use strict';

const el = id => document.getElementById(id);
const chart = el('chart');
const picker = el('date');
const number = n => n.toLocaleString('en-US');
const local = (iso, options) => new Date(iso).toLocaleString('en-US', { timeZone: 'America/New_York', ...options });
const hour = row => local(row.start, {hour:'numeric', timeZoneName:'short'});
const interval = (row, level) => level === 90 ? [row.q05, row.q95] : [row.q25, row.q75];
const span = (row, level) => interval(row, level).map(number).join(' – ');
const metric = (id, value, unit = 'MW') => {
  const label = document.createElement('small');
  label.textContent = unit;
  el(id).replaceChildren(number(value) + ' ', label);
};

let forecast, selected, peak, band = 90, requestId = 0;
let left, step;
function inspect(index) {
  const h = forecast.hours;
  selected = Math.max(0, Math.min(index, h.length - 1));
  const row = h[selected];
  el('selected').textContent = hour(row) + (selected === peak ? ' · Peak' : '');
  metric('value', row.q50);
  el('interval').textContent = band + '% range';
  el('range').textContent = span(row, band) + ' MW';
  el('base').textContent = number(row.baseline) + ' MW';
  const delta = row.q50 - row.baseline;
  el('delta').textContent = (delta > 0 ? '+' : '') + number(delta) + ' MW';
  document.querySelectorAll('.ref').forEach(item => { item.hidden = !el('compare').checked; });
  chart.setAttribute('aria-valuenow', selected);
  chart.setAttribute('aria-valuetext', hour(row) + ', ' + row.q50 + ' MW, ' + band + '% range ' + span(row, band) + ' MW');
  [...el('rows').rows].forEach((tr, i) => tr.classList.toggle('current', i === selected));
}

function draw() {
  if (!forecast || el('dashboard').hidden) return;
  const h = forecast.hours;
  const width = chart.clientWidth, height = chart.clientHeight;
  const bottom = height - 29, top = 20, right = width - 18;
  left = 51;
  step = (right - left) / (h.length - 1);
  const x = i => left + i * step;
  const min = Math.floor(Math.min(...h.map(r => Math.min(r.q05, r.baseline))) / 500) * 500;
  const max = Math.ceil(Math.max(...h.map(r => Math.max(r.q95, r.baseline))) / 500) * 500;
  const y = value => bottom - (value - min) / (max - min) * (bottom - top);
  const points = get => h.map((r,i) => x(i) + ',' + y(get(r)));
  const line = key => points(r => r[key]).join(' ');
  const area = points(r => interval(r, band)[1]).concat(points(r => interval(r, band)[0]).reverse()).join(' ');
  const parts = ['<svg xmlns="http://www.w3.org/2000/svg" aria-hidden="true" font-size="11" fill="#586781">'];
  for (let n = min; n <= max; n += (max - min > 3200 ? 1000 : 500)) {
    parts.push(`<line x1="${left}" x2="${right}" y1="${y(n)}" y2="${y(n)}" stroke="#e5e9f2"/>
      <text x="${left-9}" y="${y(n)+4}" text-anchor="end">${number(n)}</text>`);
  }
  parts.push('<text x="4" y="10">MW</text>');
  h.forEach((r, i) => {
    const t = Number(local(r.start, {hour:'2-digit', hourCycle:'h23'}));
    if (t % (width < 530 ? 6 : 3) === 0) {
      parts.push(`<text x="${x(i)}" y="${height-6}" text-anchor="middle">${t || '00'}:00</text>`);
    }
  });
  parts.push(`<polygon points="${area}" fill="#dee3ff"/>
    <polyline points="${line('q50')}" fill="none" stroke="#3646ba" stroke-width="3" stroke-linejoin="round"/>`);
  if (el('compare').checked) {
    parts.push(`<polyline points="${line('baseline')}" fill="none" stroke="#bf5e2c" stroke-dasharray="6 4" stroke-width="2"/>`);
  }
  parts.push(`<g id="marker"><line y1="${top}" y2="${bottom}" stroke="#6575cc" stroke-dasharray="3 3"/>
    <circle r="6" stroke="white" stroke-width="2.5" fill="#3646ba"/></g></svg>`);
  chart.innerHTML = parts.join('');
  chart.setAttribute('aria-valuemax', h.length-1);
  chart.scaleY = y;
  selectHour(selected);
}

function selectHour(index) {
  inspect(index);
  const marker = el('marker');
  marker.setAttribute('transform', 'translate(' + (left + selected * step) + ' 0)');
  marker.querySelector('circle').setAttribute('cy', chart.scaleY(forecast.hours[selected].q50));
}

function render() {
  const h = forecast.hours;
  const values = h.map(r => r.q50);
  peak = values.indexOf(Math.max(...values));
  selected = peak;
  const low = values.indexOf(Math.min(...values));
  metric('peak', values[peak]);
  metric('low', values[low]);
  metric('energy', (values.reduce((a,b) => a+b, 0) / 1000).toFixed(1), 'GWh');
  el('duration').textContent = h.length + ' hours';
  el('peakTime').textContent = hour(h[peak]);
  el('lowTime').textContent = hour(h[low]);
  el('issue').textContent = 'Simulated issue · ' + local(forecast.issued_at,
    {month:'short',day:'numeric',year:'numeric',hour:'numeric',minute:'2-digit',timeZoneName:'short'});
  el('source').textContent = forecast.source + ' · ' + forecast.date + ' · All values are simulated.';
  el('rows').replaceChildren();
  h.forEach(row => {
    const tr = el('rows').insertRow();
    for (const value of [hour(row), number(row.q50), span(row,90), span(row,50), number(row.baseline)]) {
      tr.insertCell().textContent = value;
    }
  });
  el('dashboard').hidden = false;
  draw();
}

async function json(url) {
  const response = await fetch(url);
  if (!response.ok) throw Error('Request failed');
  return response.json();
}
function failure() {
  el('issue').textContent = 'Simulated forecast unavailable';
  el('error').textContent = 'Could not load the example. Select another day or reload the page.';
  el('error').hidden = false;
}
async function loadDay() {
  const id = ++requestId;
  const date = picker.value;
  el('prev').disabled = picker.selectedIndex <= 0;
  el('next').disabled = picker.selectedIndex >= picker.length - 1;
  el('dashboard').hidden = true;
  el('error').hidden = true;
  el('issue').textContent = 'Loading…';
  try {
    const day = await json('/api/forecast/' + date);
    if (id !== requestId) return;
    if (day.simulated !== true || day.date !== date || !day.hours.length) throw Error('Invalid fixture');
    forecast = day;
    render();
  } catch { if (id === requestId) failure(); }
}
async function start() {
  try {
    const {days} = await json('/api/days');
    if (!days.length) throw Error('No examples');
    days.forEach(day => picker.add(new Option(local(day + 'T12:00:00Z',
      {weekday:'short',month:'short',day:'numeric',year:'numeric'}),day)));
    picker.value = days.includes('2026-07-15') ? '2026-07-15' : days[0];
    await loadDay();
  } catch { failure(); }
}

picker.onchange = loadDay;
el('prev').onclick = () => { picker.selectedIndex--; loadDay(); };
el('next').onclick = () => { picker.selectedIndex++; loadDay(); };
el('info').onclick = () => el('about').showModal();
el('compare').onchange = draw;
el('reset').onclick = () => selectHour(peak);
document.querySelectorAll('[data-band]').forEach(btn => btn.onclick = () => {
  band = Number(btn.dataset.band);
  document.querySelectorAll('[data-band]').forEach(b => b.setAttribute('aria-pressed', String(b === btn)));
  el('bandLabel').textContent = band + '% range';
  draw();
});
chart.onpointerdown = chart.onpointermove = event => {
  if (event.type === 'pointermove' && event.pointerType !== 'mouse' && !event.buttons) return;
  const index = Math.round((event.clientX - chart.getBoundingClientRect().left - left) / step);
  if (index !== selected) selectHour(index);
};
chart.onkeydown = event => {
  const keys = {ArrowLeft:selected-1, ArrowDown:selected-1, ArrowRight:selected+1, ArrowUp:selected+1,
    Home:0, End:forecast.hours.length-1};
  if (Object.hasOwn(keys, event.key)) {
    event.preventDefault();
    selectHour(keys[event.key]);
  }
};
el('download').onclick = () => {
  const columns = ['start','q05','q25','q50','q75','q95','baseline'];
  const csv = ['date,source,issued_at,simulated,start_utc,q05_mw,q25_mw,q50_mw,q75_mw,q95_mw,baseline_mw',
    ...forecast.hours.map(row => [forecast.date,forecast.source,forecast.issued_at,true,...columns.map(k=>row[k])].join(','))];
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([csv.join('\r\n')+'\r\n'],{type:'text/csv'}));
  a.download = 'gridcast-simulated-' + forecast.date + '.csv';
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
new ResizeObserver(draw).observe(chart);
start();
