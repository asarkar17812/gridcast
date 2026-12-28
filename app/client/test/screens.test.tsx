// The screens as a phone would draw them, fed with the service's real answers: npm test
import { fireEvent, render, screen, within, waitFor } from '@testing-library/react-native';
import { AccessibilityInfo, Dimensions } from 'react-native';
import { execFileSync } from 'node:child_process';
import { createHash, webcrypto } from 'node:crypto';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

import type { Entry } from '../src/api';
import About from '../src/app/about';
import HowItWorks from '../src/app/how-it-works';
import Live from '../src/app/index';
import Record from '../src/app/record';
import { check } from '../src/check';
import { last } from '../src/street/moment';

const ANSWERS = JSON.parse(execFileSync(process.platform === 'win32' ? 'python' : 'python3',
  ['-c', [
    'import json, local, service',
    'local.read_public = lambda: b""', // tests don't ask GitHub
    'print(json.dumps({path: answer() for path, answer in local.ROUTES.items() if path != "/api/live"}))'].join('\n')],
  { cwd: path.join(__dirname, '..', '..', 'api'), encoding: 'utf8' }));

/** An answer of the live page, of the same shape as the service's: today's numbers climb by the hour, tomorrow's too. */
const LIVE = (() => {
  const first = new Date();
  first.setHours(0, 0, 0, 0);
  const day = (n: number) => ({
    date: `day ${n}`, title: `Day ${n}`, weekday: 'Monday', month: 1, hot: false, sunrise: 7, sunset: 17, peak: 23, made: 'Sunday at 9:30 AM', busy: null,
    hours: Array.from({ length: 24 }, (_, clock) => ({
      name: `${clock % 12 || 12} ${clock < 12 ? 'AM' : 'PM'}`, clock, start: first.getTime() / 1000 + (24 * n + clock) * 3600,
      q05: 4600 + 10 * clock, q25: 4900 + 10 * clock, q50: 5000 + 10 * clock, q75: 5100 + 10 * clock, q95: 5400 + 10 * clock, degrees: 40, sky: 'clouds', words: 'Cloudy',
    })),
  });
  return { days: [day(0), day(1)], next: null, rough: null, until: null };
})();
ANSWERS['/api/live'] = LIVE;

let online = true;
beforeEach(() => {
  online = true;
  global.fetch = jest.fn(async (url: string) => {
    if (!online) throw new Error('offline');
    return { ok: true, json: async () => ANSWERS[new URL(url).pathname] };
  }) as unknown as typeof fetch;
});

/** A street draws once it knows its size, which a test has to say. */
async function measure() {
  for (const [name, layout] of [['picture', { width: 390, height: 650 }], ['head', { width: 390, height: 200 }]] as const) {
    for (const each of screen.getAllByTestId(name)) await fireEvent(each, 'layout', { nativeEvent: { layout: { x: 0, y: 0, ...layout } } });
  }
}
const slider = () => screen.getByRole('slider', { name: /: hour of the day$/ });
const step = () => fireEvent(slider(), 'accessibilityAction', { nativeEvent: { actionName: 'increment' } });
beforeEach(() => { jest.spyOn(AccessibilityInfo, 'isReduceMotionEnabled').mockResolvedValue(true); }); // nothing glides, so nothing has to be waited for
beforeEach(() => { Dimensions.set({ window: { width: 390, height: 844, scale: 3, fontScale: 1 } }); });

let mockPath = '/'; // where the reader is
jest.mock('expo-router', () => ({ ...jest.requireActual('expo-router'), usePathname: () => mockPath }));
beforeEach(() => { mockPath = '/'; });

/** How it works opens at the reader's month and hour, so a test says which: here one in July, at 5 PM. */
function inJuly() {
  mockPath = '/how-it-works';
  last.clock = undefined;
  return jest.spyOn(Date.prototype, 'toLocaleString').mockReturnValue('7/15, 17');
}

test('a day can be chosen, read hour by hour, and compared with what happened', async () => {
  const today = inJuly();
  await render(<HowItWorks/>);
  await screen.findByRole('radio', { name: 'Example forecast' });
  today.mockRestore();
  expect(screen.queryByText('Made-up numbers')).toBeNull(); // it opens on real past days
  await fireEvent.press(screen.getByRole('radio', { name: 'Example forecast' }));
  await measure();
  expect(screen.getByText('Made-up numbers')).toBeOnTheScreen();
  expect(screen.getByText('5 PM, whole city, made-up day', { includeHiddenElements: true })).toBeOnTheScreen(); // the hour stays when the kind of day changes
  expect(screen.queryByText(/^This day never happened\./)).toBeNull();
  await fireEvent.press(screen.getByRole('button', { name: 'Why are the numbers made up?' }));
  expect(screen.getByText(/^This day never happened\./)).toBeOnTheScreen();

  expect(slider()).toHaveAccessibilityValue({ text: '5 PM: forecast about 6,480 megawatts, likely 6,220 to 6,780' });
  await step();
  expect(slider()).toHaveAccessibilityValue({ text: '6 PM: forecast about 6,540 megawatts, likely 6,290 to 6,830' });

  await fireEvent.press(screen.getByRole('radio', { name: 'Surprise storm' }));
  expect(screen.queryByText(/made-up hours/)).toBeNull();
  expect(screen.getByText(/landed in the band 75% of the time, not 90%/)).toBeOnTheScreen();
  expect(screen.getByText('In 2026 the band held only 75% on such days.', { includeHiddenElements: true })).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'Show what happened' }));
  expect(await screen.findByText(/18 of 24 made-up hours landed in the band, where about 22 should/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'Compare with the grid operator' }));
  expect(slider()).toHaveAccessibilityValue({ text: '7 PM: forecast about 8,920 megawatts, likely 8,300 to 9,500, what happened 7,640, outside the band, grid operator 8,810' });

  expect(screen.queryByRole('radio', { name: 'Clocks go back' })).toBeNull();
  await fireEvent.press(screen.getByRole('button', { name: 'More days' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Clocks go back' }));
  expect(screen.getByText(/so 25 hours/)).toBeOnTheScreen();
  expect(slider()).toHaveAccessibilityValue({ max: 24 });

  await fireEvent.press(screen.getAllByRole('button', { name: 'All hours as a table' })[0]);
  expect(screen.getByRole('button', { name: 'Hide the table' })).toBeExpanded();
});

test('the page about how it works says what it needs and where it falls short', async () => {
  await render(<HowItWorks/>);
  await screen.findByText('Where it falls short');
  expect(screen.getByLabelText('One day of Gridcast')).toBeOnTheScreen();
  for (const limit of ['Hot days', 'Storms', 'A later start', 'Not shown here']) expect(screen.getByText(limit)).toBeOnTheScreen();
  expect(screen.getByText(/Gridcast's misses were only 4% smaller/)).toBeOnTheScreen();
});

test('the part for technical readers is closed until somebody opens it, and says where Gridcast is no better', async () => {
  mockPath = '/how-it-works';
  await render(<HowItWorks/>);
  await screen.findByText('For technical readers');
  expect(screen.queryByText('Each model alone')).toBeNull();
  await fireEvent.press(screen.getByRole('button', { name: 'Show the technical details' }));
  await screen.findByText('Each model alone');
  const busiest = ANSWERS['/api/method'].kinds.at(-1)!, minus = (x: number) => (x < 0 ? `−${-x}` : String(x));
  expect(busiest.miss[0]).toBeLessThan(0);
  expect(screen.getByText(`${minus(busiest.miss[0])}% (${minus(busiest.miss[1])}\u00a0to\u00a0${minus(busiest.miss[2])})`)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('radio', { name: 'Range loss' }));
  expect(screen.queryByText(`${minus(busiest.miss[0])}% (${minus(busiest.miss[1])}\u00a0to\u00a0${minus(busiest.miss[2])})`)).toBeNull();
  const weather = ANSWERS['/api/method'].adds.inputs[2], trees = ANSWERS['/api/method'].adds.models[3];
  const gain = ([middle, low, high]: number[]) => `${middle.toFixed(1)}\u00a0MW (${low < 0 ? '−' : ''}${Math.abs(low).toFixed(1)}\u00a0to\u00a0${high.toFixed(1)})`;
  expect(screen.getByText(gain(weather.adds))).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('radio', { name: 'By model' }));
  expect(trees.adds[1]).toBeLessThan(0); // the study could not show that the trees help, and the part says so
  expect(screen.getByText(gain(trees.adds))).toBeOnTheScreen();
  expect(screen.getByText(/the boosted trees add too little to be sure of/)).toBeOnTheScreen();
  await fireEvent.press(screen.getAllByText('Hide the technical details').at(-1)!);
  expect(screen.queryByText('Each model alone')).toBeNull();
});

test('the main page follows the clock, and shows the forecast made the day before', async () => {
  await render(<Live/>);
  await screen.findByRole('radio', { name: 'Tomorrow' });
  expect(screen.getByText("New York City's electricity use right now")).toBeOnTheScreen();
  await measure();
  const now = Number(slider().props['aria-valuenow'] ?? slider().props.accessibilityValue.now);
  expect(Math.abs(now - (Date.now() / 1000 - LIVE.days[0].hours[0].start) / 3600 + 0.5)).toBeLessThanOrEqual(0.6);
  expect(slider()).toHaveAccessibleName("Gridcast's forecast: hour of the day");
  expect(screen.getByText("Gridcast's forecast, made yesterday. It isn't a measurement.")).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'When was this forecast made?' }));
  expect(screen.getByText(/^Made on Sunday at 9:30 AM, before the day began\./)).toBeOnTheScreen();
  expect(screen.queryByText(/estimate/i)).toBeNull();
  expect(screen.queryByRole('button', { name: 'Back to now' })).toBeNull();
  await fireEvent.press(screen.getByRole('radio', { name: 'Tomorrow' }));
  expect(screen.getByText("New York City's electricity use tomorrow")).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'Back to now' }));
  expect(screen.getByText("New York City's electricity use right now")).toBeOnTheScreen();
});

test('without a forecast for today, the main page shows a rough estimate and calls it nothing else', async () => {
  const [today, tomorrow] = LIVE.days;
  ANSWERS['/api/live'] = { days: [{ ...today, made: null }, tomorrow], next: null, rough: 'How it is estimated.', until: 'Day -1' };
  await render(<Live/>);
  await screen.findByRole('radio', { name: 'Tomorrow' });
  await measure();
  expect(slider()).toHaveAccessibleName('Rough estimate: hour of the day');
  expect(screen.getByText("There's no forecast from Gridcast for today. This is a rough estimate from public data.")).toBeOnTheScreen();
  expect(screen.getByText(/^How it is estimated\. It rests on/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'All hours as a table' }));
  expect(screen.getByLabelText('Day 0: rough estimate, in megawatts')).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('radio', { name: 'Tomorrow' }));
  expect(slider()).toHaveAccessibleName("Gridcast's forecast: hour of the day");
  expect(screen.getByText("Gridcast's forecast, made today.")).toBeOnTheScreen();
  expect(screen.getByLabelText("Day 1: Gridcast's forecast, in megawatts")).toBeOnTheScreen();
  ANSWERS['/api/live'] = LIVE;
});

test('as long as tomorrow has no forecast, the main page says when it comes', async () => {
  ANSWERS['/api/live'] = { ...LIVE, days: LIVE.days.slice(0, 1), next: "Tomorrow's forecast is late." };
  await render(<Live/>);
  await screen.findByText("Tomorrow's forecast is late.");
  expect(screen.queryByRole('radio')).toBeNull();
  ANSWERS['/api/live'] = LIVE;
});

test('the main page says what Gridcast is for, and that it has not happened yet', async () => {
  await render(<Live/>);
  await screen.findByRole('radio', { name: 'Tomorrow' });
  const order = ['What is Gridcast?', 'What it improves', 'How far off is Gridcast?', 'What better forecasts could do', 'For all of New York City', 'For you', 'What electricity costs at home'];
  expect(screen.getAllByRole('heading').map((each) => each.props.children).filter((name) => order.includes(name))).toEqual(order);
  expect(screen.getByText(/on average 8% smaller than the grid operator's and 4% smaller than a simple rule's\. There was no clear difference in summer/)).toBeOnTheScreen();
  expect(screen.getByText(/the yellow band held the real number 75% of the time, not 90%\./)).toBeOnTheScreen();
  expect(screen.getByText(/the operator doesn't use Gridcast/)).toBeOnTheScreen();
});

test('the months show both misses, also where Gridcast was no better', async () => {
  await render(<Live/>);
  await screen.findByText('Average miss in each month of 2026');
  expect(screen.getByText(/a forecast on the red line would be exactly right\. Gridcast was no better in June and July\.$/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'All months as a table' }));
  const table = within(screen.getByLabelText('Average miss in each month of 2026, in megawatts. Lower is better'));
  for (const text of ['July', '233', '231', 'September', '128', '156']) expect(table.getByText(text)).toBeOnTheScreen();
});

test('the main page says what appliances cost, also while the live numbers are missing', async () => {
  const [heater] = ANSWERS['/api/year'].home.rows;
  online = false;
  await render(<Live/>);
  await screen.findByText(/This didn't load/);
  expect(screen.queryByRole('slider')).toBeNull();
  expect(screen.getByText('What electricity costs at home')).toBeOnTheScreen();
  expect(screen.getByText(heater.name)).toBeOnTheScreen();
  expect(screen.getByText(heater.day)).toBeOnTheScreen();
  online = true;
  await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
  await screen.findByRole('radio', { name: 'Tomorrow' });
});

test('the year has a day for each month and weather, and keeps the wish while the months change', async () => {
  const today = inJuly();
  await render(<HowItWorks/>);
  await screen.findByText(/ with what it learned from past days, here \d+ normal July weekdays\.$/);
  today.mockRestore();
  await measure();
  const hours = screen.getByRole('slider', { name: 'Real averages: hour of the day' }), months = screen.getByRole('slider', { name: 'Month' });
  const { kinds: [normal, hot] } = ANSWERS['/api/year'].months[6];
  await fireEvent.press(screen.getByRole('radio', { name: 'Hot' }));
  expect(screen.getByText(/, here \d+ hot July weekdays/)).toBeOnTheScreen();
  expect(screen.getByText(hot.note)).toBeOnTheScreen();
  expect(hours).toHaveAccessibilityValue({ text: new RegExp(`normal day ${(Math.round(normal.q50[17] / 10) * 10).toLocaleString('en-US')}$`) });
  expect(screen.getByRole('radio', { name: 'Snowy' })).toBeDisabled();
  const change = (actionName: string) => fireEvent(months, 'accessibilityAction', { nativeEvent: { actionName } });
  for (let n = 0; n < 5; n += 1) await change('increment');
  expect(screen.getByText(/, here \d+ normal December weekdays/)).toBeOnTheScreen(); // no December day is hot
  expect(screen.getByRole('radio', { name: 'Hot' })).toBeDisabled();
  for (let n = 0; n < 4; n += 1) await change('decrement');
  expect(screen.getByText(/, here \d+ hot August weekdays/)).toBeOnTheScreen();
  await step();
  const at = hours.props['aria-valuenow'] ?? hours.props.accessibilityValue.now;
  await fireEvent.press(screen.getByRole('radio', { name: 'Example forecast' })); // the other kind of day keeps the hour
  expect(slider()).toHaveAccessibleName('Made-up numbers: hour of the day');
  expect(slider()).toHaveAccessibilityValue({ now: at });
  await fireEvent.press(screen.getByRole('radio', { name: 'Real past days' }));
  expect(screen.getByText(/, here \d+ hot August weekdays/)).toBeOnTheScreen();
});

test('nothing moves until asked to where the device asks for less movement', async () => {
  await render(<Live/>);
  await screen.findByRole('radio', { name: 'Tomorrow' });
  await measure();
  await fireEvent.press(await screen.findByRole('button', { name: 'Let the street move' }));
  expect(screen.getByRole('button', { name: 'Pause the street' })).toBeOnTheScreen();
});

test("the app's own example day has the outcomes that the web page's rule draws, not chosen ones", () => {
  const rule = pathToFileURL(path.join(__dirname, '..', '..', '..', 'demo', 'outcomes.mjs')).href;
  const file = path.join(__dirname, '..', '..', 'api', 'examples', '2026-01-14.json');
  const day = JSON.parse(readFileSync(file, 'utf8'));
  const drawn = execFileSync(process.execPath, ['--input-type=module', '-e', `
    import { readFileSync } from 'node:fs';
    import { outcomes } from ${JSON.stringify(rule)};
    console.log(JSON.stringify(outcomes(JSON.parse(readFileSync(${JSON.stringify(file)}, 'utf8')))));`], { encoding: 'utf8' });
  expect(day.hours.map((hour: { outcome: number }) => hour.outcome)).toEqual(JSON.parse(drawn));
});

test('the last page says who is not involved', async () => {
  await render(<About/>);
  expect(screen.getByRole('link', { name: 'ayush.sarkar@nyu.edu' })).toBeOnTheScreen();
  expect(screen.getByText(/NYISO, the grid operator, has no part in Gridcast/)).toBeOnTheScreen();
});

test('the road shows the misses by kind of hour, also where Gridcast does not help', async () => {
  await render(<HowItWorks/>);
  await screen.findByText(/^Average miss by kind of hour/);
  expect(screen.getAllByText('No clear difference')).toHaveLength(2);
});

test('the scores of 2027 show each day, also one without a score, and say that nothing is decided', async () => {
  const day = (n: number, rest: object) => ({ day: `2027-01-0${n}`, title: `Day, Jan ${n}`, counts: true, gridcast: null, operator: null, simple_rule: null, ...rest });
  const first = ANSWERS['/api/daily'];
  ANSWERS['/api/daily'] = { // made-up
    words: 'This covers one day so far. It decides nothing.', so_far: { gridcast: 80, operator: 95, simple_rule: 88, days: 1 },
    days: [day(1, { gridcast: 80, operator: 95, simple_rule: 88 }), day(2, { counts: false, why: 'not on GitHub before the day began' }), day(3, { why: 'only 4 usable hours' })],
  };
  await render(<Live/>);
  await screen.findByText(/decides nothing/);
  expect(screen.getByText(/^Average miss so far, in megawatts\. Lower is better\.$/)).toBeOnTheScreen();
  expect(screen.getByText('× marks a day without a score.')).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'All days as a table' }));
  expect(screen.getAllByText('Not counted')).toHaveLength(3);
  expect(screen.getAllByText('No score')).toHaveLength(3);
  expect(screen.getByText("Day, Jan 2 doesn't count: not on GitHub before the day began.")).toBeOnTheScreen();
  ANSWERS['/api/daily'] = first;
});

test('the record shows the newest entries', async () => {
  await render(<Record/>);
  await screen.findByText(/days saved/);
  expect(screen.getAllByText(ANSWERS['/api/record'].newest[0].title).length).toBeGreaterThan(0);
  expect(screen.getByText(/changing one means changing all later ones/)).toBeOnTheScreen();
});

test('the record shows public forecasts', async () => {
  const first = ANSWERS['/api/record'];
  const hours = Array.from({ length: 24 }, () => [4900, 5000, 5100]);
  ANSWERS['/api/record'] = { ...first, newest: first.newest.map((entry: object, i: number) => ({ ...entry, public: i ? null : { when: 'Jan 1, 9:40 AM', in_time: true, file: 'a', hours, peak: 'Peak 5,000 MW, 5 PM' } })) };
  await render(<Record/>);
  await screen.findByText('Public Jan 1, 9:40 AM');
  expect(screen.getByText('Peak 5,000 MW, 5 PM')).toBeOnTheScreen();
  expect(screen.getAllByText('Not public yet')).toHaveLength(first.newest.length - 1);
  ANSWERS['/api/record'] = first;
});

test('the record compares the three forecasts in the test on 2026, and in 2027 once there are scores', async () => {
  const first = ANSWERS['/api/daily'], { groups } = ANSWERS['/api/scores'], figures = (table: ReturnType<typeof screen.getByLabelText>) => within(table).getAllByRole('cell').map(({ children }) => children.join(''));
  const tested = groups.flatMap((group: { gridcast_mw: number; simple_mw: number; operator_mw: number }) => [group.gridcast_mw, group.simple_mw, group.operator_mw].map(String));
  const view = await render(<Record/>);
  await screen.findByText('How the forecasts compare in 2026');
  expect(screen.getByText(/^This isn't a score of the forecasts saved above\./)).toBeOnTheScreen();
  expect(figures(screen.getByLabelText('Average miss from January to November 2026, in megawatts. Lower is better'))).toEqual(tested);
  expect(screen.queryByText('2027 so far')).toBeNull();
  await view.unmount();
  ANSWERS['/api/daily'] = { words: 'This covers two days so far. It decides nothing.', so_far: { gridcast: 80, operator: 95, simple_rule: 88, days: 2 }, days: [] }; // made-up
  await render(<Record/>);
  await screen.findByText('2027 so far');
  expect(screen.getByText(/decides nothing/)).toBeOnTheScreen();
  expect(figures(screen.getByLabelText('Average miss so far in 2027, in megawatts. Lower is better'))).toEqual(['80', '88', '95']);
  expect(figures(screen.getByLabelText('Average miss from January to November 2026, in megawatts. Lower is better'))).toEqual(tested);
  ANSWERS['/api/daily'] = first;
});

test('the check on the website finds a changed file and a changed list', async () => {
  Object.defineProperty(global, 'crypto', { configurable: true, value: webcrypto });
  const code = (text: string) => createHash('sha256').update(text).digest('hex');
  const list = (rows: object[]) => { // made up, and fits together
    let before: string | null = null;
    return rows.map((row) => { const line: string = JSON.stringify({ ...row, previous_line_sha256: before }); before = code(line); return `${line}\n`; }).join('');
  };
  const days = ['2027-01-01', '2027-01-02'], shown = days.map((day) => ({ day, public: { file: `days/${day}.10.json` } })) as unknown as Entry[];
  const files: Record<string, string> = {
    'public-forecast/days/2027-01-01.10.json': 'one', 'public-forecast/days/2027-01-02.10.json': 'two',
    'main/forecasts/ledger.jsonl': list(days.map((day) => ({ day, forecast_sha256: code(day) }))),
    'public-forecast/ledger.jsonl': list(days.map((day, i) => ({ day, file: `days/${day}.10.json`, file_sha256: code(['one', 'two'][i]), record_sha256: code(day) }))),
  };
  global.fetch = jest.fn(async (url: string) => ({ ok: true, arrayBuffer: async () => new TextEncoder().encode(files[url.split('/gridcast/')[1]]) })) as unknown as typeof fetch;
  const good = await check(shown);
  expect(good.answer).toBe('All 2 files match the list, and the list fits together.');
  expect(good.checked['2027-01-02']).toEqual({ good: true, code: code('two') });
  files['public-forecast/days/2027-01-02.10.json'] = 'too';
  const bad = await check(shown);
  expect(bad.answer).toBe("1 of 2 files doesn't match the list.");
  expect([bad.checked['2027-01-01'].good, bad.checked['2027-01-02'].good]).toEqual([true, false]);
  files['public-forecast/ledger.jsonl'] = files['public-forecast/ledger.jsonl'].replace('2027-01-01', '2027-01-03');
  expect((await check(shown)).answer).toBe("Entry 2 of the list doesn't fit the one before it.");
});

test('without a connection the scores show, and the record says so and tries again', async () => {
  online = false;
  const { unmount } = await render(<Live/>);
  expect(screen.getByText(/on average 8% smaller than the grid operator's and 4% smaller than a simple rule's\. There was no clear difference in summer/)).toBeOnTheScreen();
  await unmount();
  await render(<Record/>);
  await screen.findByText(/This didn't load/);
  online = true;
  await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
  await waitFor(() => expect(screen.getByText(/days saved/)).toBeOnTheScreen());
});
