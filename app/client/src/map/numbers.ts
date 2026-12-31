// The numbers of the map and the colours that stand for them.
import type { Hour } from '../api';
import { mix } from '../street/light';
import type { Area } from './areas';

/** Megawatts for each square mile, because a large district uses more than a small one. A colour stands for each of these numbers, which double
    from one to the next, and between them the colours blend. So the map also shows the smaller changes from hour to hour. */
export const SHADES = [['#3b4b52', 7], ['#74664d', 14], ['#9d7e3f', 28], ['#c69c33', 56], ['#efbd2b', 113], ['#ffe891', 226]] as const;
export const NONE = '#8f9992'; // before there are numbers
const FINE = 4; // steps between two of them
/** The colour of so many megawatts for each square mile. */
export function shadeOf(dense: number) {
  const at = Math.max(0, Math.min(SHADES.length - 1, Math.round(Math.log2(dense / SHADES[0][1]) * FINE) / FINE)), low = Math.min(Math.floor(at), SHADES.length - 2);
  return mix(SHADES[low][0], SHADES[low + 1][0], at - low);
}

/** An estimate has two digits, and no more. */
export function two(value: number) {
  const unit = 10 ** Math.max(0, Math.floor(Math.log10(value)) - 1);
  return Math.round(value / unit) * unit;
}
export const say = (value: number) => (value < 10 ? Math.max(1, Math.round(value)) : two(value)).toLocaleString('en-US');
export const highest = (mw: number[]) => mw.indexOf(Math.max(...mw));
/** When the districts are busiest: how many of them in the two hours that most of them have, and the first and last such hour of the others. */
export function peaks(mw: number[][]) {
  const count = new Map<number, number>();
  for (const each of mw) count.set(highest(each), (count.get(highest(each)) ?? 0) + 1);
  const hours = [...count].sort((a, b) => b[1] - a[1] || a[0] - b[0]), most = hours.slice(0, 2), rest = hours.slice(2).map(([hour]) => hour);
  return { most: most.map(([hour]) => hour).sort((a, b) => a - b), count: most.reduce((sum, [, each]) => sum + each, 0), rest: rest.length ? [Math.min(...rest), Math.max(...rest)] : [] };
}
/** The districts from the densest use to the thinnest. */
export const ranked = (areas: Area[], mw: Record<string, number[]>, hour: number) => areas.filter(({ id }) => mw[id]).sort((a, b) => mw[b.id][hour] / b.sqmi - mw[a.id][hour] / a.sqmi);

const TOPS = [1, 1.2, 1.6, 2, 2.4, 3, 4, 5, 6, 8, 10];
/** The top of a district's own scale: a round number with some room above its highest hour. */
export function topOver(value: number) {
  const unit = 10 ** Math.floor(Math.log10(value * 1.08));
  return Math.round(TOPS.find((top) => top * unit >= value * 1.08)! * unit * 1000) / 1000;
}
/** The numbers on a scale that ends at `top`: two or three round ones in its upper half, where few roofs stand. They are at least `apart` from each
    other, as a part of the scale, so that their lines find room. */
export function marksOf(top: number, apart = 0) {
  const unit = 10 ** Math.floor(Math.log10(top)), all = [2, 1, 0.5, 0.25, 0.2, 0.1].map((step) => Array.from({ length: 12 }, (_, i) => Math.round(i * step * unit * 1000) / 1000).filter((mark) => mark >= top * 0.55 && mark <= top * 0.97));
  const marks = all.find(({ length }) => length > 1)!.reverse();
  return marks.reduce((kept: number[], mark) => (kept.length && kept.at(-1)! - mark < apart * top ? kept : [...kept, mark]), []);
}

export const FULL = 10000;
/** A district's hours in ten thousandths of its scale, so that the street draws all of them alike. Its line is `thick`, because nobody knows how
    wide a band would have to be. */
export const lineOf = (hours: Hour[], mw: number[], top: number, thick = 0): Hour[] => hours.map((hour, i) => {
  const at = (mw[i] / top) * FULL;
  return { ...hour, q05: at - thick, q50: at, q95: at + thick };
});
export const bandOf = (hours: Hour[], top: number): Hour[] => hours.map((hour) => ({ ...hour, q05: (hour.q05 / top) * FULL, q50: (hour.q50 / top) * FULL, q95: (hour.q95 / top) * FULL }));
