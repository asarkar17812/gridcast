// The page as text, before any browser has seen it.
import assert from 'node:assert/strict';
import { mkdir, mkdtemp, readFile, rm, symlink, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import { after, test } from 'node:test';

import { examples, toText } from './page.mjs';
import { html, Record, signed } from './public/parts.mjs';
import { file } from './server.mjs';

const root = await mkdtemp(path.join(os.tmpdir(), 'gridcast-render-'));
after(() => rm(root, { recursive: true, force: true }));

test('all that the page says is there without JavaScript', async () => {
  const page = (await file('index.html')).toString();
  const day = JSON.parse(await readFile(path.join(import.meta.dirname, 'fixtures', '2026-07-15.json'), 'utf8'));
  const [body] = page.split('<script type="application/json"');
  assert.doesNotMatch(page, /<!-- \w+ -->|undefined|NaN|\[object/);
  assert.match(body, /<polyline class="ours" points="0\.00,/);
  assert.equal(/<table class="hours">(.*?)<\/table>/s.exec(body)[1].match(/<th scope="row">/g).length, day.hours.length);
  assert.equal(/<ul class="scores">(.*?)<\/ul>/s.exec(body)[1].match(/<h3>/g).length, 4);
  assert.match(body, /\d+ days on record, December 25/);
  assert.match(body, /<table class="saved">.*<code>[0-9a-f]{12}<\/code>/s);
  assert.doesNotMatch(page, /\sstyle=|\son\w+=/, 'the security policy of the page would block these');
});

test('text is escaped, and only what a tag needs is written', () => {
  assert.equal(toText(html`<p title=${'"a" & <b>'} hidden=${false} disabled=${true} onClick=${() => 1}>${'<i>'}${null}${0}${false}</p>`), '<p title="&#34;a&#34; &#38; &#60;b&#62;" disabled>&#60;i&#62;0</p>');
  assert.equal(toText(html`<input value="1"/>`), '<input value="1">');
});

test('a change is rounded, with a sign that is not a hyphen', () => {
  assert.deepEqual([-8.1, -0.4, 0.4, 2.9].map(signed), ['\u22128', '0', '0', '+3']);
});

test('the record tells of late and missed days, and lists the latest ones first', () => {
  const day = (n, minutes_before = 869) => ({ day: `2027-01-0${n}`, minutes_before, checksum: `${n}`.repeat(64) });
  const text = (...args) => toText(html`<${Record} days=${args[0]} missed=${args[1] ?? []}/>`).replaceAll('\u2009', ' ');
  assert.match(text([]), /No day is on record yet\./);
  assert.match(text([day(1)]), />1 day on record, January 1, 2027\. None missed\.</);
  const page = text([day(1), day(3, 0), day(4), day(5), day(6), day(7, 61)], ['2027-01-02', '2027-01-03']);
  assert.match(page, />6 days on record, January 1 \u2013 7, 2027\. 2 missed\.</);
  assert.deepEqual([...page.matchAll(/<th scope="row">([^<]*)<\/th>\s*<td>([^<]*)<\/td><td><code>(\w*)</g)].map((m) => m.slice(1)), [
    ['Thu, Jan 7', '1 h 1 min', '777777777777'], ['Wed, Jan 6', '14 h 29 min', '666666666666'], ['Tue, Jan 5', '14 h 29 min', '555555555555'],
    ['Mon, Jan 4', '14 h 29 min', '444444444444'], ['Sun, Jan 3', 'No, too late', '333333333333'],
  ]);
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
