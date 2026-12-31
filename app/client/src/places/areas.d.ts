import type { Place } from './all';
export function streetOf(id: string): Promise<Place>;
/** A street from the kinds of buildings in mix.json, by district() in places/district.js. */
export function put(district: (area: object) => Place, id: string, area: object): Place;
