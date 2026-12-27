import assert from 'node:assert/strict';
import { readdirSync, readFileSync } from 'node:fs';
import test from 'node:test';

import { outcomes } from './outcomes.mjs';

const ny = new Intl.DateTimeFormat('en-US', {
  timeZone: 'America/New_York',
  year: 'numeric', month: '2-digit', day: '2-digit',
  hourCycle: 'h23', hour: '2-digit', minute: '2-digit', second: '2-digit',
});

function local(iso) {
  assert.match(iso, /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/);
  const date = new Date(iso);
  assert.equal(date.toISOString(), iso.replace('Z', '.000Z'));
  const parts = Object.fromEntries(ny.formatToParts(date).map(p => [p.type, p.value]));
  return [parts.year, parts.month, parts.day].join('-') + ' ' +
    [parts.hour, parts.minute, parts.second].join(':');
}

const regular = Array.from({length: 24}, (_, h) => h);
const cases = [
  ['2026-03-08', '2026-03-07', regular.filter(h => h !== 2), [10, 19]],
  ['2026-07-15', '2026-07-14', regular, [17]],
  ['2026-08-12', '2026-08-11', regular, [17]],
  ['2026-11-01', '2026-10-31', [0, 1, ...regular.slice(1)], [18]],
];

test('there is a case here for every example day', () => {
  assert.deepEqual(readdirSync(new URL('./fixtures/', import.meta.url)).sort(), cases.map(([date]) => date + '.json'));
});

for (const [date, previous, clock, peaks] of cases) {
  const file = new URL('./fixtures/' + date + '.json', import.meta.url);
  const data = JSON.parse(readFileSync(file, 'utf8'));

  test(date + ' is a complete synthetic New York day issued at 09:35 the prior day', () => {
    const { outcome_note, ...always } = data; // only the day of the storm has it
    assert.equal(typeof outcome_note, date === '2026-08-12' ? 'string' : 'undefined');
    assert.deepEqual(Object.keys(always).sort(), ['date', 'hours', 'issued_at', 'name', 'note', 'simulated', 'source', 'timezone']);
    assert.equal(data.date, date);
    assert.equal(data.timezone, 'America/New_York');
    assert.equal(data.source, 'Gridcast synthetic demo');
    assert.equal(data.simulated, true);
    assert.equal(local(data.issued_at), previous + ' 09:35:00');
    assert.equal(data.hours.length, clock.length);
    for (const [i, row] of data.hours.entries()) {
      const hour = String(clock[i]).padStart(2, '0');
      assert.equal(local(row.start), date + ' ' + hour + ':00:00');
      if (i > 0) {
        assert.equal(Date.parse(row.start) - Date.parse(data.hours[i - 1].start), 3_600_000);
      }
    }
  });

  test(date + ' has integer MW, ordered bands, a distinct baseline and the intended peak hours', () => {
    const levels = ['q05', 'q25', 'q50', 'q75', 'q95'];
    for (const row of data.hours) {
      assert.deepEqual(Object.keys(row).sort(), ['baseline', 'outcome', ...levels, 'start']);
      for (const key of [...levels, 'baseline', 'outcome']) {
        assert.ok(Number.isSafeInteger(row[key]) && row[key] > 0, row.start + ' ' + key);
      }
      for (let j = 1; j < levels.length; j++) {
        assert.ok(row[levels[j - 1]] < row[levels[j]], row.start);
      }
      assert.ok(row.q05 < row.baseline && row.baseline < row.q95);
    }
    assert.ok(data.hours.some(row => row.baseline > row.q50));
    assert.ok(data.hours.some(row => row.baseline < row.q50));
    const medians = data.hours.map(row => row.q50);
    const max = Math.max(...medians);
    assert.equal(clock[medians.indexOf(max)], peaks.at(-1));
    for (const h of peaks) {
      const i = clock.indexOf(h);
      assert.ok(medians[i] > medians[i - 1] && medians[i] > medians[i + 1]);
    }
    if (date === '2026-07-15') assert.ok(max > 8800 && max < 9300);
  });

  test(date + ' has the outcomes that the rule in outcomes.mjs draws, not chosen ones', () => {
    assert.deepEqual(data.hours.map(row => row.outcome), outcomes(data));
  });
}
