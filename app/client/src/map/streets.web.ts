import { useEffect, useState } from 'react';

import type { Place } from '../places/all';
import { streetOf } from '../places/areas';
import { useTown } from '../street/town';

/** The street of a district, or without one the street of this visit. The old one stays until the new one is here. */
export function useStreet(id: string | undefined, here: boolean): Place | null | undefined {
  const town = useTown(here), [street, setStreet] = useState<{ of: string; place: Place }>();
  useEffect(() => {
    if (!id) return undefined;
    let wanted = true;
    streetOf(id).then((place) => { if (wanted) setStreet({ of: id, place }); }, () => {}); // without a connection, the old one
    return () => { wanted = false; };
  }, [id]);
  return id && street ? street.place : town;
}
