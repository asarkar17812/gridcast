// The light on the map. By day the water is a deep blue and the land around the districts a dull green, by night both are darker. They are
// always darker than the districts with much use, and white words can be read on them. The districts' own colours never change with the hour.
import { brightness, type Light, mix, turned } from '../street/light';

export type Ground = { water: string; shoal: string; land: string; park: string; tree: string; tar: string; deck: string };
const NIGHT: Ground = { water: '#12333c', shoal: '#1c434b', land: '#203c39', park: '#28513f', tree: '#1b3b2d', tar: '#33474a', deck: '#9fb0aa' };
const DAY: Ground = { water: '#2c6a83', shoal: '#3c7d95', land: '#41695e', park: '#558c5c', tree: '#38683f', tar: '#66787a', deck: '#f7f4e6' };
const DARK = 0.19; // how bright the night's light is

const made = new Map<number, Ground>();
/** The ground in a light, which dayAt gives. The same one is the same object. */
export function groundOf(day: number): Ground {
  const old = made.get(day);
  if (old) return old;
  const next = Object.fromEntries((Object.keys(DAY) as (keyof Ground)[]).map((name) => [name, mix(NIGHT[name], DAY[name], day)])) as Ground;
  made.set(day, next);
  return next;
}
/** How much of the day's light there is at this moment, from 0 to 1 in fiftieths. */
export function dayAt(lights: Light[], at: number) {
  const low = Math.max(0, Math.min(Math.floor(at), lights.length - 1)), [a, b] = [low, Math.min(low + 1, lights.length - 1)].map((i) => brightness(lights[i].on));
  return Math.round(50 * Math.max(0, Math.min(1, (a + (b - a) * turned(at - low) - DARK) / (0.9 - DARK)))) / 50;
}
