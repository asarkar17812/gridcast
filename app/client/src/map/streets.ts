import type { Place } from '../places/all';

/** Only the website has the drawings of real places: a phone's app shows the street in street/plan.ts. */
export const useStreet = (_id: string | undefined, _here: boolean): Place | null | undefined => null;
