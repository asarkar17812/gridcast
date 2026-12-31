// The moment that the picture shows, counted in hours from the first one. It glides between the hours, and only the parts of
// the picture that depend on it draw again.
import { useEffect, useState, useSyncExternalStore } from 'react';
import { AccessibilityInfo } from 'react-native';

import { keep, kept } from './keep';

export const WALK = 320; // milliseconds from one screen to the next
export const ease = (part: number) => (part < 0.5 ? 4 * part ** 3 : 1 - (2 - 2 * part) ** 3 / 2);

export class Moment {
  at: number;
  still = false; // the reader asked for less movement
  private watchers = new Set<() => void>();
  private frame = 0;
  private goal?: number; // the place that it closes in on
  private end?: number; // where the path that it follows ends

  constructor(at: number) { this.at = at; }

  subscribe = (tell: () => void) => {
    this.watchers.add(tell);
    return () => { this.watchers.delete(tell); };
  };

  private show(at: number) {
    this.at = at;
    this.watchers.forEach((tell) => tell());
  }

  stop() {
    cancelAnimationFrame(this.frame);
    this.frame = 0;
    this.goal = this.end = undefined;
  }

  get moving() { return this.frame !== 0; }

  /** Where it is going, or where it is. */
  get bound() { return this.goal ?? this.end ?? this.at; }

  set(at: number) {
    this.stop();
    if (at !== this.at) this.show(at);
  }

  /** Close in on a place that may change on the way, as with a finger or a key that is held down. */
  follow(goal: number) {
    if (this.still) return this.set(goal);
    const going = this.goal !== undefined;
    if (!going) this.stop();
    this.goal = goal;
    if (going) return undefined;
    let last: number | undefined;
    const step = (now: number) => {
      const left = this.goal! - this.at, part = 1 - Math.exp(-(last === undefined ? 16 : now - last) / 55);
      last = now;
      if (Math.abs(left) < 0.01) return this.set(this.goal!);
      this.show(this.at + left * part);
      this.frame = requestAnimationFrame(step);
      return undefined;
    };
    this.frame = requestAnimationFrame(step);
    return undefined;
  }

  /** Move there within some milliseconds. */
  glide(to: number, duration = 260, done?: () => void) {
    const from = this.at;
    this.run((passed) => from + (to - from) * ease(Math.min(1, passed / duration)), duration, to, done);
  }

  /** Follow a path in time, which ends at `to`. */
  run(path: (passed: number) => number, duration: number, to: number, done?: () => void) {
    this.stop();
    if (this.still || duration <= 0) {
      this.show(to);
      done?.();
      return;
    }
    this.end = to;
    let begun: number | undefined;
    const step = (now: number) => {
      begun ??= now;
      const passed = now - begun;
      this.show(passed < duration ? path(passed) : to);
      if (passed < duration) this.frame = requestAnimationFrame(step);
      else { this.stop(); done?.(); }
    };
    this.frame = requestAnimationFrame(step);
  }
}

/** What a part of the picture needs to know about the moment: a number or a text. It draws again only when that changes. */
export function useMoment<Value extends string | number | boolean>(moment: Moment, pick: (at: number) => Value) {
  const now = () => pick(moment.at);
  return useSyncExternalStore(moment.subscribe, now, now);
}

/** Does the reader's device ask for less movement? */
function useLess() {
  const [less, setLess] = useState(false);
  useEffect(() => {
    AccessibilityInfo.isReduceMotionEnabled().then(setLess, () => {});
    const watch = AccessibilityInfo.addEventListener('reduceMotionChanged', setLess);
    return () => watch?.remove();
  }, []);
  return less;
}

// One switch for all pictures. The street moves from the start, except for who asked their device for less movement. If they
// let it move here, that holds for their next visits too.
let wish: boolean | undefined = kept('moves') ? true : undefined;
const watchers = new Set<() => void>();
const watch = (tell: () => void) => { watchers.add(tell); return () => { watchers.delete(tell); }; };
const useWish = () => useSyncExternalStore(watch, () => wish, () => undefined);
export function letRun(yes: boolean) {
  wish = yes;
  keep('moves', yes ? 'yes' : undefined);
  watchers.forEach((tell) => tell());
}

/** Does the street move by itself? */
export function useRuns() {
  const less = useLess();
  return useWish() ?? !less;
}

/** Should what answers the reader do so without movement? */
export function useStill() {
  const less = useLess();
  return useWish() !== true && less;
}

/** The hour that the street showed last. The next picture of it goes on from there. */
export const last: { clock?: number } = {};

/** The month and the hour in New York, wherever the reader is. */
export function newYork() {
  const [month, , clock] = new Date().toLocaleString('en-US', { timeZone: 'America/New_York', month: 'numeric', day: 'numeric', hour: 'numeric', hourCycle: 'h23' }).split(/\D+/).map(Number);
  return { month: month || 6, clock: clock || 0 };
}

/** The date there, such as 2026-12-31. */
export const dateOf = (seconds: number) => {
  const [month, day, year] = new Date(seconds * 1000).toLocaleString('en-US', { timeZone: 'America/New_York', year: 'numeric', month: '2-digit', day: '2-digit' }).split(/\D+/);
  return `${year}-${month}-${day}`;
};

/** Which hour is this moment closest to? */
export const near = (at: number, hours: unknown[]) => Math.max(0, Math.min(Math.round(at), hours.length - 1));

/** The number between two hours. */
export function between(values: number[], at: number) {
  const low = Math.max(0, Math.min(Math.floor(at), values.length - 1)), high = Math.min(low + 1, values.length - 1);
  return values[low] + (values[high] - values[low]) * Math.max(0, Math.min(1, at - low));
}
