// What needs the browser: the controls of the example and the check of the record. All else is in the page already.
import { Example, html, peak, Record } from './parts.mjs';
import { hydrate, render } from './vendor/preact.mjs';

const { days, saved } = JSON.parse(document.getElementById('data').textContent);

/** Takes over a part as page.mjs wrote it. Returns a function that draws it again with what has changed. */
function start(id, Part, first, controls) {
  const at = document.getElementById(id);
  let now = first;
  const change = (changes) => {
    now = { ...now, ...changes };
    render(html`<${Part} ...${now}/>`, at);
  };
  hydrate(html`<${Part} ...${first}/>`, at);
  change(controls(change));
}

// The example ---------------------------------------------------------------------------------------------------------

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

const first = days.find((day) => day.date === document.querySelector('#days [type=radio][checked]').value);
start('days', Example, { days, day: first, hour: peak(first), shown: false }, (choose) => ({ choose, save }));

// The record ----------------------------------------------------------------------------------------------------------

const hex = (buffer) => [...new Uint8Array(buffer)].map((b) => b.toString(16).padStart(2, '0')).join('');
const fingerprint = async (line) => hex(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(line)));

/** Computes the fingerprint of every entry and compares it with the one that the next entry holds. */
async function check() {
  try {
    const response = await fetch('ledger.jsonl');
    if (!response.ok) throw new Error(response.status);
    const lines = (await response.text()).split('\n').slice(0, -1);
    const prints = await Promise.all(lines.map(fingerprint));
    const broken = lines.findIndex((line, i) => JSON.parse(line).previous_line_sha256 !== (i ? prints[i - 1] : null));
    return broken === -1
      ? `All ${lines.length} entries fit together. A change would show, unless every later entry was rewritten too.`
      : `Entry ${broken + 1} does not fit the one before it. One of the two was changed.`;
  } catch {
    return 'The record did not load. Check your connection and try again.';
  }
}

start('saved', Record, saved, (change) => ({
  check: async () => {
    change({ answer: 'Checking.' });
    change({ answer: await check() });
  },
}));
