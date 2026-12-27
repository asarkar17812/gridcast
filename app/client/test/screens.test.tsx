// The screens as a phone would draw them, fed with the service's real answers: npm test
import { fireEvent, render, screen, waitFor } from '@testing-library/react-native';
import { execFileSync } from 'node:child_process';
import path from 'node:path';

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
  await screen.findByText('Wednesday, July 15, 2026');
  expect(screen.getByText('Examples with made-up numbers,')).toBeOnTheScreen();

  const chart = () => screen.getByLabelText('Hour of the day');
  expect(chart()).toHaveAccessibilityValue({ text: '5 PM: forecast 9,148 megawatts, 9 in 10 chance of 8,560 to 9,739' });
  await fireEvent(chart(), 'accessibilityAction', { nativeEvent: { actionName: 'increment' } });
  expect(chart()).toHaveAccessibilityValue({ text: '6 PM: forecast 8,985 megawatts, 9 in 10 chance of 8,387 to 9,552' });

  await fireEvent.press(screen.getByRole('radio', { name: 'Storm ends the heat' }));
  expect(screen.queryByText(/hours landed/)).toBeNull();
  await fireEvent.press(screen.getByRole('button', { name: 'Show what happened' }));
  expect(screen.getByText(/^18 of 24 hours landed in the light band/)).toBeOnTheScreen();

  await fireEvent.press(screen.getByRole('button', { name: 'All hours as a table' }));
  expect(screen.getByRole('button', { name: 'Hide the table' })).toBeExpanded();
});

test('the scores say where Gridcast does not help', async () => {
  await render(<Scores/>);
  await screen.findByText(/Overall: 8% better. In summer: no clear difference/);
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
  expect(screen.getByText(/Overall: 8% better. In summer: no clear difference/)).toBeOnTheScreen();
  await unmount();
  await render(<Record/>);
  await screen.findByText(/This did not load/);
  online = true;
  await fireEvent.press(screen.getByRole('button', { name: 'Try again' }));
  await waitFor(() => expect(screen.getByText(/days saved/)).toBeOnTheScreen());
});
