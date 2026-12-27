// What the service in ../api answers. All numbers are in megawatts.
import Constants from 'expo-constants';
import { useCallback, useEffect, useState } from 'react';
import { Platform } from 'react-native';

import saved from './saved.json';

export type Hour = {
  name: string; clock: number; outside: boolean;
  q05: number; q25: number; q50: number; q75: number; q95: number; baseline: number; outcome: number;
};
export type Day = {
  date: string; name: string; title: string; note: string; summary: string; caution: string | null; verdict: string;
  odd: boolean; peak: number; hours: Hour[];
};
export type Examples = { days: Day[] };

type Change = { verdict: string; interval: string };
export type Scores = {
  summary: string;
  groups: (Change & { name: string; operator_mw: number; gridcast_mw: number })[];
  simple_rule: Change; inside_90: number; hottest: { days: number; inside_90: number };
};

export type Entry = { day: string; title: string; made: string; in_time: boolean; checksum: string };
export type Saved = {
  tomorrow: { title: string; made: string | null };
  days: number; last: string | null; missed: number; entries: number; broken: number | null; newest: Entry[];
};

/** The website and its service share an address. While developing, the service runs on the same computer, at port 8000. */
function address() {
  if (process.env.EXPO_PUBLIC_API) return process.env.EXPO_PUBLIC_API;
  if (!__DEV__) return '';
  const computer = Platform.OS === 'web' ? window.location.hostname : Constants.expoConfig?.hostUri?.split(':')[0];
  return `http://${computer ?? 'localhost'}:8000`;
}

/** The examples and the scores come with the app, so they show at once. The service then brings anything newer. */
export function useApi<T>(name: 'examples' | 'scores' | 'record') {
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
