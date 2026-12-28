// Which days the record page shows. The choice also stands in the address, so that a link opens the same days again.
import { useEffect, useState } from 'react';
import { Platform } from 'react-native';

import type { Wish } from './window';

export type View = 'week' | 'month' | 'year';
/** `back` counts the weeks before the newest, `month` is '2026-07', and `turned` shows the other end of a list first. */
export type Place = { view: View; back: number; month: string; year: number; day?: string; wish: Wish; turned: boolean };

const WISHES: Wish[] = ['all', 'worst', 'stormy', 'hot', 'freezing', 'snowy', 'surge', 'drop'];

function read(from: Place): Place {
  const asked = new URLSearchParams(window.location.search), view = asked.get('view') as View, of = asked.get('of') ?? '', wish = asked.get('kind') as Wish;
  const rest = { ...from, wish: WISHES.includes(wish) ? wish : 'all' as const, turned: asked.has('turned') };
  if (view !== 'month' && view !== 'year') return from;
  if (!(view === 'month' ? /^202[67]-(0[1-9]|1[0-2])$/ : /^202[67]$/).test(of)) return { ...rest, view };
  const day = asked.get('day') ?? undefined, year = Number(of.slice(0, 4));
  return view === 'month' ? { ...rest, view, month: of, year, day } : { ...rest, view, year, day };
}

function write({ view, month, year, day, wish, turned }: Place) {
  const words = new URLSearchParams();
  if (view !== 'week') {
    words.set('view', view);
    words.set('of', view === 'month' ? month : String(year));
    if (wish !== 'all') words.set('kind', wish);
    if (day) words.set('day', day);
    if (turned) words.set('turned', '');
  }
  const query = words.toString().replace(/=(?=&|$)/g, '');
  window.history.replaceState(window.history.state, '', window.location.pathname + (query && `?${query}`));
}

/** Begins with the newest week, or with what the address asks for. */
export function usePlace(begin: Place) {
  const [place, setPlace] = useState(begin), web = Platform.OS === 'web';
  useEffect(() => { if (web && window.location.search) setPlace(read); }, [web]);
  const go = (next: Partial<Place>) => {
    const now = { ...place, ...next };
    setPlace(now);
    if (web) write(now);
  };
  return [place, go] as const;
}
