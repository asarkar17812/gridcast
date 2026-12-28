// What the service in ../api answers. All numbers are in megawatts.
import Constants from 'expo-constants';
import { useCallback, useEffect, useState } from 'react';
import { Platform } from 'react-native';

import saved from './saved.json';
import type { Weather } from './street/light';

export type Hour = {
  name: string; clock: number;
  q05: number; q25: number; q50: number; q75: number; q95: number;
  baseline?: number; outcome?: number; outside?: boolean; // on the made-up days
  start?: number; degrees?: number; sky?: Weather; words?: string; // on the live page. The start is in seconds since 1970
};
export type Day = {
  date: string; month: number; hot: boolean; name: string; title: string; note: string; caution: string | null; busy: number | null; verdict: string;
  sunrise: number; sunset: number; storm: { clock: number; text: string } | null; // by the clock
  odd: boolean; peak: number; worst: number; hours: Hour[]; // peak and worst count from the first hour
};
export type Examples = { days: Day[] };

export type LiveDay = { date: string; month: number; hot: boolean; title: string; weekday: string; sunrise: number; sunset: number; peak: number; hours: Hour[];
  made: string | null; busy: number | null }; // made: when Gridcast forecast it, or null for a rough estimate. busy: as on the example days
/** `next` says when tomorrow's forecast comes, as long as it isn't there. `rough` explains today's estimate, if there is one, and `until` its data. */
export type Live = { days: LiveDay[]; next: string | null; rough: string | null; until: string | null };

/** Past weekdays of one month with the same weather, averaged. Each list has a number for each hour from midnight on. */
export type Typical = {
  kind: 'normal' | 'hot' | 'stormy' | 'snowy'; name: string; title: string; lead: string; note: string; days: number; high: number; peak: number;
  all: boolean; // of few days the band holds all, and has no narrower one in it
  q05: number[]; q25?: number[]; q50: number[]; q75?: number[]; q95: number[];
};
export type Month = { month: number; name: string; sunrise: number; sunset: number; kinds: Typical[]; missing: string }; // the normal kind comes first. `missing` names the ones it hardly ever has
/** What appliances use and cost. A share is of the hungriest one's use. `coolers` says how many air conditioners one megawatt runs. */
export type Home = { rows: { key: string; name: string; use: string; share: number; kwh: string; day: string; month: string }[]; cents: number; coolers: string; city: string };
export type Year = { months: Month[]; busiest: string; night: string; since: number; until: string; home: Home };

type Change = { verdict: string; interval: string };
/** How far off both were in one month, in megawatts. */
export type Missed = { name: string; gridcast: number; operator: number };
export type Scores = {
  summary: string;
  groups: (Change & { name: string; operator_mw: number; simple_mw: number; gridcast_mw: number })[];
  simple_mw: number; // the simple rule's average miss
  months: { rows: Missed[]; words: string; note: string };
  simple_rule: Change; hottest: { days: number; inside_90: number };
};

/** For technical readers. A cut against the simple rule has its middle and its 95% interval, in percent. */
type Part = { name: string; adds: number[] };
type Cuts = { miss: number[]; loss: number[] };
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
};

/** The 2027 test so far. A day that doesn't count says why, and has no numbers. */
export type DailyDay = { day: string; title: string; counts: boolean; why: string | null; gridcast: number | null; operator: number | null; simple_rule: number | null };
export type Daily = { words: string; so_far: { gridcast: number; operator: number; simple_rule: number; days: number } | null; days: DailyDay[] };

export type Entry = { day: string; title: string; made: string; in_time: boolean; checksum: string; hours: number; sunrise: number; sunset: number; // hours from the day's midnight
  public: Published | null };
/** The numbers of a forecast on GitHub: when they were put there, and the low end, the middle and the high end of each hour. */
export type Published = { when: string; in_time: boolean; file: string; hours: [number, number, number][]; peak: string };
export type Saved = {
  tomorrow: { title: string; made: string | null };
  days: number; missed: number; entries: number; broken: number | null; newest: Entry[];
};

/** The website and its service share an address. While developing, the service runs on the same computer, at port 8000. */
function address() {
  if (process.env.EXPO_PUBLIC_API) return process.env.EXPO_PUBLIC_API;
  if (!__DEV__) return '';
  const computer = Platform.OS === 'web' ? window.location.hostname : Constants.expoConfig?.hostUri?.split(':')[0];
  return `http://${computer ?? 'localhost'}:8000`;
}

/** The examples and the scores come with the app, so they show at once. The service then brings anything newer. */
export function useApi<T>(name: 'examples' | 'live' | 'year' | 'scores' | 'method' | 'daily' | 'record') {
  const [data, setData] = useState((saved as Record<string, unknown>)[name] as T | undefined);
  const [failed, setFailed] = useState(false);
  const load = useCallback(async () => {
    setFailed(false);
    try {
      const response = await fetch(`${address()}/api/${name}`);
      if (!response.ok) throw new Error(`${name}: ${response.status}`);
      setData(await response.json());
    } catch {
      setFailed(true);
    }
  }, [name]);
  useEffect(() => { load(); }, [load]);
  return { data, failed, retry: load };
}
