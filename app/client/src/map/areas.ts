// The 59 community districts of New York City, and the parks, airports and beaches between them, which have no number of their own. The
// shapes come from NYC Open Data (5crt-au7u), made simpler. All places are in units of the map, which is 1,000 wide.
import data from './areas.json';

export type Shape = { id: string; name: string; path: string; at: number[]; box: number[] }; // at: its middle, and how far the edge is from it. box: left, top, right, bottom
export type Area = Shape & { borough: string; sqmi: number; hoods: string[]; next: string[] }; // the neighborhoods in it, and the districts beside it
export const AREAS: Area[] = data.areas, OTHERS: Shape[] = data.others, AROUND = data.around;
export const WIDTH = 1000, HEIGHT = 987;
export const BOROUGHS = ['Manhattan', 'Bronx', 'Brooklyn', 'Queens', 'Staten Island'];

const known = new Map(AREAS.map((area) => [area.id, area])), others = new Map(OTHERS.map((shape) => [shape.id, shape]));
export const areaOf = (id?: string | null) => (id ? known.get(id) : undefined);
export const otherOf = (id?: string | null) => (id ? others.get(id) : undefined);
export const boroughOf = ({ borough }: Area) => (borough === 'Bronx' ? 'the Bronx' : borough);
/** "Midtown" for "Midtown, Midtown South", where there is little room. */
export const short = ({ name }: Shape) => name.split(',')[0];

type Point = [number, number];
const outlines = new Map<string, Point[][]>();
/** The corners of a shape, ring by ring. */
export function ringsOf({ id, path }: Shape) {
  const old = outlines.get(id);
  if (old) return old;
  const rings = path.split('M').filter(Boolean).map((ring) => ring.replace('Z', '').split('L').map((point) => point.trim().split(/[ ,]+/).map(Number) as Point));
  outlines.set(id, rings);
  return rings;
}
export function inside([x, y]: Point, rings: Point[][]) {
  let within = false;
  for (const ring of rings) for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [a, b] = ring[i], [c, d] = ring[j];
    if (b > y !== d > y && x < ((c - a) * (y - b)) / (d - b) + a) within = !within;
  }
  return within;
}
function distance([x, y]: Point, rings: Point[][]) {
  let least = Infinity;
  for (const ring of rings) for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [a, b] = ring[i], [c, d] = ring[j], long = (c - a) ** 2 + (d - b) ** 2, part = long ? Math.max(0, Math.min(1, ((x - a) * (c - a) + (y - b) * (d - b)) / long)) : 0;
    least = Math.min(least, Math.hypot(a + part * (c - a) - x, b + part * (d - b) - y));
  }
  return least;
}
const beside = ({ box: [l, t, r, b] }: Shape, [x, y]: Point, far: number) => x >= l - far && x <= r + far && y >= t - far && y <= b + far;

/** What a finger or a mouse is on. A district that is closer than `reach` counts too, because some are smaller than a finger. */
export function under(point: Point, reach: number, parks: boolean) {
  const on = AREAS.find((area) => beside(area, point, 0) && inside(point, ringsOf(area))) ?? (parks ? OTHERS.find((shape) => beside(shape, point, 0) && inside(point, ringsOf(shape))) : undefined);
  if (on) return on.id;
  const close = AREAS.filter((area) => beside(area, point, reach)).map((area) => [area.id, distance(point, ringsOf(area))] as const).filter(([, far]) => far <= reach).sort((a, b) => a[1] - b[1]);
  return close[0]?.[0];
}

/** The district that an arrow key leads to: the least way along it, where a step aside counts twice. */
export function toward(id: string, [dx, dy]: Point) {
  const from = areaOf(id)!, ways = AREAS.filter((area) => area !== from).map((area) => {
    const x = area.at[0] - from.at[0], y = area.at[1] - from.at[1], along = x * dx + y * dy, aside = Math.abs(x * dy - y * dx);
    return { area, along, aside, cost: along + 2 * aside };
  }).filter(({ along, aside }) => along > 2 && aside <= along * 1.75).sort((a, b) => a.cost - b.cost);
  return ways[0]?.area.id;
}

const plain = (text: string) => text.toLowerCase().normalize('NFD').replace(/[^a-z0-9 ]+/g, (sign) => (/[-,./]/.test(sign) ? ' ' : '')).replace(/\bsaint\b/g, 'st').replace(/ +/g, ' ').trim();
const NAMES = AREAS.flatMap((area) => [...area.name.split(', ').map((name, i) => ({ name, area, own: i })),
  ...area.hoods.flatMap((hood) => hood.replace(/ \(.*\)/, '').split('-')).filter((name) => !area.name.includes(name)).map((name) => ({ name, area, own: 9 }))]);
export type Found = { area: Area; name?: string }; // the neighborhood that was asked for, if the district isn't called that
/** Districts for what somebody types, by their own names first and then by their neighborhoods. */
export function find(text: string): Found[] {
  const wish = plain(text), seen = new Set<string>();
  if (wish.length < 2) return [];
  const asked = wish.split(' '), from = (words: string[], at: number) => asked.every((word, i) => words[at + i]?.startsWith(word)); // "bed stuy" is Bedford-Stuyvesant
  return NAMES.map(({ name, area, own }) => { const words = plain(name).split(' ').filter(Boolean), at = words.findIndex((_, i) => from(words, i)); return { area, name: own === 9 ? name : undefined, rank: (at < 0 ? 90 : at ? 10 : 0) + own }; })
    .filter(({ rank }) => rank < 60).sort((a, b) => a.rank - b.rank).filter(({ area }) => !seen.has(area.id) && seen.add(area.id)).slice(0, 5);
}

/** The neighborhoods of a district, each once. The city's list joins some with hyphens. */
export const hoodsOf = ({ hoods }: Area) => [...new Set(hoods.flatMap((hood) => hood.replace(/ \(.*?\)/g, '').split(/(?<!Bedford|Co)-/)))];
