// The screens as a phone would draw them, fed with the service's real answers: npm test
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import { AccessibilityInfo, Dimensions } from 'react-native';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

import About from '../src/app/about';
import Forecast from '../src/app/index';
import Live from '../src/app/live';
import Record from '../src/app/record';
import Scores from '../src/app/scores';
import Year from '../src/app/year';

const ANSWERS = JSON.parse(execFileSync(process.platform === 'win32' ? 'python' : 'python3',
  ['-c', 'import json, local; print(json.dumps({path: answer() for path, answer in local.ROUTES.items() if path != "/api/live"}))'],
  { cwd: path.join(__dirname, '..', '..', 'api'), encoding: 'utf8' }));

/** An answer of the live page, of the same shape as the service's: today's numbers climb by the hour, tomorrow's too. */
const LIVE = (() => {
  const first = new Date();
  first.setHours(0, 0, 0, 0);
  const day = (n: number) => ({
    date: `day ${n}`, title: `Day ${n}`, weekday: 'Monday', month: 1, hot: false, sunrise: 7, sunset: 17, peak: 23,
    hours: Array.from({ length: 24 }, (_, clock) => ({
      name: `${clock % 12 || 12} ${clock < 12 ? 'AM' : 'PM'}`, clock, start: first.getTime() / 1000 + (24 * n + clock) * 3600,
      q05: 4600 + 10 * clock, q25: 4900 + 10 * clock, q50: 5000 + 10 * clock, q75: 5100 + 10 * clock, q95: 5400 + 10 * clock, degrees: 40, sky: 'clouds', words: 'Cloudy',
    })),
  });
  return { days: [day(0), day(1)], miss: 211, inside: 89, inside_summer: 82, until: 'Day -1' };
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

/** The street draws once it knows its size, which a test has to say. */
async function measure() {
  for (const [name, layout] of [['picture', { width: 390, height: 650 }], ['head', { width: 390, height: 200 }]] as const) {
    await fireEvent(screen.getByTestId(name), 'layout', { nativeEvent: { layout: { x: 0, y: 0, ...layout } } });
  }
}
const slider = () => screen.getByRole('slider');
const step = () => fireEvent(slider(), 'accessibilityAction', { nativeEvent: { actionName: 'increment' } });
beforeEach(() => { jest.spyOn(AccessibilityInfo, 'isReduceMotionEnabled').mockResolvedValue(true); }); // nothing glides, so nothing has to be waited for
beforeEach(() => { Dimensions.set({ window: { width: 390, height: 844, scale: 3, fontScale: 1 } }); });

test('a day can be chosen, read hour by hour, and compared with what happened', async () => {
  await render(<Forecast/>);
  await screen.findByText('Average miss in 2026, in megawatts');
  await measure();
  expect(screen.getByText('Made-up numbers')).toBeOnTheScreen();
  expect(screen.getByText('6 PM, made-up day', { includeHiddenElements: true })).toBeOnTheScreen();
  expect(slider()).toHaveAccessibleName('Made-up numbers: hour of the day');
  expect(screen.queryByText(/can't be republished/)).toBeNull();
  await fireEvent.press(screen.getByRole('button', { name: 'Why are the numbers made up?' }));
  expect(screen.getByText(/can't be republished/)).toBeOnTheScreen();

  expect(slider()).toHaveAccessibilityValue({ text: '6 PM: forecast about 6,540 megawatts, likely 6,290 to 6,830' });
  await step();
  expect(slider()).toHaveAccessibilityValue({ text: '7 PM: forecast about 6,440 megawatts, likely 6,190 to 6,710' });

  await fireEvent.press(screen.getByRole('radio', { name: 'Surprise storm' }));
  expect(screen.queryByText(/made-up hours/)).toBeNull();
  expect(screen.getByText(/75% of the time, not 90%/)).toBeOnTheScreen();
  expect(screen.getByText('The band held only 75% on days like this', { includeHiddenElements: true })).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'Show what happened' }));
  expect(await screen.findByText(/6 of 24 made-up hours fell outside the band/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'Compare with the grid operator' }));
  expect(slider()).toHaveAccessibilityValue({ text: '7 PM: forecast about 8,920 megawatts, likely 8,300 to 9,500, what happened 7,640, outside the band, grid operator 8,810' });

  expect(screen.queryByRole('radio', { name: 'Clocks go back' })).toBeNull();
  await fireEvent.press(screen.getByRole('button', { name: 'More days' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Clocks go back' }));
  expect(screen.getByText(/so 25 hours/)).toBeOnTheScreen();
  expect(slider()).toHaveAccessibilityValue({ max: 24 });

  await fireEvent.press(screen.getByRole('button', { name: 'All hours as a table' }));
  expect(screen.getByRole('button', { name: 'Hide the table' })).toBeExpanded();
});

test('the live page follows the clock, and says that it is not the forecast', async () => {
  await render(<Live/>);
  await screen.findByText('New York City right now');
  await measure();
  const now = Number(slider().props['aria-valuenow'] ?? slider().props.accessibilityValue.now);
  expect(Math.abs(now - (Date.now() / 1000 - LIVE.days[0].hours[0].start) / 3600 + 0.5)).toBeLessThanOrEqual(0.6);
  expect(slider()).toHaveAccessibleName('Rough estimate: hour of the day');
  expect(screen.getByText("Not Gridcast's own forecast")).toBeOnTheScreen();
  expect(screen.getByText(/missed by 211 megawatts on average, against Gridcast's 119/)).toBeOnTheScreen();
  expect(screen.queryByRole('button', { name: 'Back to now' })).toBeNull();
  await fireEvent.press(screen.getByRole('radio', { name: 'Tomorrow' }));
  expect(screen.getByText('New York City tomorrow')).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'Back to now' }));
  expect(screen.getByText('New York City right now')).toBeOnTheScreen();
});

test('the year page has a day for each month and weather, and keeps the wish while the months change', async () => {
  const today = jest.spyOn(Date.prototype, 'getMonth').mockReturnValue(6); // it opens on the reader's month
  await render(<Year/>);
  await screen.findByText('A normal July day');
  today.mockRestore();
  await measure();
  const [hours, months] = screen.getAllByRole('slider');
  expect(months).toHaveAccessibleName('Month');
  const { kinds: [normal, hot] } = ANSWERS['/api/year'].months[6];
  await fireEvent.press(screen.getByRole('radio', { name: 'Hot' }));
  expect(screen.getByText('A hot July day')).toBeOnTheScreen();
  expect(screen.getByText(hot.note)).toBeOnTheScreen();
  expect(hours).toHaveAccessibilityValue({ text: new RegExp(`normal day ${(Math.round(normal.q50[hot.peak] / 10) * 10).toLocaleString('en-US')}$`) });
  expect(screen.getByRole('radio', { name: 'Snowy' })).toBeDisabled();
  const change = (actionName: string) => fireEvent(months, 'accessibilityAction', { nativeEvent: { actionName } });
  for (let n = 0; n < 5; n += 1) await change('increment');
  expect(screen.getByText('A normal December day')).toBeOnTheScreen(); // no December day is hot
  expect(screen.getByRole('radio', { name: 'Hot' })).toBeDisabled();
  for (let n = 0; n < 4; n += 1) await change('decrement');
  expect(screen.getByText('A hot August day')).toBeOnTheScreen();
});

test('nothing moves until asked to where the device asks for less movement', async () => {
  await render(<Forecast/>);
  await screen.findByText('Average miss in 2026, in megawatts');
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

test('the first screen names the newest real forecast, and the last one says who is not involved', async () => {
  const { unmount } = await render(<Forecast/>);
  await screen.findByText(ANSWERS['/api/record'].last);
  await unmount();
  await render(<About/>);
  expect(screen.getByRole('link', { name: 'ayush.sarkar@nyu.edu' })).toBeOnTheScreen();
  expect(screen.getByText(/NYISO, the grid operator, has no part in Gridcast/)).toBeOnTheScreen();
});

test('the scores say where Gridcast does not help', async () => {
  await render(<Scores/>);
  await screen.findByText(/That's 8% less overall, but no clear difference in summer/);
  expect(screen.getAllByText('No clear difference')).toHaveLength(2);
});

test('the record shows the newest entries', async () => {
  await render(<Record/>);
  await screen.findByText(/days saved/);
  expect(screen.getAllByText(ANSWERS['/api/record'].newest[0].title).length).toBeGreaterThan(0);
  expect(screen.getByText(/ fit together/)).toBeOnTheScreen();
});

test('without a connection the scores show, and the record says so and tries again', async () => {
  online = false;
  const { unmount } = await render(<Scores/>);
  expect(screen.getByText(/That's 8% less overall, but no clear difference in summer/)).toBeOnTheScreen();
  await unmount();
  await render(<Record/>);
  await screen.findByText(/This didn't load/);
  online = true;
  await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
  await waitFor(() => expect(screen.getByText(/days saved/)).toBeOnTheScreen());
});
