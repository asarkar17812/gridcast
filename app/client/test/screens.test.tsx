// The screens as a phone would draw them, fed with the service's real answers: npm test
import { fireEvent, render, screen, within, waitFor } from '@testing-library/react-native';
import { AccessibilityInfo, Dimensions } from 'react-native';
import { execFileSync } from 'node:child_process';
import { createHash, webcrypto } from 'node:crypto';
import path from 'node:path';

import type { Letter, Line } from '../src/api';
import About from '../src/app/about';
import HowItWorks from '../src/app/how-it-works';
import Live from '../src/app/index';
import Record from '../src/app/record';
import { check } from '../src/check';
import { last } from '../src/street/moment';

/** The service's answers today, and those from the day on which another model makes the forecasts. */
const [ANSWERS, AFTER] = JSON.parse(execFileSync(process.platform === 'win32' ? 'python' : 'python3',
  ['-c', [
    'import json, local, service',
    'local.read_days = local.read_city = local.read_others = lambda: b""', 'local.read_draft = lambda name: b""', 'def answers(own):', '    local.read_own = lambda file: own', // tests ask no other service
    '    return {path: answer() for path, answer in local.ROUTES.items() if path != "/api/live"}',
    'print(json.dumps([answers(b""), answers(json.dumps({service.OFFICIAL: {}}).encode())]))'].join('\n')],
  { cwd: path.join(__dirname, '..', '..', 'api'), encoding: 'utf8' }));

/** An answer of the live page, of the same shape as the service's: today's numbers climb by the hour, tomorrow's too. */
const LIVE = (() => {
  const first = new Date();
  first.setHours(0, 0, 0, 0);
  const day = (n: number) => ({
    date: `day ${n}`, title: `Day ${n}`, weekday: 'Monday', month: 1, hot: false, sunrise: 7, sunset: 17, peak: 23, made: 'Sunday at 9:30 AM', busy: null, backup: null,
    hours: Array.from({ length: 24 }, (_, clock) => ({
      name: `${clock % 12 || 12} ${clock < 12 ? 'AM' : 'PM'}`, clock, start: first.getTime() / 1000 + (24 * n + clock) * 3600,
      q05: 4600 + 10 * clock, q25: 4900 + 10 * clock, q50: 5000 + 10 * clock, q75: 5100 + 10 * clock, q95: 5400 + 10 * clock, degrees: 40, sky: 'clouds', words: 'Cloudy',
    })),
  });
  return { days: [day(0), day(1)], official: false, next: null, rough: null, until: null };
})();
ANSWERS['/api/live'] = LIVE;
const FIRST = { ...ANSWERS };
beforeEach(() => { Object.assign(ANSWERS, FIRST); }); // whatever a test before has put there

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
/** The numbers of a comparison, row by row. */
const figures = (table: string) => within(screen.getByLabelText(table)).getAllByRole('cell').map(({ children }) => children.join(''));
const inTurn = ({ gridcast, simple_rule, operator }: { gridcast: number; simple_rule: number; operator: number }) => [gridcast, simple_rule, operator].map(String);
const step = () => fireEvent(slider(), 'accessibilityAction', { nativeEvent: { actionName: 'increment' } });
beforeEach(() => { jest.spyOn(AccessibilityInfo, 'isReduceMotionEnabled').mockResolvedValue(true); }); // nothing glides, so nothing has to be waited for
beforeEach(() => { Dimensions.set({ window: { width: 390, height: 844, scale: 3, fontScale: 1 } }); });

let mockPath = '/'; // where the reader is
jest.mock('expo-router', () => ({ ...jest.requireActual('expo-router'), usePathname: () => mockPath }));
beforeEach(() => { mockPath = '/'; });

/** How it works opens at the reader's month and hour, so a test says which: here one in July, at 5 PM. */
const TEST = (day: string) => `A test forecast of the city's electricity use on ${day}, 2026, made afterward.`;
function inJuly() {
  mockPath = '/how-it-works';
  last.clock = undefined;
  return jest.spyOn(Date.prototype, 'toLocaleString').mockReturnValue('7/15, 17');
}

test('a real day can be read hour by hour, compared with what happened, and scored beside the two others', async () => {
  const today = inJuly();
  await render(<HowItWorks/>);
  await screen.findByRole('radio', { name: 'Hot' });
  today.mockRestore();
  await measure();
  await fireEvent.press(screen.getByRole('radio', { name: 'Hot' }));
  expect(screen.getByText(TEST('Wednesday, July 1'))).toBeOnTheScreen();
  expect(screen.getByText('Forecast for 5 PM, July 1', { includeHiddenElements: true })).toBeOnTheScreen(); // the hour stays when the day changes
  expect(screen.getByText(/ This forecast was made in December 2026, after the day was over/)).toBeOnTheScreen();

  expect(slider()).toHaveAccessibleName('Forecast for July 1: hour of the day');
  await fireEvent(slider(), 'accessibilityAction', { nativeEvent: { actionName: 'decrement' } });
  expect(slider()).toHaveAccessibilityValue({ text: '4 PM: forecast about 10,380 megawatts, likely 9,790 to 11,040' });
  expect(screen.queryByText(/The yellow band held/)).toBeNull();
  await fireEvent.press(screen.getByRole('button', { name: 'Show what the city used' }));
  expect(await screen.findByText('The yellow band held 21 of 24 hours, and the other 3 are circled. It aims for about 22. The biggest miss was 750 MW, at 4 PM.')).toBeOnTheScreen();
  expect(slider()).toHaveAccessibilityValue({ text: '4 PM: forecast about 10,380 megawatts, likely 9,790 to 11,040, the city used 9,630, outside the band' });

  const { hot } = ANSWERS['/api/real'].kinds, day = ANSWERS['/api/real'].months[6].days.find(({ kind }: { kind: string }) => kind === 'hot');
  expect(figures('Average miss on hot days, in megawatts. Lower is better')).toEqual([day.score, hot.miss].flatMap(inTurn));
  expect(screen.getByText(/One day says little, and even over 12 hot days the difference could be luck\./)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'All hours as a table' }));
  expect(screen.getByRole('button', { name: 'Hide the table' })).toBeExpanded();
  expect(within(screen.getByLabelText('Wednesday, July 1, 2026, in megawatts')).getByText('9,631')).toBeOnTheScreen();
});

test('a day on which another forecast was closer says so', async () => {
  const today = inJuly();
  await render(<HowItWorks/>);
  await screen.findByText(TEST('Tuesday, July 28'));
  today.mockRestore();
  expect(screen.getByText(/^On this day, the grid operator was closer than Gridcast\./)).toBeOnTheScreen();
});

test('the page about how it works says what it needs and where it falls short', async () => {
  await render(<HowItWorks/>);
  await screen.findByText('Where it falls short');
  expect(screen.getByLabelText('One day of Gridcast')).toBeOnTheScreen();
  for (const limit of ['Hot days', 'Thunderstorms', 'A later start']) expect(screen.getByText(limit)).toBeOnTheScreen();
  expect(screen.getByText(/Against the simple rule, made at the same time, its misses were only 4% smaller\./)).toBeOnTheScreen();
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
  expect(slider()).toHaveAccessibleName("Gridcast's forecast for today: hour of the day");
  expect(screen.getByText("Gridcast's forecast, made yesterday. It isn't a measurement.")).toBeOnTheScreen();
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
  expect(slider()).toHaveAccessibleName('Rough estimate for today: hour of the day');
  expect(screen.getByText("There's no forecast from Gridcast for today. This is a rough estimate from public data.")).toBeOnTheScreen();
  expect(screen.getByText(/^Today's rough estimate averages the last three Mondays and adjusts for temperature\..* which run to Day -1\. How it is estimated\.$/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'All hours as a table' }));
  expect(screen.getByLabelText('Day 0: rough estimate, in megawatts')).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('radio', { name: 'Tomorrow' }));
  expect(slider()).toHaveAccessibleName("Gridcast's forecast for tomorrow: hour of the day");
  expect(screen.getByText("Gridcast's forecast, made today.")).toBeOnTheScreen();
  expect(screen.getByLabelText("Day 1: Gridcast's forecast, in megawatts")).toBeOnTheScreen();
  ANSWERS['/api/live'] = LIVE;
});

test('a page left open past its last day gets the new days, or says that they did not load', async () => {
  const past = { ...LIVE, days: LIVE.days.map((day) => ({ ...day, hours: day.hours.map((hour) => ({ ...hour, start: hour.start - 3 * 86400 })) })) };
  let times = 0;
  Object.defineProperty(ANSWERS, '/api/live', { configurable: true, enumerable: true, get: () => (times++ ? LIVE : past) });
  const { unmount } = await render(<Live/>);
  await screen.findByRole('radio', { name: 'Tomorrow' });
  expect(times).toBe(2); // it asked again by itself
  await unmount();
  Object.defineProperty(ANSWERS, '/api/live', { configurable: true, enumerable: true, writable: true, value: past });
  await render(<Live/>);
  await screen.findByText(/This didn't load/);
  expect(screen.getByRole('button', { name: 'Try again' })).toBeOnTheScreen();
});

test('a reader whose clock is a day off still sees the hour of New York', async () => {
  const now = Date.now();
  ANSWERS['/api/live'] = { ...LIVE, now: now / 1000 };
  const wrong = jest.spyOn(Date, 'now').mockReturnValue(now + 26 * 3600000);
  await render(<Live/>);
  await screen.findByRole('radio', { name: 'Tomorrow' });
  await measure();
  const at = Number(slider().props['aria-valuenow'] ?? slider().props.accessibilityValue.now);
  expect(Math.abs(at - (now / 1000 - LIVE.days[0].hours[0].start) / 3600 + 0.5)).toBeLessThanOrEqual(0.6);
  wrong.mockRestore();
});

test('an answer from days ago, which the browser brings back with its page, is not taken for today', async () => {
  const days = LIVE.days.map((day) => ({ ...day, hours: day.hours.map((hour) => ({ ...hour, start: hour.start - 2 * 86400, q50: 1000 })) })), now = Date.now() / 1000;
  const usual = global.fetch as jest.Mock;
  global.fetch = jest.fn((url: string, options?: RequestInit) => (new URL(url).pathname === '/api/live'
    ? Promise.resolve({ ok: true, json: async () => (options?.cache === 'no-cache' ? { ...LIVE, now } : { ...LIVE, days, now: now - 2 * 86400 }) }) : usual(url))) as unknown as typeof fetch;
  await render(<Live/>);
  await screen.findByRole('radio', { name: 'Tomorrow' });
  await measure();
  expect(slider().props.accessibilityValue?.text ?? slider().props['aria-valuetext']).toMatch(/about 5,\d+ megawatts/);
});

test('an hour without weather is shown without it', async () => {
  ANSWERS['/api/live'] = { ...LIVE, days: LIVE.days.map((day) => ({ ...day, hours: day.hours.map((hour) => ({ ...hour, degrees: null, sky: 'clear', words: '' })) })) };
  await render(<Live/>);
  await screen.findByRole('radio', { name: 'Tomorrow' });
  await measure();
  await fireEvent.press(screen.getByRole('button', { name: 'All hours as a table' }));
  expect(screen.getAllByText('Not known')).toHaveLength(24);
  expect(screen.queryByText(/null|undefined|NaN/)).toBeNull();
});

test('no page speaks of a backup or a replay before there is one', async () => {
  for (const Page of [Live, HowItWorks, Record, About]) {
    const { unmount } = await render(<Page/>);
    await waitFor(() => expect(screen.getAllByRole('heading').length).toBeGreaterThan(0));
    expect(screen.queryAllByText(/backup model|now the backup|Gridcast's backup|forecast afterward/i)).toEqual([]);
    await unmount();
  }
});

test('once another model makes the forecasts, the numbers of 2026 are its own, and each page says that they were made afterward', async () => {
  const words = "This forecast is from Gridcast's backup model. The main model's usually comes before 11\u00a0AM and replaces it.";
  Object.assign(ANSWERS, AFTER, { '/api/live': { ...LIVE, official: true, days: [LIVE.days[0], { ...LIVE.days[1], backup: words, busy: 77, busy_days: 14 }] } });
  ANSWERS['/api/method'] = { ...AFTER['/api/method'], backup: { days: 12, stood_in: 2, backup: 84, gridcast: 78, simple_rule: 80, operator: 82 } };
  const live = await render(<Live/>);
  await fireEvent.press(await screen.findByRole('radio', { name: 'Tomorrow' }));
  expect(screen.getByText(words)).toBeOnTheScreen();
  expect(screen.getByText(/In forecasts for 2026, made afterward, the yellow band held the real number only 77% of the time on the 14 days/)).toBeOnTheScreen();
  await screen.findByText(/^Gridcast's forecasts for January to November 2026 were made afterward\. Their average miss was 15% smaller than a simple rule's and 18% smaller than the grid operator's\./);
  expect(screen.getByText('Forecasts for 2026, made afterward')).toBeOnTheScreen();
  expect(screen.getByText('The days of 2026 also helped to choose how Gridcast works, so expect it to do less well on new days.')).toBeOnTheScreen();
  expect(screen.getByText(/^Gridcast's backup is an earlier model .* missed by 119.megawatts on average, 4% less than the simple rule\. .* only have the author's word for that\.$/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('radio', { name: 'Today' }));
  expect(screen.getByText("Gridcast's forecast, made yesterday. It isn't a measurement.")).toBeOnTheScreen();
  await live.unmount();
  for (const [Page, said] of [[HowItWorks, /^A forecast of the city's electricity use on .*, made afterward\.$/], [HowItWorks, /The same days helped to choose how Gridcast works, so expect it to do less well on new days\.$/],
    [HowItWorks, /^Its forecasts for 2026 were made afterward, and the same days helped to choose how it works\./], [HowItWorks, /^When a thunderstorm breaks the heat, the city uses less than the forecast expects\./], [HowItWorks, /If it doesn't come in time, an earlier model steps in as the backup\.$/], [HowItWorks, /averages three forecasts made in different ways\./],
    [About, /^It's too early to say\. .* made afterward\. On average they missed by 15% less than a simple rule: the operator's forecast, corrected for its recent misses\. In the busiest hours there was no clear difference\./]] as const) {
    if (Page === HowItWorks) inJuly();
    const { unmount } = await render(<Page/>);
    await waitFor(() => expect(screen.getAllByText(said).length).toBeGreaterThan(0));
    await unmount();
    jest.restoreAllMocks();
    jest.spyOn(AccessibilityInfo, 'isReduceMotionEnabled').mockResolvedValue(true);
  }
  await render(<HowItWorks/>);
  await fireEvent.press(await screen.findByRole('button', { name: 'Show the technical details' }));
  expect(await screen.findByText(/^On 684 days .* 101 MW for Gridcast, 111 MW for its backup model and 116 MW for the simple rule\..* expect a smaller difference on new days\./)).toBeOnTheScreen();
  expect(screen.getByText(/On the 334 days from January to November 2026, the average miss was 106 MW for Gridcast, 119 MW for its backup model and 125 MW for the simple rule\./)).toBeOnTheScreen();
  expect(screen.getByText('14.8% (10.8\u00a0to\u00a019.4)')).toBeOnTheScreen();
  for (const name of ['Pretrained', 'The backup model', 'Boosted trees']) expect(screen.getByText(name)).toBeOnTheScreen();
  for (const whose of ["Gridcast's", "the backup model's"]) expect(screen.getByText(`How much smaller ${whose} average miss was than the simple rule's, 2026`)).toBeOnTheScreen();
  expect(screen.getByText(/^12 days are scored\. .* On 2 of these days the main model had no usable forecast in time, so the backup's was scored as Gridcast's\. The score is unfinished\.$/)).toBeOnTheScreen();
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
  const order = ['What is Gridcast?', 'How far off is Gridcast?', 'What better forecasts could do', 'For all of New York City', 'For you', 'What electricity costs at home'];
  expect(screen.getAllByRole('heading').map((each) => each.props.children).filter((name) => order.includes(name))).toEqual(order);
  expect(screen.getByText(/average miss was 8% smaller than the grid operator's and 4% smaller than a simple rule's\. There was no clear difference in summer/)).toBeOnTheScreen();
  expect(screen.getByText(/the yellow band held the real number 75% of the time\. It aims for 90%\./)).toBeOnTheScreen();
  expect(screen.getByText(/the operator doesn't use Gridcast/)).toBeOnTheScreen();
  expect(screen.getByText(/^Not an official forecast\. The grid operator has no part in Gridcast and doesn't use it\./)).toBeOnTheScreen();
});

test('the months show all three misses, also where Gridcast was no better', async () => {
  await render(<Live/>);
  await screen.findByText('Average miss in each month of 2026');
  expect(screen.getByText(/The grid operator was closest in July, and Gridcast in the other ten months/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'All months as a table' }));
  const table = within(screen.getByLabelText('Average miss in each month of 2026, in megawatts. Lower is better'));
  for (const text of ['July', '233', '235', '224']) expect(table.getByText(text)).toBeOnTheScreen();
});

test('the main page says what appliances cost, also while the live numbers are missing', async () => {
  const [heater] = ANSWERS['/api/year'].home.rows;
  online = false;
  await render(<Live/>);
  expect((await screen.findAllByText(/This didn't load/)).length).toBeGreaterThan(0);
  expect(screen.queryByRole('slider')).toBeNull();
  expect(screen.getByText('What electricity costs at home')).toBeOnTheScreen();
  expect(screen.getByText(heater.name)).toBeOnTheScreen();
  expect(screen.getByText(heater.day)).toBeOnTheScreen();
  online = true;
  await fireEvent.press(screen.getAllByRole('button', { name: 'Try again' })[0]);
  await screen.findByRole('radio', { name: 'Tomorrow' });
  await waitFor(() => expect(screen.queryByText(/This didn't load/)).toBeNull()); // one button brings back all
});

test('a month without such a day leads to the nearest one that had it, and says so', async () => {
  const today = inJuly();
  await render(<HowItWorks/>);
  await screen.findByText(TEST('Tuesday, July 28'));
  today.mockRestore();
  await measure();
  await fireEvent.press(screen.getByRole('radio', { name: 'Snowy' }));
  expect(screen.getByText(/^July has no snowy day here, so this is \w+\.( |$)/)).toBeOnTheScreen();
  expect(screen.getByRole('radio', { name: 'Snowy' })).toBeChecked();
  expect(screen.getByText(/^High \d+°F, snow [\d.]+ in\. /)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('radio', { name: 'Hot' }));
  expect(screen.getByText(/^High 9\d°F/)).toBeOnTheScreen();
});

test('the strip of months is a slider that keeps the hour', async () => {
  const today = inJuly();
  await render(<HowItWorks/>);
  await screen.findByText(TEST('Tuesday, July 28'));
  today.mockRestore();
  await measure();
  const month = () => screen.getByRole('slider', { name: 'Month' }), at = slider().props['aria-valuenow'] ?? slider().props.accessibilityValue.now;
  expect(month()).toHaveAccessibilityValue({ text: 'July' });
  await fireEvent(month(), 'accessibilityAction', { nativeEvent: { actionName: 'increment' } });
  expect(month()).toHaveAccessibilityValue({ text: 'August' });
  expect(screen.getByText(/ August \d+, 2026, made afterward/)).toBeOnTheScreen();
  expect(slider()).toHaveAccessibilityValue({ now: at });
});

test('the averages of past days keep the month, the weather and the hour of the forecast', async () => {
  const today = inJuly();
  await render(<HowItWorks/>);
  await screen.findByText(TEST('Tuesday, July 28'));
  today.mockRestore();
  await measure();
  await fireEvent.press(screen.getByRole('radio', { name: 'Hot' }));
  await step();
  const at = slider().props['aria-valuenow'] ?? slider().props.accessibilityValue.now;
  await fireEvent.press(screen.getByRole('button', { name: 'Show the average of past days instead' }));
  const { kinds: [normal, hot] } = ANSWERS['/api/year'].months[6];
  expect(slider()).toHaveAccessibleName('Average of past days: hour of the day');
  expect(slider()).toHaveAccessibilityValue({ now: at, text: new RegExp(`normal day ${(Math.round(normal.q50[at] / 10) * 10).toLocaleString('en-US')}$`) });
  expect(screen.getByText(hot.lead)).toBeOnTheScreen();
  expect(screen.getByText(/^An average of past days isn't a forecast\./)).toBeOnTheScreen();
  expect(screen.queryByRole('button', { name: 'Show what the city used' })).toBeNull();
  await fireEvent.press(screen.getByRole('button', { name: "Back to Gridcast's forecast" }));
  expect(screen.getByText(TEST('Wednesday, July 1'))).toBeOnTheScreen();
  expect(slider()).toHaveAccessibilityValue({ now: at });
});

test('the two ends of the likely range stay on one line', async () => {
  await render(<Live/>);
  await screen.findByRole('radio', { name: 'Tomorrow' });
  await measure();
  expect(screen.getByText(/^Likely\s[\d,]+\u00a0to\u00a0[\d,]+$/, { includeHiddenElements: true, normalizer: String })).toBeOnTheScreen();
});

test('nothing moves until asked to where the device asks for less movement', async () => {
  await render(<Live/>);
  await screen.findByRole('radio', { name: 'Tomorrow' });
  await measure();
  await fireEvent.press(await screen.findByRole('button', { name: 'Play the street animation' }));
  expect(screen.getByRole('button', { name: 'Pause the street animation' })).toBeOnTheScreen();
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

test('the scores of 2027 show each day, also one without a score, and get no average before there are ten', async () => {
  const day = (n: number, rest: object) => ({ day: `2027-01-0${n}`, title: `Day, Jan ${n}`, counts: true, gridcast: null, operator: null, simple_rule: null, ...rest });
  const first = ANSWERS['/api/daily'];
  ANSWERS['/api/daily'] = { // made-up
    words: 'This covers one day so far. It decides nothing.', so_far: null,
    days: [day(1, { gridcast: 80, operator: 95, simple_rule: 88 }), day(2, { counts: false, why: 'not on GitHub before the day began' }), day(3, { why: 'only 4 usable hours' })],
  };
  await render(<Live/>);
  await screen.findByText(/decides nothing/);
  expect(screen.getByText(/^Average miss on each day, in megawatts\. Lower is better\.$/)).toBeOnTheScreen();
  expect(screen.getByText('An average needs 10 scored days. × marks a day without a score.')).toBeOnTheScreen();
  expect(screen.queryByText('80')).toBeNull(); // the chart has names, but no figures
  await fireEvent.press(screen.getByRole('button', { name: 'All days as a table' }));
  expect(screen.getAllByText('Not counted')).toHaveLength(3);
  expect(screen.getAllByText('No score')).toHaveLength(3);
  expect(screen.getByText("Day, Jan 2 doesn't count: not on GitHub before the day began.")).toBeOnTheScreen();
  ANSWERS['/api/daily'] = first;
});

test('the record opens on the newest week, and says what was saved in advance', async () => {
  await render(<Record/>);
  await screen.findByText(/forecasts? (was|were) saved in advance/);
  const { newest } = ANSWERS['/api/record'], pile = within(screen.getByLabelText('Saved forecasts, newest first'));
  for (const { title } of newest) expect(pile.getByText(title)).toBeOnTheScreen();
  expect(screen.getByRole('radio', { name: 'Week' })).toBeChecked();
  expect(pile.getAllByText(/ Not public yet\.$/)).toHaveLength(newest.length); // the tests know no public file
  await fireEvent.press(screen.getByRole('button', { name: /^How the check works/ }));
  expect(screen.getByText(/changing one means changing all later ones/)).toBeOnTheScreen();
});

test('a letter shows the public forecast, how far off it was, and what the city used', async () => {
  const first = ANSWERS['/api/record'], band = Array.from({ length: 24 }, () => [4900, 5000, 5100]);
  const scored = { state: 'scored', why: null, over: true, weather: 'High 41°F', kinds: ['surge'], score: { gridcast: 81, simple_rule: 88, operator: 95 }, band, used: Array(24).fill(5050), trial: null, others: Array.from({ length: 24 }, () => [4950, 4980]), peak: 'Forecast peak: 5,000 MW at 5 PM', public: { when: 'Jan 1, 9:40 AM', in_time: true, file: 'a' } }; // made up
  ANSWERS['/api/record'] = { ...first, newest: first.newest.map((letter: Letter, i: number) => (i ? letter : { ...letter, ...scored })) };
  await render(<Record/>);
  await screen.findByText(/ Public Jan 1, 9:40 AM\.$/);
  for (const text of ['Forecast peak: 5,000\u00a0MW at 5\u00a0PM', '81\u00a0MW off', 'Grid operator, NYISO', 'Simple rule']) expect(screen.getAllByText(text).length).toBeGreaterThan(0);
  expect(screen.getByLabelText('Average miss in megawatts: Gridcast 81, Simple rule 88, Grid operator 95. Lower is better')).toBeOnTheScreen();
  expect(screen.getByText(/^The dashed line is the forecast of NYISO, New York's grid operator, not Gridcast's\.$/)).toBeOnTheScreen();
  expect(within(screen.getByLabelText('Saved forecasts, newest first')).getByLabelText('Sudden surge')).toBeOnTheScreen();
  expect(screen.getByText(/^The red line is what the city used, from the U\.S\. Energy Information Administration\..* can differ\.$/)).toBeOnTheScreen();
  ANSWERS['/api/record'] = first;
});

/** The record with another view open. */
async function opened(view: 'Month' | 'Year') {
  await render(<Record/>);
  await fireEvent.press(await screen.findByRole('radio', { name: view }));
}
const DAYS: Line[] = ANSWERS['/api/days/2026'].days;
const ranked = DAYS.filter(({ score }) => score).sort((a, b) => b.score!.gridcast - a.score!.gridcast || b.day.localeCompare(a.day));
const found = () => screen.getAllByRole('button').map((each) => String(each.props.accessibilityLabel ?? each.props['aria-label'] ?? '')).filter((name) => /^\w{3}, \w{3} \d+\. /.test(name));

test('a year can be searched for its worst days, and as easily for its best', async () => {
  await opened('Year');
  await screen.findByText('334 days of 2026, tested afterward');
  expect(screen.queryByText(/forecasts? (was|were) saved in advance/)).toBeNull(); // what stands above says that these weren't
  await fireEvent.press(screen.getByRole('radio', { name: 'Worst days' }));
  expect(screen.getByText('Worst days of 2026')).toBeOnTheScreen();
  expect(found().map((name) => name.split('.')[0])).toEqual(ranked.slice(0, 7).map(({ title }) => title));
  expect(found()[0]).toMatch(/Gridcast 636 megawatts off, simple rule 623, grid operator 653$/);
  await fireEvent.press(screen.getByRole('button', { name: 'See the best days' }));
  expect(screen.getByText('Best days of 2026')).toBeOnTheScreen();
  expect(found()[0]).toContain(`Gridcast ${ranked.at(-1)!.score!.gridcast} megawatts off`);
  await fireEvent.press(screen.getByRole('button', { name: 'Show 7 more' }));
  expect(found()).toHaveLength(14);
});

test('the days of one kind stand together, with three averages, their number and the rule', async () => {
  await opened('Year');
  await fireEvent.press(await screen.findByRole('radio', { name: 'Stormy' }));
  const { days, miss } = ANSWERS['/api/days/2026'].kinds.stormy, stormy = DAYS.filter(({ kinds }) => kinds.includes('stormy'));
  expect(screen.getByText(`${days} stormy days in 2026`)).toBeOnTheScreen();
  for (const mw of inTurn(miss)) expect(screen.getAllByText(mw).length).toBeGreaterThan(0);
  expect(screen.getByText(/^With so few days, the differences may be luck\. All 334 days: Gridcast 119, simple rule 125, grid operator 130\.$/)).toBeOnTheScreen();
  expect(screen.getByText(/^A stormy day has at least half an inch of rain/)).toBeOnTheScreen();
  expect(found().map((name) => name.split('.')[0])).toEqual([...stormy].reverse().slice(0, 7).map(({ title }) => title)); // newest first
  await fireEvent.press(screen.getByRole('button', { name: 'Show the worst first' }));
  expect(found()[0]).toContain(`Gridcast ${Math.max(...stormy.map(({ score }) => score!.gridcast))} megawatts off`);
  await fireEvent.press(screen.getByRole('button', { name: found()[0] }));
  expect(await screen.findAllByText(`${Math.max(...stormy.map(({ score }) => score!.gridcast))}\u00a0MW off`)).toHaveLength(2); // in its row, and in the letter below it
  expect(screen.getAllByText('Most of 2026 was tested afterward')).toHaveLength(1);
});

test('a month shows each day as a window, and a letter for the chosen one', async () => {
  await opened('Month');
  await screen.findByText('30 days, tested afterward'); // November is the newest month with scores
  for (let n = 0; n < 4; n += 1) await fireEvent.press(screen.getByRole('button', { name: 'Earlier month' }));
  expect(screen.getByText('31 days, tested afterward')).toBeOnTheScreen();
  const house = within(screen.getByLabelText('Days of July 2026'));
  expect(house.getAllByRole('radio')).toHaveLength(31);
  await fireEvent.press(house.getByRole('radio', { name: /^Thu, Jul 16\. Sudden drop\. Gridcast 636 megawatts off/ }));
  expect(await screen.findByText('636\u00a0MW off')).toBeOnTheScreen();
  expect(screen.getByLabelText(/Gridcast 636, Simple rule 623, Grid operator 653/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('radio', { name: 'Worst days' }));
  expect(screen.getByText('The 5 worst days')).toBeOnTheScreen();
  expect(screen.getByText(/Days picked this way can't show which forecast is better\.$/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'All days as a table' }));
  expect(within(screen.getByLabelText('July 2026, every day')).getAllByText(/^\w{3}, Jul \d+$/)).toHaveLength(31);
});

test('the days of 2027 are shown as unfinished, and get no average before there are ten', async () => {
  const first = { record: ANSWERS['/api/record'], days: ANSWERS['/api/days/2027'] };
  const score = { gridcast: 81, simple_rule: 88, operator: 95 }, none = { days: 0, miss: null }; // made up
  const days = [1, 2, 3].map((n) => ({ day: `2027-01-0${n}`, title: `Day, Jan ${n}`, state: 'scored', why: null, weather: null, kinds: [], score: { ...score, gridcast: 80 + n } }));
  ANSWERS['/api/record'] = { ...first.record, last: '2027-01-03', opens: { year: 2027, day: '2027-01-03' } };
  ANSWERS['/api/days/2027'] = { year: 2027, days, all: { days: 3, miss: null }, months: Array.from({ length: 12 }, (_, i) => ({ over: false, ...none, days: i ? 0 : 3 })), kinds: Object.fromEntries(Object.keys(ANSWERS['/api/days/2026'].kinds).map((kind) => [kind, none])) };
  await opened('Year');
  expect(await screen.findByText('3 days scored in 2027 so far')).toBeOnTheScreen();
  expect(screen.getByText('An average needs 10 scored days.')).toBeOnTheScreen();
  expect(screen.getByText('These scores are unfinished and decide nothing.')).toBeOnTheScreen();
  expect(screen.getByText(/forecasts? (was|were) saved in advance/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('radio', { name: 'Worst days' }));
  expect(screen.getByText('Worst days of 2027 so far')).toBeOnTheScreen();
  expect(screen.getByText(/can't show which forecast is better\.$/)).toBeOnTheScreen();
  expect(found()[0]).toBe('Day, Jan 3. Gridcast 83 megawatts off, simple rule 88, grid operator 95');
  ANSWERS['/api/record'] = first.record;
  ANSWERS['/api/days/2027'] = first.days;
});

test('the record compares the three forecasts in the test on 2026, and in 2027 once there are scores', async () => {
  const first = ANSWERS['/api/daily'], { groups } = ANSWERS['/api/scores'];
  const tested = groups.flatMap((group: { gridcast_mw: number; simple_mw: number; operator_mw: number }) => [group.gridcast_mw, group.simple_mw, group.operator_mw].map(String));
  const view = await render(<Record/>);
  await screen.findByText('How the forecasts compare in 2026');
  expect(screen.getByText(/The test was run in December 2026, on days already past\.$/)).toBeOnTheScreen();
  expect(figures('Average miss from January to November 2026, in megawatts. Lower is better')).toEqual(tested);
  expect(screen.queryByText('The 2027 test')).toBeNull();
  await view.unmount();
  ANSWERS['/api/daily'] = { words: 'This covers 12 days so far. It decides nothing.', so_far: { gridcast: 80, operator: 95, simple_rule: 88, days: 12 }, days: [] }; // made-up
  await render(<Record/>);
  await screen.findByText('The 2027 test');
  expect(screen.getByText(/decides nothing/)).toBeOnTheScreen();
  expect(figures('Average miss in the 2027 test, in megawatts. Lower is better')).toEqual(['80', '88', '95']);
  expect(figures('Average miss from January to November 2026, in megawatts. Lower is better')).toEqual(tested);
  ANSWERS['/api/daily'] = first;
});

test('the check on the website finds a changed file and a changed list', async () => {
  Object.defineProperty(global, 'crypto', { configurable: true, value: webcrypto });
  const code = (text: string) => createHash('sha256').update(text).digest('hex');
  const list = (rows: object[]) => { // made up, and fits together
    let before: string | null = null;
    return rows.map((row) => { const line: string = JSON.stringify({ ...row, previous_line_sha256: before }); before = code(line); return `${line}\n`; }).join('');
  };
  const days = ['2027-01-01', '2027-01-02'], shown = days.map((day) => ({ day, public: { file: `days/${day}.10.json` } })) as unknown as Letter[];
  const files: Record<string, string> = {
    'public-forecast/days/2027-01-01.10.json': 'one', 'public-forecast/days/2027-01-02.10.json': 'two',
    'main/forecasts/ledger.jsonl': list(days.map((day) => ({ day, forecast_sha256: code(day) }))),
    'public-forecast/ledger.jsonl': list(days.map((day, i) => ({ day, file: `days/${day}.10.json`, file_sha256: code(['one', 'two'][i]), record_sha256: code(day) }))),
  };
  global.fetch = jest.fn(async (url: string) => ({ ok: true, arrayBuffer: async () => new TextEncoder().encode(files[url.split('/gridcast/')[1]]) })) as unknown as typeof fetch;
  const good = await check(shown);
  expect(good.answer).toBe('All 2 files match the list, and each entry of the list fits the one before.');
  expect(good.checked['2027-01-02']).toEqual({ good: true, code: code('two') });
  files['public-forecast/days/2027-01-02.10.json'] = 'too';
  const bad = await check(shown);
  expect(bad.answer).toBe("1 of 2 files doesn't match the list.");
  expect([bad.checked['2027-01-01'].good, bad.checked['2027-01-02'].good]).toEqual([true, false]);
  files['public-forecast/ledger.jsonl'] = files['public-forecast/ledger.jsonl'].replace('2027-01-01', '2027-01-03');
  expect((await check(shown)).answer).toBe("Entry 2 of the list doesn't fit the one before it.");
  // The official model's files have lists of their own. Of the backup's, only the days on which it stood in are looked at.
  files['public-forecast-combined/days/2027-01-02.10.json'] = 'three';
  files['public-forecast-combined/ledger.jsonl'] = list([{ day: days[1], file: `days/${days[1]}.10.json`, file_sha256: code('three'), record_sha256: code('full') }]);
  files['combined-record/ledger.jsonl'] = list([{ day: days[1], forecast_sha256: code('full') }]);
  const mixed = shown.map((letter, i) => ({ ...letter, public: { ...letter.public!, official: i === 1 } }));
  expect((await check(mixed.slice(1))).answer).toBe('This file matches the list, and each entry of the list fits the one before.');
  expect((await check(mixed)).answer).toBe("Entry 2 of the list doesn't fit the one before it.");
});

test('without a connection the scores show, and the record says so and tries again', async () => {
  online = false;
  const { unmount } = await render(<Live/>);
  expect(screen.getByText(/average miss was 15% smaller than a simple rule's and 18% smaller than the grid operator's\. There was no clear difference in the busiest hours/)).toBeOnTheScreen();
  await unmount();
  await render(<Record/>);
  await screen.findByText(/This didn't load/);
  online = true;
  await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
  await waitFor(() => expect(screen.getByText(/forecasts? (was|were) saved in advance/)).toBeOnTheScreen());
});

test('from then on the record says that most of 2026 was forecast afterward', async () => { // the last test, because a year that was read stays in memory
  Object.assign(ANSWERS, AFTER);
  await render(<Record/>);
  await fireEvent.press(await screen.findByRole('radio', { name: 'Year' }));
  expect(await screen.findByText('Most of 2026, forecast afterward')).toBeOnTheScreen();
  expect(screen.getAllByText(/The same days helped to choose how Gridcast works, so expect it to do less well on new days\./)[0]).toBeOnTheScreen();
});
