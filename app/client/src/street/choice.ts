// What the reader has chosen on How it works: a month and a kind of weather. Both sides of its switch share them.
import { useEffect, useState } from 'react';

import type { Weather } from './light';
import { Moment, near, newYork, useMoment } from './moment';

export const WEATHER = [['normal', 'Normal'], ['hot', 'Hot'], ['stormy', 'Stormy'], ['snowy', 'Snowy']] as const;
export type Kind = (typeof WEATHER)[number][0];

/** What a day of this kind may look like at some hour, for an average day, which has no weather of its own. */
export function weather(kind: Kind, month: number, clock: number): Weather {
  if (kind === 'snowy') return 'snow';
  if (kind !== 'stormy') return 'clear';
  return month > 3 && month < 11 && clock > 14 && clock < 19 ? 'storm' : 'rain';
}

/** `has` says whether a month, counted from January, had such a day. A kind that this month never had brings the nearest month that did. */
export function useChoice(names: string[], has: (month: number, kind: Kind) => boolean, known: boolean, still: boolean) {
  const [season] = useState(() => new Moment(known ? newYork().month - 1 : 6)); // the place on the month's slider. The website's page is written in advance, with July
  const [wish, setWish] = useState<Kind>('normal'); // stays while the months change, also through one that has no such day
  const [went, setWent] = useState<{ from: number; to: number }>(); // the months, if a kind has brought another one
  useEffect(() => { season.still = still; }, [season, still]);
  useEffect(() => () => season.stop(), [season]);
  useEffect(() => { if (known) season.set(newYork().month - 1); }, [known, season]);
  const passing = useMoment(season, (at) => near(at, names)), month = went ? went.to : passing; // the slider still glides there, but no day on the way is shown
  const choose = (kind: Kind) => {
    const from = near(season.bound, names), months = names.map((_, i) => i).filter((i) => has(i, kind));
    const to = months.reduce((best, i) => (Math.abs(i - from) < Math.abs(best - from) ? i : best), months[0]);
    setWish(kind);
    setWent(to === from ? undefined : { from, to });
    if (to !== from) season.glide(to, 260 + 90 * Math.abs(to - from));
  };
  const kind = has(month, wish) ? wish : has(month, 'normal') ? 'normal' : WEATHER.find(([each]) => has(month, each))?.[0] ?? 'normal';
  return { season, month, wish, kind, choose, went, moved: () => setWent(undefined) };
}
export type Choice = ReturnType<typeof useChoice>;
