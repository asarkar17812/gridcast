// The place that the street is on this visit. Only the website has the drawings of real places: a phone's app shows the street in plan.ts.
import type { Place } from '../places/all';
import type { Drawn, Ride as Rides } from './town.web';

/** The place. Until it is known there is none, and `null` stands for the street that every version has. */
export const useTown = (_?: boolean): Place | null | undefined => null;
export const useComing = () => undefined as 'on' | 'lost' | undefined;
export const another = () => {};
export const useFront = (..._: unknown[]) => {};
export const Ride = ({ children }: Parameters<typeof Rides>[0]) => children;
export const Drawing = (_: Drawn) => null;
