// The numbers of the map and the colours that stand for them.
import type { Hour } from '../api';
import type { Area } from './areas';

/** Megawatts for each square mile, because a large district uses more than a small one. Each colour begins at twice the last one's number. */
export const LIMITS = [10, 20, 40, 80, 160];
export const SHADES = ['#3f5054', '#74664d', '#9d7e3f', '#c69c33', '#efbd2b', '#ffe891'];
export const shadeOf = (dense: number) => LIMITS.filter((limit) => dense >= limit).length;

/** An estimate has two digits, and no more. */
export function two(value: number) {
  const unit = 10 ** Math.max(0, Math.floor(Math.log10(value)) - 1);
  return Math.round(value / unit) * unit;
}
export const say = (value: number) => (value < 10 ? value.toFixed(1) : two(value).toLocaleString('en-US'));
export const highest = (mw: number[]) => mw.indexOf(Math.max(...mw));
/** Within 3% of the most that this district uses in any hour of the day. */
export const busy = (mw: number[], hour: number) => mw[hour] >= 0.97 * Math.max(...mw);
export const against = (one: number, other: number, name: string) => {
  const apart = Math.round((two(one) - two(other)) * 10) / 10;
  return apart ? `${Math.abs(apart).toLocaleString('en-US')} MW ${apart > 0 ? 'more' : 'less'} than ${name}` : `About as much as ${name}`;
};
/** The districts from the densest use to the thinnest. */
export const ranked = (areas: Area[], mw: Record<string, number[]>, hour: number) => areas.filter(({ id }) => mw[id]).sort((a, b) => mw[b.id][hour] / b.sqmi - mw[a.id][hour] / a.sqmi);

const TOPS = [1, 1.2, 1.6, 2, 2.4, 3, 4, 5, 6, 8, 10];
/** The top of a district's own scale: a round number with some room above its highest hour. */
export function topOver(value: number) {
  const unit = 10 ** Math.floor(Math.log10(value * 1.08));
  return Math.round(TOPS.find((top) => top * unit >= value * 1.08)! * unit * 1000) / 1000;
}
/** The numbers on a scale that ends at `top`: two or three round ones in its upper half, where few roofs stand. */
export function marksOf(top: number) {
  const unit = 10 ** Math.floor(Math.log10(top)), all = [2, 1, 0.5, 0.25, 0.2, 0.1].map((step) => Array.from({ length: 12 }, (_, i) => Math.round(i * step * unit * 1000) / 1000).filter((mark) => mark >= top * 0.55 && mark <= top * 0.97));
  return all.find(({ length }) => length > 1)!.reverse();
}

export const FULL = 10000;
/** A district's hours in ten thousandths of its scale, so that the street draws all of them alike. Its line is `thick`, because nobody knows how
    wide a band would have to be. */
export const lineOf = (hours: Hour[], mw: number[], top: number, thick = 0): Hour[] => hours.map((hour, i) => {
  const at = (mw[i] / top) * FULL;
  return { ...hour, q05: at - thick, q50: at, q95: at + thick };
});
export const bandOf = (hours: Hour[], top: number): Hour[] => hours.map((hour) => ({ ...hour, q05: (hour.q05 / top) * FULL, q50: (hour.q50 / top) * FULL, q95: (hour.q95 / top) * FULL }));
