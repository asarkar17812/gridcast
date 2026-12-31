import { useEffect, useState } from 'react';

import { load, type Place } from '../places/all';
import { streetOf } from '../places/areas';

/** The street of a district. The whole city always has the one at Central Park, which is no district. The old street stays until the new one is
    here. Without a connection it stays too, and the city gets the street that every version has. */
export function useStreet(id?: string): Place | null | undefined {
  const [street, setStreet] = useState<{ of: string; place: Place | null }>();
  useEffect(() => {
    let wanted = true;
    const show = (place: Place | null) => { if (wanted) setStreet({ of: id ?? '', place }); };
    (id ? streetOf(id) : load('central')).then(show, () => { if (!id) show(null); });
    return () => { wanted = false; };
  }, [id]);
  return street?.place;
}
