import { useSyncExternalStore } from 'react';

/** The district that a mouse, a finger or the keyboard is on. Only what shows it draws again when it changes. */
export class Hover {
  id?: string;
  by?: 'mouse' | 'finger' | 'keys';
  private watchers = new Set<() => void>();
  subscribe = (tell: () => void) => { this.watchers.add(tell); return () => { this.watchers.delete(tell); }; };
  set(id?: string, by?: Hover['by']) {
    if (id === this.id && by === this.by) return;
    this.id = id;
    this.by = id ? by : undefined;
    this.watchers.forEach((tell) => tell());
  }
}
export const useHover = <Value extends string | boolean | undefined>(hover: Hover, pick: (hover: Hover) => Value) => useSyncExternalStore(hover.subscribe, () => pick(hover), () => undefined as Value);
