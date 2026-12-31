// The map of the districts and its page: npm test
import { act, fireEvent, render, screen, within } from '@testing-library/react-native';
import { AccessibilityInfo, Dimensions } from 'react-native';

import type { Local, Outages } from '../src/api';
import LocalMap from '../src/app/map';
import { AREAS, areaOf, find, inside, OTHERS, ringsOf, toward, under } from '../src/map/areas';
import { marksOf, peaks, ranked, say, SHADES, shadeOf, topOver } from '../src/map/numbers';
import type { Place } from '../src/places/all';
import { put } from '../src/places/areas';
import mix from '../src/places/mix.json';

jest.mock('expo-router', () => ({ ...jest.requireActual('expo-router'), usePathname: () => '/map' }));

describe('the districts', () => {
  test('there are 59, each with a point inside it, and all but the Rockaways with others beside it', () => {
    expect(AREAS.map(({ id }) => id).sort()).toEqual([12, 12, 18, 14, 3].flatMap((count, borough) => Array.from({ length: count }, (_, i) => String(100 * (borough + 1) + i + 1))));
    for (const area of AREAS) {
      expect(inside([area.at[0], area.at[1]], ringsOf(area))).toBe(true);
      expect(under([area.at[0], area.at[1]], 0, false)).toBe(area.id);
      expect(area.next.filter((next) => areaOf(next) && next !== area.id).length > 0).toBe(area.id !== '414');
    }
  });
  test('a finger just beside a district finds it, and parks have no number', () => {
    const [left, top] = areaOf('503')!.box;
    expect(under([left - 400, top - 400], 20, false)).toBeUndefined();
    const park = OTHERS.find(({ name }) => name === 'Central Park')!;
    expect(under([park.at[0], park.at[1]], 0, true)).toBe(park.id);
  });
  test('the arrow keys lead to every district from any other', () => {
    const seen = new Set(['105']), open = ['105'];
    while (open.length) for (const way of [[1, 0], [-1, 0], [0, 1], [0, -1]] as const) { const to = toward(open[0], [...way]); if (to && !seen.has(to)) { seen.add(to); open.push(to); } if (way[1] === -1) open.shift(); }
    expect(seen.size).toBe(59);
  });
  test('a neighborhood leads to its district', () => {
    for (const [asked, id] of [['jackson', '403'], ['bed stuy', '303'], ['Bedford-Stuyvesant', '303'], ['soho', '102'], ['heights', '112'], ['st george', '501']]) expect(`${asked}: ${find(asked).some(({ area }) => area.id === id)}`).toBe(`${asked}: true`);
    expect(find('jackson')[0].area.id).toBe('403');
    expect(find('zzz')).toEqual([]);
  });
  test('each street that is put together from the kinds of buildings there is drawn whole', () => {
    const { district } = jest.requireActual<{ district: (area: object) => Place }>('../src/places/places/district.js');
    expect(Object.keys(mix)).toHaveLength(51); // the other eight have the drawing of a real place
    for (const [id, area] of Object.entries(mix)) {
      const { name } = areaOf(id)!, place = put(district, id, area), drawing = place.draw();
      expect(place.name).toBe(name);
      expect(`${name}: ${/NaN|undefined|null/.exec(drawing)}`).toBe(`${name}: null`);
      expect(drawing.match(/<svg/g)?.length).toBe(drawing.match(/<\/svg>/g)?.length);
    }
  });
});

test('numbers are as round as an estimate has to be', () => {
  expect([0.2, 3.14, 47.6, 128, 353.3, 1041].map(say)).toEqual(['1', '3', '48', '130', '350', '1,000']);
  expect(SHADES.map(([, dense]) => shadeOf(dense))).toEqual(SHADES.map(([shade]) => shade));
  expect([shadeOf(1), shadeOf(5000)]).toEqual([SHADES[0][0], SHADES.at(-1)![0]]);
  expect(shadeOf(40)).not.toBe(shadeOf(50)); // the map also shows how a district's use changes in a day
  for (const most of [4.2, 9.7, 38, 61, 99, 100, 158, 581, 6240, 10900]) {
    const top = topOver(most), marks = marksOf(top);
    expect(top).toBeGreaterThan(most);
    expect(marks.length).toBeGreaterThan(1);
    expect(marks.every((mark) => mark < top && String(mark).length < 6)).toBe(true);
    const far = marksOf(top, 0.2);
    expect(far.length > 0 && far.every((mark, i) => !i || far[i - 1] - mark >= 0.2 * top)).toBe(true);
  }
});

test('the busiest hours are the two that most districts have, and the span of the others', () => {
  const at = (hour: number) => Array.from({ length: 24 }, (_, i) => (i === hour ? 2 : 1));
  expect(peaks([18, 18, 17, 17, 18, 9, 11].map(at))).toEqual({ most: [17, 18], count: 5, rest: [9, 11] });
  expect(peaks([18, 18].map(at))).toEqual({ most: [18], count: 2, rest: [] });
});

const FIRST = Date.UTC(2027, 0, 5, 5) / 1000, clock = Date.now; // midnight in New York, when these tests begin
let passed = 0; // hours since then
const LIVE = { official: true, next: null, rough: null, until: null, days: ['2027-01-05', '2027-01-06'].map((date, n) => ({
  date, title: `Day ${n}`, weekday: 'Tuesday', month: 1, hot: false, sunrise: 7, sunset: 17, peak: 18, made: 'Monday at 9:30 AM', busy: null, backup: null,
  hours: Array.from({ length: 24 }, (_, clock) => ({ name: `${clock % 12 || 12} ${clock < 12 ? 'AM' : 'PM'}`, clock, start: FIRST + (24 * n + clock) * 3600, q05: 4800, q50: 5000, q95: 5200, degrees: 40, sky: 'clouds', words: 'Cloudy' })),
})) };
const LOCAL: Local = { days: LIVE.days.map(({ date }, n) => ({ date, areas: Object.fromEntries(AREAS.filter(({ id }) => id !== '414').map(({ id }, i) => [id, Array.from({ length: 24 }, (_, hour) => 40 + 2 * i + hour + 10 * n)])) })), homes: { 105: 5, 403: 57 } };
const usual = { chance: 3.1, usual: 3.2, top: false, often: false };
const OUT: Outages = {
  days: LIVE.days.map(({ date }, n) => ({ date, today: !n, why: ['heat', 'recent reports'], areas: Object.fromEntries(AREAS.map(({ id }) => [id, id === '403' ? { chance: 20, usual: 5, top: true, often: false } : usual])) })),
  past: [{ level: 'boroughs', from: '2014-11-02', to: '2025-12-31', areas: Object.fromEntries([1, 2, 3, 4, 5].map((id) => [id, { months: [0, 1, 3, 1, 0, 0, 4, 1, 0, 0, 0, 0], days: 10 * id, covered: 3398, worst: { day: '2020-08-07', customers: 69973 } }])) }],
};
let answers: Record<string, unknown>;
beforeEach(() => {
  answers = { '/api/live': LIVE, '/api/local': LOCAL, '/api/outages': { days: [], past: [] } };
  global.fetch = jest.fn(async (url: string) => ({ ok: true, json: async () => answers[new URL(url).pathname] })) as unknown as typeof fetch;
  const began = clock();
  passed = 0;
  jest.spyOn(Date, 'now').mockImplementation(() => clock() - began + (FIRST + 60 + passed * 3600) * 1000);
  jest.spyOn(AccessibilityInfo, 'isReduceMotionEnabled').mockResolvedValue(true);
  Dimensions.set({ window: { width: 1280, height: 800, scale: 1, fontScale: 1 } });
});
async function show() {
  await render(<LocalMap/>);
  await screen.findByText(/^58 of 58 districts are busiest around 11 PM\.$/);
  for (const [name, layout] of [['picture', { width: 1280, height: 600 }], ['head', { width: 600, height: 150 }]] as const) for (const each of screen.getAllByTestId(name)) await fireEvent(each, 'layout', { nativeEvent: { layout: { x: 0, y: 0, ...layout } } });
}
const slider = () => screen.getByRole('slider');

test('the page shows the whole city, and a district once it is chosen', async () => {
  await show();
  expect(slider()).toHaveAccessibleName('The whole city: hour of the day');
  expect(slider()).toHaveAccessibilityValue({ text: '12 AM: about 5,000 megawatts in the whole city' });
  const first = ranked(AREAS, LOCAL.days[0].areas, 0)[0], mw = LOCAL.days[0].areas[first.id];
  await fireEvent.press(screen.getByRole('button', { name: new RegExp(`^${first.name}`) }));
  expect(slider()).toHaveAccessibilityValue({ text: `12 AM: about ${say(mw[0])} megawatts in ${first.name}` });
  expect(screen.getByText(/^Neighboring districts at midnight$/)).toBeOnTheScreen();
  await fireEvent(slider(), 'accessibilityAction', { nativeEvent: { actionName: 'increment' } });
  expect(screen.getByText(/^Neighboring districts at 1 AM$/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'Whole city' }));
  expect(slider()).toHaveAccessibleName('The whole city: hour of the day');
});

test('the table has all districts, and says which one has no number', async () => {
  await show();
  await fireEvent.press(screen.getByRole('button', { name: 'All districts as a table' }));
  const cells = within(screen.getByLabelText(/^Day 0, midnight: an estimate/)).getAllByRole('cell').map(({ children }) => children.join(''));
  expect(cells).toHaveLength(3 * 59);
  expect(cells.indexOf('–')).toBe(3 * AREAS.findIndex(({ id }) => id === '414'));
  expect(cells.filter((cell) => cell === '–')).toHaveLength(3);
});

test('nothing is said about outages until there are numbers, and then beside the usual chance', async () => {
  await show();
  expect(screen.queryByText(/This is not an official warning/)).toBeNull();
  await screen.unmount();
  answers['/api/outages'] = OUT;
  await show();
  expect(await screen.findByText(/This is not an official warning/)).toBeOnTheScreen();
  expect(screen.getByText('20\u00a0or\u00a0more\u00a0in\u00a0100, usually 5')).toBeOnTheScreen(); // the only one above its usual chance
  expect(screen.getByText('What raises the chance across the city: heat and recent reports.')).toBeOnTheScreen();
  expect(screen.queryByText(/^Chance of reports in/)).toBeNull();
  await fireEvent.press(screen.getByRole('button', { name: areaOf('403')!.name }));
  expect(await screen.findByText(/^Chance of reports in Jackson Heights, East Elmhurst: 20\sor\smore\sin\s100 today$/)).toBeOnTheScreen();
  expect(slider()).toHaveAccessibleName('Jackson Heights, East Elmhurst: hour of the day'); // the map follows
  expect(screen.getByText(/Homes use about 57% of its electricity over a year\.$/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('radio', { name: 'Tomorrow' }));
  expect(await screen.findByText(/^Chance of reports in Jackson Heights, East Elmhurst: 20\sor\smore\sin\s100 tomorrow$/)).toBeOnTheScreen();
  expect(screen.getByText('Past large outages in Queens: 40 of 3,398 days')).toBeOnTheScreen(); // its borough
  await fireEvent.press(screen.getByRole('radio', { name: 'Manhattan' }));
  expect(await screen.findByText(/^The record has a gap from .* the blackout of July 13, 2019 is not in it/)).toBeOnTheScreen();
});

test('on a day without a higher chance the page says so, and without a forecast the record stands alone', async () => {
  answers['/api/outages'] = { ...OUT, days: OUT.days.map((day) => ({ ...day, why: [], areas: { ...day.areas, 403: usual, 101: { chance: 0.1, usual: 0.1, top: false, often: false } } })) };
  await show();
  expect(await screen.findByText('No district has a higher chance than usual today')).toBeOnTheScreen();
  expect(screen.getByText(/^The chances range from less\sthan\s1\sin\s100 to 3\sin\s100\./)).toBeOnTheScreen();
  await screen.unmount();
  answers['/api/outages'] = { ...OUT, days: [] };
  await show();
  expect(await screen.findByText('Past large outages in Staten Island: 50 of 3,398 days')).toBeOnTheScreen();
  expect(screen.queryByText(/higher chance|Furthest above/)).toBeNull();
});

test('a page that stays open goes on with the clock, until the reader picks another hour', async () => {
  const every = jest.spyOn(global, 'setInterval'), at = (hour: string) => expect(slider()).toHaveAccessibilityValue({ text: `${hour}: about 5,000 megawatts in the whole city` });
  const wait = async (hours: number) => { passed += hours; await act(async () => every.mock.calls.filter(([, ms]) => ms === 30000).forEach(([look]) => (look as () => void)())); };
  answers['/api/outages'] = OUT;
  await show();
  at('12 AM');
  await wait(9);
  at('9 AM');
  await fireEvent(slider(), 'accessibilityAction', { nativeEvent: { actionName: 'increment' } });
  await wait(2);
  at('10 AM');
  await wait(14); // 1 AM of the next day, which was called Tomorrow
  at('1 AM');
  expect(screen.queryByRole('radio', { name: 'Tomorrow' })).toBeNull();
  expect(screen.getByText('Today')).toBeOnTheScreen();
  expect(screen.getByText(/^Furthest above .* today/)).toBeOnTheScreen();
  await wait(24);
  expect(screen.getByText(/^There are no numbers for the map right now\./)).toBeOnTheScreen();
});

test('the page says when there are no numbers, and offers to try again when they did not load', async () => {
  answers['/api/local'] = { days: [] };
  await render(<LocalMap/>);
  expect(await screen.findByText(/^There are no numbers for the map right now\./)).toBeOnTheScreen();
  await screen.unmount();
  global.fetch = jest.fn(async () => ({ ok: false, status: 500 })) as unknown as typeof fetch;
  await render(<LocalMap/>);
  expect(await screen.findByRole('button', { name: /again/i })).toBeOnTheScreen();
});
