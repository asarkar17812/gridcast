// The light on the map: water has the colour of the sky, and what isn't a district follows the hour. The districts' own colours never change with it.
import { PAPER } from '../theme';
import { inkOn, type Light, lit, mix, topOf, turned } from '../street/light';

export type Ground = { water: string; shoal: string; land: string; park: string; tree: string; tar: string; deck: string; ink: string };
const LAND = '#d9dac9', PARK = '#b3cb9a', TREE = '#6f9a58', TAR = '#c6c9c0';

const made = new Map<string, Ground>();
/** The ground in a light, which keyAt gives. The same one is the same object. */
export function groundOf(key: string): Ground {
  const old = made.get(key);
  if (old) return old;
  const [water, on] = key.split(' '), ink = inkOn(water), dark = ink === PAPER, shade = (color: string, of: string) => lit(color, { on: of } as Light);
  const by = (color: string, far: number) => (dark ? mix(shade(color, on), water, far) : shade(color, mix(on, '#ffffff', 0.4)));
  const next = { water, ink, shoal: mix(water, '#ffffff', dark ? 0.09 : 0.26), land: by(LAND, 0.78), park: by(PARK, 0.62), tree: by(TREE, 0.4), tar: by(TAR, 0.72), deck: by(PAPER, 0.1) };
  if (made.size > 400) made.clear();
  made.set(key, next);
  return next;
}
/** The light at this moment, between that of two hours: the colour of the sky, and what it throws on the ground. */
export function keyAt(lights: Light[], at: number) {
  const low = Math.max(0, Math.min(Math.floor(at), lights.length - 1)), a = lights[low], b = lights[Math.min(low + 1, lights.length - 1)], way = turned(at - low);
  return `${mix(topOf(a), topOf(b), way)} ${mix(a.on, b.on, way)}`;
}
