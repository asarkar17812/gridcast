// The screens as a phone would draw them, fed with the service's real answers: npm test
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import { execFileSync } from 'node:child_process';
import { readFileSync } from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

import About from '../src/app/about';
import Forecast from '../src/app/index';
import Record from '../src/app/record';
import Scores from '../src/app/scores';

const ANSWERS = JSON.parse(execFileSync(process.platform === 'win32' ? 'python' : 'python3',
  ['-c', 'import json, local; print(json.dumps({path: answer() for path, answer in local.ROUTES.items()}))'],
  { cwd: path.join(__dirname, '..', '..', 'api'), encoding: 'utf8' }));

let online = true;
beforeEach(() => {
  online = true;
  global.fetch = jest.fn(async (url: string) => {
    if (!online) throw new Error('offline');
    return { ok: true, json: async () => ANSWERS[new URL(url).pathname] };
  }) as unknown as typeof fetch;
});

test('a day can be chosen, read hour by hour, and compared with what happened', async () => {
  await render(<Forecast/>);
  await screen.findByText('An ordinary winter day');
  expect(screen.getByText('An example with made-up numbers.')).toBeOnTheScreen();
  expect(screen.queryByText(/may not be republished/)).toBeNull();
  await fireEvent.press(screen.getByRole('button', { name: 'Why?' }));
  expect(screen.getByText(/may not be republished/)).toBeOnTheScreen();

  const chart = () => screen.getByLabelText('Hour of the day');
  expect(chart()).toHaveAccessibilityValue({ text: '6 PM: forecast about 6,540 megawatts, blue band 6,290 to 6,830' });
  await fireEvent(chart(), 'accessibilityAction', { nativeEvent: { actionName: 'increment' } });
  expect(chart()).toHaveAccessibilityValue({ text: '7 PM: forecast about 6,440 megawatts, blue band 6,190 to 6,710' });

  await fireEvent.press(screen.getByRole('radio', { name: 'Storm in summer' }));
  expect(screen.queryByText(/hours landed/)).toBeNull();
  expect(screen.getByText(/75% of the time, not 90%/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'Show what happened' }));
  expect(screen.getByText(/18 of 24 hours landed in the blue band/)).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('button', { name: 'Compare with the grid operator' }));
  expect(chart()).toHaveAccessibilityValue({ text: '5 PM: forecast about 9,290 megawatts, blue band 8,670 to 9,920, what happened 8,960, grid operator 9,230' });

  expect(screen.queryByRole('radio', { name: 'Clocks go back' })).toBeNull();
  await fireEvent.press(screen.getByRole('button', { name: 'More days' }));
  await fireEvent.press(screen.getByRole('radio', { name: 'Clocks go back' }));
  expect(screen.getByText(/the day has 25 hours/)).toBeOnTheScreen();

  await fireEvent.press(screen.getByRole('button', { name: 'All hours as a table' }));
  expect(screen.getByRole('button', { name: 'Hide the table' })).toBeExpanded();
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
  expect(screen.getByText(/NYISO, the grid operator, takes no part/)).toBeOnTheScreen();
});

test('the scores say where Gridcast does not help', async () => {
  await render(<Scores/>);
  await screen.findByText(/its misses were 8% smaller. In summer, there was no clear difference/);
  expect(screen.getAllByText('No clear difference')).toHaveLength(2);
});

test('the record shows the newest entries', async () => {
  await render(<Record/>);
  await screen.findByText(/days saved/);
  expect(screen.getByText(ANSWERS['/api/record'].newest[0].title)).toBeOnTheScreen();
  expect(screen.getByText(/entries fit together/)).toBeOnTheScreen();
});

test('without a connection the scores show, and the record says so and tries again', async () => {
  online = false;
  const { unmount } = await render(<Scores/>);
  expect(screen.getByText(/its misses were 8% smaller. In summer, there was no clear difference/)).toBeOnTheScreen();
  await unmount();
  await render(<Record/>);
  await screen.findByText(/This did not load/);
  online = true;
  await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
  await waitFor(() => expect(screen.getByText(/days saved/)).toBeOnTheScreen());
});
