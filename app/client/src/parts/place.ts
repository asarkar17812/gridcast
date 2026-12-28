// Which days the record page shows. The choice also stands in the address, so that a link opens the same days again, and the
// browser's Back button undoes a change from one view to another.
import { usePathname } from 'expo-router';
import { useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Platform } from 'react-native';

import { stay } from './glide';
import type { Wish } from './window';

export type View = 'week' | 'month' | 'year';
/** `back` counts the weeks before the newest, `month` is '2026-07', and `turned` shows the other end of a list first. */
export type Place = { view: View; back: number; month: string; year: number; day?: string; wish: Wish; turned: boolean };

const WISHES: Wish[] = ['all', 'worst', 'stormy', 'hot', 'freezing', 'snowy', 'surge', 'drop'];
const DAY = 86400000, WEB = Platform.OS === 'web', PATH = '/record';
export const shift = (day: string, by: number) => new Date(Date.parse(day) + by * DAY).toISOString().slice(0, 10);

/** What the address asks for. Anything that it leaves out or gets wrong is as at the beginning. */
function read(begin: Place, newest: string, first?: string | null): Place {
  const asked = new URLSearchParams(window.location.search), view = asked.get('view') as View, of = asked.get('of') ?? '', wish = asked.get('kind') as Wish;
  if (view === 'week') {
    const at = /^\d{4}-\d\d-\d\d$/.test(of) ? Date.parse(of) : NaN, weeks = (day: number) => Math.floor((Date.parse(newest) - day) / (7 * DAY));
    return Number.isNaN(at) || !first ? begin : { ...begin, back: Math.max(0, Math.min(weeks(at), weeks(Date.parse(first)))) };
  }
  if (view !== 'month' && view !== 'year') return begin;
  const rest = { ...begin, view, wish: WISHES.includes(wish) ? wish : 'all' as const, turned: asked.has('turned') };
  if (!(view === 'month' ? /^202[67]-(0[1-9]|1[0-2])$/ : /^202[67]$/).test(of)) return rest;
  const day = asked.get('day') ?? undefined, year = Number(of.slice(0, 4));
  return view === 'month' ? { ...rest, month: of, year, day } : { ...rest, year, day };
}

/** The page as it scrolls. The other pages stay in the document too, but out of sight. */
const page = () => [...document.querySelectorAll('main')].find((each) => each.clientHeight > 0);

function write({ view, back, month, year, day, wish, turned }: Place, newest: string, step = false) {
  const words = new URLSearchParams();
  if (view !== 'week' || back) {
    words.set('view', view);
    words.set('of', view === 'week' ? shift(newest, -7 * back) : view === 'month' ? month : String(year));
    if (wish !== 'all') words.set('kind', wish);
    if (day) words.set('day', day);
    if (turned) words.set('turned', '');
  }
  const query = words.toString().replace(/=(?=&|$)/g, ''), address = PATH + (query && `?${query}`);
  if (address === window.location.pathname + window.location.search) return;
  const { state } = window.history; // the navigation's own mark in it stays, so for the navigation this is still one page
  if (step) window.history.replaceState({ ...state, top: page()?.scrollTop }, '');
  window.history[step ? 'pushState' : 'replaceState'](step ? { ...state, top: undefined } : state, '', address);
}

/** Begins with the newest week, or with what the address asks for. The days come from the service, so this never runs on the
    page that was written in advance. */
export function usePlace(begin: Place, newest: string, first?: string | null) {
  const ask = () => read(begin, newest, first), [place, setPlace] = useState(() => (WEB ? ask() : begin)), here = usePathname() === PATH;
  const now = useRef({ place, ask, here, popped: false }), came = useRef<number | null>(undefined); // where the page stood, for who goes back to it. A step forward doesn't know
  useLayoutEffect(() => { Object.assign(now.current, { place, ask, here }); });
  useEffect(() => { // Back and Forward within the page are ours, and between pages the navigation's
    if (!WEB) return undefined;
    const pop = (event: PopStateEvent) => {
      if (window.location.pathname !== PATH) return;
      if (!now.current.here) { now.current.popped = true; return; }
      event.stopImmediatePropagation();
      came.current = event.state?.top ?? null;
      setPlace(now.current.ask());
    };
    window.addEventListener('popstate', pop, { capture: true });
    return () => window.removeEventListener('popstate', pop, { capture: true });
  }, []);
  useEffect(() => { // whoever comes again finds the days that they left, and their address
    if (!WEB || !here) return undefined;
    if (now.current.popped) {
      now.current.popped = false;
      setPlace(now.current.ask());
      return undefined;
    }
    let tries = 0;
    const later = setInterval(() => { // the navigation writes its own address a moment after the page has come
      if (window.location.pathname === PATH) write(now.current.place, newest);
      if ((tries += 1) > 4) clearInterval(later);
    }, 120);
    return () => clearInterval(later);
  }, [here, newest]);
  const go = (next: Partial<Place>) => {
    const then = { ...place, ...next };
    setPlace(then);
    if (WEB) write(then, newest, then.view !== place.view);
  };
  /** Once the days are there, the page goes back to where it stood. Says how it went: not a step of the browser's, back to its place, or no place known. */
  const settle = () => {
    const top = came.current;
    came.current = undefined;
    if (top === undefined) return undefined;
    stay();
    if (top !== null) page()!.scrollTop = top;
    return top !== null;
  };
  return [place, go, settle] as const;
}
