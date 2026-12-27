// What needs the browser: the controls of the example, the CSV and the check of the record. All else is in the page.
import { Example, html, peak } from './example.mjs';
import { hydrate, render } from './vendor/preact.mjs';

const el = (id) => document.getElementById(id);

// The example ---------------------------------------------------------------------------------------------------------

const days = JSON.parse(el('days').textContent);
let chosen = { day: days[0], hour: peak(days[0]), shown: false };

function choose(change) {
  chosen = { ...chosen, ...change };
  render(html`<${Example} days=${days} ...${chosen} choose=${choose} save=${save}/>`, el('example'));
}

function save(day) {
  const keys = ['start', 'q05', 'q25', 'q50', 'q75', 'q95', 'baseline', 'outcome'];
  const lines = ['date,source,issued_at,simulated,start_utc,q05_mw,q25_mw,q50_mw,q75_mw,q95_mw,baseline_mw,outcome_mw',
    ...day.hours.map((row) => [day.date, day.source, day.issued_at, true, ...keys.map((key) => row[key])].join(','))];
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([`${lines.join('\r\n')}\r\n`], { type: 'text/csv' }));
  a.download = `gridcast-made-up-${day.date}.csv`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

hydrate(html`<${Example} days=${days} ...${chosen}/>`, el('example')); // as page.mjs wrote it
choose({}); // now with working controls

// The record ----------------------------------------------------------------------------------------------------------

const hex = (buffer) => [...new Uint8Array(buffer)].map((b) => b.toString(16).padStart(2, '0')).join('');
const fingerprint = async (line) => hex(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(line)));

/** Computes the fingerprint of every entry and compares it with the one that the next entry holds. */
async function check() {
  el('check').disabled = true;
  el('checked').textContent = 'Checking.';
  try {
    const response = await fetch('ledger.jsonl');
    if (!response.ok) throw new Error(response.status);
    const lines = (await response.text()).split('\n').slice(0, -1);
    const prints = await Promise.all(lines.map(fingerprint));
    const broken = lines.findIndex((line, i) => JSON.parse(line).previous_line_sha256 !== (i ? prints[i - 1] : null));
    el('checked').textContent = broken === -1
      ? `All ${lines.length} entries fit together.`
      : `Entry ${broken + 1} does not fit the one before it. One of the two was changed.`;
  } catch {
    el('checked').textContent = 'The record did not load. Check your connection and try again.';
  }
  el('check').disabled = false;
}
el('check').onclick = check;
el('check').disabled = false;
