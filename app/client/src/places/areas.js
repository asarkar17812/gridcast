// The street of each community district: a drawing of a real place where there is one in it, and otherwise one that is put together
// from the kinds of buildings that stand there (places/district.js). mix.json has each kind's share of the floor space and its floors.
import { load } from './all.js';

const OWN = { 101: 'fidi', 102: 'canal', 105: 'penn', 204: 'bronx', 302: 'promenade', 306: 'prospect', 403: 'jackson', 501: 'george' };
const made = new Map();
export const put = (district, id, { skyline, mix, ...area }) => ({ ...district({ id, ...area, mix: Object.fromEntries(Object.entries(mix).map(([kind, [floorarea, floors]]) => [kind, { floorarea, floors }])) }), skyline });

export async function streetOf(id) {
  if (OWN[id]) return load(OWN[id]);
  if (!made.has(id)) {
    const [{ district }, { default: all }] = await Promise.all([import('./places/district.js'), import('./mix.json')]);
    made.set(id, put(district, id, all[id]));
  }
  return made.get(id);
}
