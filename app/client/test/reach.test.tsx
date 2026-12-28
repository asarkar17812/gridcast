// What people need who don't see the page, don't use a mouse, or come from another website: npm test
import { act, fireEvent, render, screen } from '@testing-library/react-native';
import { AccessibilityInfo, Linking, Platform } from 'react-native';

import { Out } from '../src/parts/basics';
import { Compared } from '../src/parts/compare';
import { Moment } from '../src/street/moment';
import { Rail } from '../src/street/rail';

const HOURS = Array.from({ length: 24 }, (_, hour) => hour);
const place = { width: 390, edge: 20, x: (stop: number) => 20 + 15 * stop, hourAt: (x: number) => (x - 20) / 15 };
const Hours = ({ moment }: { moment: Moment }) => (
  <Rail place={place} stops={HOURS} moment={moment} label="Hour" spoken={(hour) => `hour ${hour}`} onMove={() => {}} page={3} marked={() => false}>{null}</Rail>
);
const slider = () => screen.getByRole('slider', { name: 'Hour' });
const said = () => slider().props['aria-valuetext'] ?? slider().props.accessibilityValue.text;

/** Everything that the slider says until it rests. */
async function heard(moment: Moment, start: () => void) {
  const all = [said()];
  await act(async () => start());
  for (let i = 0; i < 200 && moment.moving; i++) {
    await act(async () => { await new Promise((next) => { requestAnimationFrame(next); }); });
    if (said() !== all.at(-1)) all.push(said());
  }
  return all;
}

beforeEach(() => { jest.spyOn(AccessibilityInfo, 'isReduceMotionEnabled').mockResolvedValue(false); });
afterEach(() => { jest.restoreAllMocks(); });

test('a slider says where it goes, and none of the hours on the way', async () => {
  const moment = new Moment(3);
  await render(<Hours moment={moment}/>);
  expect(await heard(moment, () => moment.follow(20))).toEqual(['hour 3', 'hour 20']);
  expect(await heard(moment, () => moment.glide(5))).toEqual(['hour 20', 'hour 5']);
});

test('every step on a slider counts, also while it still moves', async () => {
  const moment = new Moment(3);
  await render(<Hours moment={moment}/>);
  for (let i = 0; i < 4; i++) await fireEvent(slider(), 'accessibilityAction', { nativeEvent: { actionName: 'increment' } });
  await heard(moment, () => {});
  expect(said()).toBe('hour 7');
});

test('a link to another website opens once: the browser follows it by itself, in a tab of its own', async () => {
  const opens = jest.spyOn(Linking, 'openURL').mockResolvedValue();
  jest.replaceProperty(Platform, 'OS', 'web');
  await render(<Out href="https://www.eia.gov/">Figures</Out>);
  const { href, hrefAttrs } = screen.getByRole('link', { name: 'Figures' }).props;
  expect([href, hrefAttrs]).toEqual(['https://www.eia.gov/', { target: '_blank', rel: 'noopener' }]);
  await fireEvent.press(screen.getByRole('link', { name: 'Figures' }));
  expect(opens).not.toHaveBeenCalled();
});

test('mail opens in the mail program and leaves no empty tab', async () => {
  jest.replaceProperty(Platform, 'OS', 'web');
  const opens = jest.spyOn(Linking, 'openURL').mockResolvedValue();
  await render(<Out href="mailto:someone@example.com">Write</Out>);
  expect(screen.getByRole('link', { name: 'Write' }).props.hrefAttrs).toBeUndefined();
  await fireEvent.press(screen.getByRole('link', { name: 'Write' }));
  expect(opens).not.toHaveBeenCalled();
});

test('on a phone the app opens a link', async () => {
  const opens = jest.spyOn(Linking, 'openURL').mockResolvedValue();
  await render(<Out href="https://www.eia.gov/">Figures</Out>);
  await fireEvent.press(screen.getByRole('link', { name: 'Figures' }));
  expect(opens).toHaveBeenCalledWith('https://www.eia.gov/');
});

test('every column of a comparison has a name', async () => {
  await render(<Compared when="in a test" rows={[{ name: 'All hours', gridcast: 1, simple_rule: 2, operator: 3 }]} most={3}/>);
  const headers = screen.container.queryAll(({ props }) => props.role === 'columnheader');
  expect(headers).toHaveLength(4);
  for (const header of headers) expect(header).toHaveTextContent(/\w/);
});
