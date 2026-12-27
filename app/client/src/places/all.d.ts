type Box = { x: number; up: number; w: number; h: number; hangs?: boolean }; // in units of the drawing, `up` from the street
export type Place = {
  id: string; name: string; where: string; draw: () => string;
  board: Box; small: Box; // where the billboard goes, on a wide screen and on a phone
  crop: number; // the left edge of the 527 units that a phone shows
  skyline: number[];
  text: string; more?: string; // what there is to see, and what only a wide screen shows
  flock?: Box; // where birds circle
};
export const PLACES: string[];
export const LONGEST: Pick<Place, 'name' | 'where' | 'text'>;
export const SKYLINES: Record<string, number[]>;
export function anyBut(id: string | null, roll?: () => number): number;
export function load(id: string): Promise<Place>;
