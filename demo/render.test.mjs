// The page as text, before any browser has seen it.
import assert from 'node:assert/strict';
import { mkdir, mkdtemp, readFile, rm, symlink, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { after, test } from 'node:test';

import { examples, interval, recordLine, toText, verdict } from './page.mjs';
import { html } from './public/example.mjs';
import { file } from './server.mjs';

const root = await mkdtemp(path.join(os.tmpdir(), 'gridcast-render-'));
after(() => rm(root, { recursive: true, force: true }));

test('all that the page says is there without JavaScript', async () => {
  const page = (await file('index.html')).toString();
  const day = JSON.parse(await readFile(path.join(import.meta.dirname, 'fixtures', '2026-07-15.json'), 'utf8'));
  const [body] = page.split('<script type="application/json"');
  assert.doesNotMatch(page, /<!-- \w+ -->|undefined|NaN|\[object/);
  assert.match(body, /<polyline class="forecast" points="0\.00,/);
  assert.equal(body.match(/<tr><th scope="row">/g).length, day.hours.length);
  assert.equal(body.match(/<h3>/g).length, 4);
  assert.match(body, /\d+ days on record, December 25/);
  assert.doesNotMatch(page, /\sstyle=|\son\w+=/, 'the security policy of the page would block these');
});

test('text is escaped, and only what a tag needs is written', () => {
  assert.equal(toText(html`<p title=${'"a" & <b>'} hidden=${false} disabled=${true} onClick=${() => 1}>${'<i>'}${null}${0}${false}</p>`), '<p title="&#34;a&#34; &#38; &#60;b&#62;" disabled>&#60;i&#62;0</p>');
  assert.equal(toText(html`<input value="1"/>`), '<input value="1">');
});

test('better or worse is said only when the whole interval agrees', () => {
  assert.deepEqual([[-8.1, -12.6, -4.1], [-0.5, -4.6, 2.9], [7, 2, 11]].map(([change, low, high]) => [verdict({ change, low, high }), interval({ low, high })]), [
    ['8% better', '4 to 13% better'], ['No clear difference', '5% better to 3% worse'], ['7% worse', '2 to 11% worse'],
  ]);
});

test('the record is told in one line', () => {
  const line = (...args) => recordLine(Object.fromEntries(args.map((x, i) => [['days', 'first', 'last', 'missed'][i], x]))).replaceAll('\u2009', ' ');
  assert.equal(line(0), 'No day is on record yet.');
  assert.equal(line(1, '2026-12-25', '2026-12-25', 0), '1 day on record, December 25, 2026. None missed.');
  assert.equal(line(300, '2026-12-25', '2027-10-31', 11), '300 days on record, December 25, 2026 – October 31, 2027. 11 missed.');
});

test('a file that is not marked as made up stops the page, and a link to a file elsewhere is not followed', async (t) => {
  const good = { date: '2026-01-01', source: 'Gridcast synthetic demo', simulated: true, hours: [] };
  const attempt = async (name, text) => {
    const folder = await mkdtemp(path.join(root, 'days-'));
    await writeFile(path.join(folder, name), text);
    return examples(folder);
  };
  assert.deepEqual(await attempt('2026-01-01.json', JSON.stringify(good)), [good]);
  assert.deepEqual(await attempt('notes.json', '{}'), []);
  for (const bad of [{ ...good, simulated: false }, { ...good, simulated: 'true' }, { ...good, source: 'NYISO' }, { ...good, date: '2026-01-02' }, null]) {
    await assert.rejects(attempt('2026-01-01.json', JSON.stringify(bad)), /is not marked as made up/);
  }
  await assert.rejects(attempt('2026-01-01.json', '{"simul'));

  const linked = path.join(root, 'linked');
  await mkdir(linked);
  await writeFile(path.join(root, 'outside.json'), JSON.stringify(good));
  try {
    await symlink(path.join(root, 'outside.json'), path.join(linked, '2026-01-01.json'));
  } catch (error) {
    return t.skip(`no links here: ${error.code}`); // Windows allows them only to some users
  }
  assert.deepEqual(await examples(linked), []);
});
