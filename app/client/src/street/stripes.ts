// Light stripes in the yellow band mark a forecast that was made after its day: nobody had it when it would have helped.
import { between } from './moment';

/** Four corners for each stripe, between the band's two edges. Every so many hours one begins at the lower edge, and it reaches the
    upper one as much later. */
export function stripes(low: number[], high: number[], every: number, x: (hour: number) => number, y: (mw: number) => number) {
  const wide = 0.45 * every, on = (edge: number[], hour: number) => `${x(hour).toFixed(2)} ${y(between(edge, hour)).toFixed(1)}`;
  let d = '';
  for (let from = every / 2; from + every + wide < low.length - 1; from += every) {
    d += `M${on(low, from)}L${on(high, from + every)}L${on(high, from + every + wide)}L${on(low, from + wide)}Z`;
  }
  return d;
}
