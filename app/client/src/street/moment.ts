// The moment that the picture shows, counted in hours from the first one. It glides between the hours, and only the parts of
// the picture that depend on it draw again.
import { useEffect, useState, useSyncExternalStore } from 'react';
import { AccessibilityInfo } from 'react-native';

const ease = (part: number) => (part < 0.5 ? 4 * part ** 3 : 1 - (2 - 2 * part) ** 3 / 2);

export class Moment {
  at: number;
  still = false; // the reader asked for less movement
  private watchers = new Set<() => void>();
  private frame = 0;

  constructor(at: number) { this.at = at; }

  subscribe = (tell: () => void) => {
    this.watchers.add(tell);
    return () => { this.watchers.delete(tell); };
  };

  private show(at: number) {
    this.at = at;
    this.watchers.forEach((tell) => tell());
  }

  stop() { cancelAnimationFrame(this.frame); }

  set(at: number) {
    this.stop();
    if (at !== this.at) this.show(at);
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
    let begun: number | undefined;
    const step = (now: number) => {
      begun ??= now;
      const passed = now - begun;
      this.show(passed < duration ? path(passed) : to);
      if (passed < duration) this.frame = requestAnimationFrame(step);
      else done?.();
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
export function useStill() {
  const [still, setStill] = useState(false);
  useEffect(() => {
    AccessibilityInfo.isReduceMotionEnabled().then(setStill, () => {});
    const watch = AccessibilityInfo.addEventListener('reduceMotionChanged', setStill);
    return () => watch?.remove();
  }, []);
  return still;
}

/** The number between two hours. */
export function between(values: number[], at: number) {
  const low = Math.max(0, Math.min(Math.floor(at), values.length - 1)), high = Math.min(low + 1, values.length - 1);
  return values[low] + (values[high] - values[low]) * Math.max(0, Math.min(1, at - low));
}
