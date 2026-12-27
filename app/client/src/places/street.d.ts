import type { Place } from './all';

export type Now = {
  hour: number; month: number; before?: number; share?: number; weather: 'normal' | 'hot' | 'storm' | 'snow';
  light: { sky: string; low: string; far: string; on: string; moon: number; lamps: number; homes: number };
};
export function mount(root: HTMLElement, place: Place, options?: { letters?: 'round' | 'plain' }): { set: (now: Now) => void; still: (yes: boolean, at?: number) => void; end: () => void };
