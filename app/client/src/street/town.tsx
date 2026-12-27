// The place that the street is today. Only the website has the drawings of real places: a phone's app shows the street in plan.ts.
import type { Place } from '../places/all';
import type { Drawn } from './town.web';

/** Today's place. Until it is known there is none, and `null` stands for the street that every version has. */
export const useTown = (): Place | null | undefined => null;
export const another = () => {};
export const Drawing = (_: Drawn) => null;
