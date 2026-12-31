// What the service in ../api answers. All numbers are in megawatts.
import Constants from 'expo-constants';
import { useCallback, useEffect, useState } from 'react';
import { Platform } from 'react-native';

import saved from './saved.json';
import type { Weather } from './street/light';

export type Hour = {
  name: string; clock: number;
  q05: number; q50: number; q95: number;
  baseline?: number; outcome?: number; outside?: boolean; // a normal day's, and what the city used
  sky?: Weather; start?: number; degrees?: number | null; words?: string; // the last three on the live page. The start is in seconds since 1970, and the weather may not be known
};

export type LiveDay = { date: string; month: number; hot: boolean; title: string; weekday: string; sunrise: number; sunset: number; peak: number; hours: Hour[];
  made: string | null; busy: number | null; busy_days: number | null; // made: when Gridcast forecast it, or null for a rough estimate. busy: how often, in percent, the band held on days expected to be this busy, and how many there were
  backup: string | null }; // why the backup model's forecast shows, if it does
/** From December 30, 2026 on another model makes the forecasts, and the one before it is its backup. `official` says that its files are
    there, here and in the answers below. Without them no page speaks of a backup. With them all numbers of 2026 are those of the new one, in a replay, except for the
    practice days of December.
    `now` is the service's clock, in seconds since 1970. `next` says when tomorrow's forecast comes, as long as it isn't there. `rough` explains today's estimate, if there is one, and `until` its data. */
export type Live = { now?: number; days: LiveDay[]; official: boolean; next: string | null; rough: string | null; until: string | null };

/** Past weekdays of one month with the same weather, averaged. Each list has a number for each hour from midnight on. */
export type Typical = {
  kind: 'normal' | 'hot' | 'stormy' | 'snowy'; name: string; title: string; lead: string; note: string; days: number; high: number; peak: number;
  all: boolean; // of few days the band holds all, and has no narrower one in it
  q05: number[]; q50: number[]; q95: number[];
};
export type Month = { month: number; name: string; sunrise: number; sunset: number; kinds: Typical[] }; // the normal kind comes first
/** A day of 2026 with Gridcast's forecast for each hour (the low end of the band, the middle and the high end) and what the city used.
    The practice days of December were `saved` in advance, and may not have a score yet. */
export type RealDay = {
  kind: Typical['kind']; date: string; title: string; sunrise: number; sunset: number; peak: number; worst: number; busy: number | null; busy_days: number | null;
  levels: [number, number, number][]; used: number[]; sky: Weather[]; note: string; verdict: string; made: string; saved: string | null; score: Three | null; words: string | null;
};
/** For each month the days that it has to show, and for each kind of day the average misses of the whole test. `most` is the largest miss of one of the days. */
/** `limit` says what a reader has to know about the numbers of a replay. */
export type Real = { year: number; official: boolean; limit: string | null; months: { name: string; days: RealDay[] }[]; kinds: Record<Typical['kind'], { days: number; miss: Three }>; most: number };

/** What appliances use and cost. A share is of the hungriest one's use. `coolers` says how many air conditioners one megawatt runs. */
export type Home = { rows: { key: string; name: string; use: string; share: number; kwh: string; day: string; month: string }[]; cents: number; coolers: string; city: string };
export type Year = { months: Month[]; busiest: string; night: string; since: number; until: string; home: Home };

/** Gridcast's forecast for the city, split by community district: megawatts in each hour of the same days as on the live page. And the part of
    each district's use over a year that belongs to its homes, in percent. */
export type Local = { days: { date: string; areas: Record<string, number[]> }[]; homes: Record<string, number> };
/** The chance of reports about outages in each district and the usual one, in percent. `top` and `often`: the chance and the usual one are at least so high.
    `why` says what raises it across the city. */
export type Odds = { chance: number; usual: number; top: boolean; often: boolean };
export type Chances = { date: string; today: boolean; why: string[]; areas: Record<string, Odds> };
/** Days with an outage in past years, by month, of so many days on record. */
export type Past = { level: 'districts' | 'boroughs'; from: string; to: string; areas: Record<string, { months: number[]; days: number; covered: number; worst: { day: string; customers: number } | null }> };
export type Outages = { days: Chances[]; past: Past[] };

type Change = { verdict: string; interval: string };
/** How far off the three were in one month, in megawatts. */
export type Missed = { name: string } & Three;
export type Scores = {
  summary: string; limits: string[]; // what a reader has to know about these numbers
  groups: (Change & { name: string; operator_mw: number; simple_mw: number; gridcast_mw: number })[];
  simple_mw: number; // the simple rule's average miss
  months: { rows: Missed[]; words: string };
  simple_rule: Change; hottest: { days: number; inside_90: number };
  official: boolean;
};

/** For technical readers. A cut against the simple rule has its middle and its 95% interval, in percent. */
type Part = { name: string; adds: number[] };
type Cuts = { miss: number[]; loss: number[] };
type Beside = { gridcast: number; backup: number; simple_rule: number };
export type Method = {
  hours: number;
  years: (Cuts & { name: string; inside_90: number })[];
  first_rule: number[]; // the cut in the average miss against the older simple rule
  kinds: (Cuts & { name: string })[];
  held: { name: string; days: number; held: number[] }[]; // by the ranges of 50, 80 and 90%
  below: number;
  weakest: { month: string; inside_90: number };
  parts: { name: string; misses: number[] }[]; // in 2024, 2025 and 2026
  adds: { whole: number[]; tested: number[]; summers: number[]; inputs: Part[]; models: Part[] }; // megawatts off the operator's average miss
  /** The model that makes the forecasts from 2027 on, on days of 2025 and 2026, once it has begun. Everything above is about the other one,
      which is its backup then. The misses are averages, the cuts those of the range loss, and `kinds` and `held` as above. */
  together: { days: number; inside_90: number; misses: Beside; of_2026: Beside; cuts: { name: string; simple_rule: number[]; backup: number[] }[]; kinds: Method['kinds']; held: Method['held'] } | null;
  backup: { days: number; stood_in: number; backup: number; gridcast: number; simple_rule: number; operator: number } | null; // average misses in 2027, the backup model's beside the official ones
};

/** The 2027 test so far. A day that doesn't count says why, and has no numbers. */
export type DailyDay = { day: string; title: string; counts: boolean; why: string | null; gridcast: number | null; operator: number | null; simple_rule: number | null };
export type Daily = { words: string; result: string | null; so_far: { gridcast: number; operator: number; simple_rule: number; days: number } | null; days: DailyDay[] };

/** What kind of day it was, by rules that were fixed before 2027: see ../api/kinds.py. */
export type DayKind = 'hot' | 'freezing' | 'stormy' | 'snowy' | 'surge' | 'drop';
export type Three = { gridcast: number; operator: number; simple_rule: number }; // average misses
/** One day of the record, or of the test on past days. Who waits for a score may have a `why`, and who will never get one has it. */
export type Line = { day: string; title: string; state: 'scored' | 'wait' | 'practice' | 'none'; why: string | null; weather: string | null; kinds: DayKind[]; score: Three | null;
  trial: Three | null }; // how far off the forecasts of a practice day were. It counts for nothing
/** The same with its hours: the low end, the middle and the high end of the forecast, and what the city used. A test on a past day has nothing `saved`. */
export type Letter = Line & {
  sunrise: number; sunset: number; over: boolean; peak: string | null;
  saved: { made: string; in_time: boolean; checksum: string; hours: number } | null; // hours from the day's midnight
  public: { when: string; in_time: boolean; file: string; official: boolean } | null; // when its numbers were put on GitHub, and by which model
  backup: string | null; // why it is the backup model's forecast, if it is
  band: [number, number, number][] | null; used: (number | null)[] | null;
  others: ([operator: number, simple: number] | null)[] | null; // two other forecasts, hour by hour, once the day is over
};
/** An average of a few days isn't there. */
export type Average = { days: number; miss: Three | null };
export type Days = { year: number; how: 'tested afterward' | 'replayed'; days: Line[]; all: Average; months: (Average & { over: boolean })[]; kinds: Record<DayKind, Average> };
export type Saved = {
  official: boolean;
  test: { title: string; note: string }; // what the 2027 test has come to on this day, in words
  past: { title: string; note: string }; // and how the forecasts for the days of 2026 were made
  tomorrow: { title: string; made: string | null };
  days: number; missed: number; entries: number; broken: number | null; newest: Letter[]; first: string | null; last: string | null;
  opens: { year: number; day: string }; // where the year and the month begin
};

/** The website and its service share an address. While developing, the service runs on the same computer, at port 8000. */
function address() {
  if (process.env.EXPO_PUBLIC_API) return process.env.EXPO_PUBLIC_API;
  if (!__DEV__) return '';
  const computer = Platform.OS === 'web' ? window.location.hostname : Constants.expoConfig?.hostUri?.split(':')[0];
  return `http://${computer ?? 'localhost'}:8000`;
}

/** Answers that don't change while somebody looks around, so that going back to a month shows it at once. */
const kept = new Map<string, unknown>(), aged = new Set<string>(); // an aged one shows until a newer one is there
const fresh = (name: string) => kept.has(name) && !aged.has(name);
const asked = new Set<string>(), shown = new Set<() => void>(), broken = new Set<() => void>(); // what was asked for ahead, and how to ask again for what is on the screens, and for what didn't load

/** A page can stay open for days. Once an hour it asks again for all that it shows, as soon as somebody looks at it. */
export function useRenewed() {
  useEffect(() => {
    if (Platform.OS !== 'web') return undefined;
    let since = Date.now();
    const renew = () => {
      if (document.visibilityState !== 'visible' || Date.now() - since < 3600000) return;
      since = Date.now();
      for (const name of kept.keys()) aged.add(name);
      asked.clear();
      shown.forEach((load) => load());
    };
    const again = () => broken.forEach((load) => load());
    const clock = setInterval(renew, 60000);
    document.addEventListener('visibilitychange', renew);
    window.addEventListener('online', again);
    return () => { clearInterval(clock); document.removeEventListener('visibilitychange', renew); window.removeEventListener('online', again); };
  }, []);
}

/** Who gets no answer within so many seconds is told, and can try again. */
export const within = (seconds: number) => (typeof AbortSignal !== 'undefined' && 'timeout' in AbortSignal ? AbortSignal.timeout(seconds * 1000) : undefined);
const ask = (name: string, cache?: RequestCache) => fetch(`${address()}/api/${name}`, { signal: within(20), cache });

/** Asks ahead, once, for what the reader is likely to want next. */
export const ahead = (names: string[]) => names.filter((name) => !fresh(name) && !asked.has(name)).forEach(async (name) => {
  asked.add(name);
  try {
    const answer = await ask(name);
    if (!answer.ok) throw new Error(name);
    kept.set(name, await answer.json());
    aged.delete(name);
  } catch { asked.delete(name); }
});

/** Some answers come with the app, so they show at once. The service then brings anything newer. Without a name nothing is asked for. */
export function useApi<T>(name?: 'real' | 'live' | 'local' | 'outages' | 'year' | 'scores' | 'method' | 'daily' | 'record' | `days/${number}` | `letters/${string}`) {
  const known = () => name && (kept.get(name) ?? (saved as Record<string, unknown>)[name]) as T | undefined;
  const [got, setGot] = useState<{ name?: string; data?: T; failed?: boolean }>({});
  const load = useCallback(async () => {
    if (!name || fresh(name)) return;
    setGot((was) => (was.name === name && !was.failed ? was : { name, data: was.name === name ? was.data : undefined }));
    try {
      const read = async (cache?: RequestCache) => {
        const response = await ask(name, cache);
        if (!response.ok) throw new Error(`${name}: ${response.status}`);
        const answer = { ...(saved as Record<string, object>)[name], ...await response.json() }; // one that the browser kept from before an update may lack something
        if (answer.now) answer.now += Number(response.headers?.get('age')) || 0; // how long this copy lay in a store on the way here
        return answer;
      };
      let data = await read();
      if (data.now && Math.abs(data.now - Date.now() / 1000) > 900) data = await read('no-cache'); // the reader's clock is wrong, or the browser brought back a page and its answers from days ago
      if (name.includes('/')) { kept.set(name, data); aged.delete(name); }
      setGot({ name, data });
      broken.delete(load);
      const others = [...broken];
      broken.clear();
      others.forEach((again) => again()); // the connection is back
    } catch {
      broken.add(load);
      setGot((was) => (was.name === name ? { ...was, failed: true } : was));
    }
  }, [name]);
  useEffect(() => {
    load();
    shown.add(load);
    return () => { shown.delete(load); broken.delete(load); };
  }, [load]);
  const mine = got.name === name ? got : {};
  return { data: mine.data ?? (known() || undefined), failed: !!mine.failed, retry: load };
}
