// Which district is open. It also stands in the address, so that a link opens it again, and the browser's Back button leads to the whole city.
import { usePathname } from 'expo-router';
import { useCallback, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Platform } from 'react-native';

import { areaOf } from './areas';

const WEB = Platform.OS === 'web', PATH = '/map';
const asked = () => areaOf(new URLSearchParams(window.location.search).get('area'))?.id;
const own = () => (window.history.state as { opened?: boolean } | null)?.opened === true; // the step before this one is the whole city
function write(id: string | undefined, step: boolean) {
  const address = PATH + (id ? `?area=${id}` : '');
  if (address === window.location.pathname + window.location.search) return;
  const { state } = window.history; // the navigation's own mark stays, so for the navigation this is still one page
  window.history[step ? 'pushState' : 'replaceState'](step ? { ...state, opened: true } : state, '', address);
}

export function useChoice() {
  const [id, setId] = useState<string>(), here = usePathname() === PATH, now = useRef({ id, here }), leaving = useRef(false); // on the way back to the whole city
  useLayoutEffect(() => { now.current = { id, here }; });
  useLayoutEffect(() => { if (WEB && window.location.pathname === PATH) setId(asked()); }, []); // the page is written in advance, without a choice
  useEffect(() => { // Back and Forward within the page are ours, and between pages the navigation's
    if (!WEB) return undefined;
    const pop = (event: PopStateEvent) => {
      leaving.current = false;
      if (window.location.pathname !== PATH) return;
      if (now.current.here) event.stopImmediatePropagation();
      setId(asked());
    };
    window.addEventListener('popstate', pop, { capture: true });
    return () => window.removeEventListener('popstate', pop, { capture: true });
  }, []);
  useEffect(() => { // whoever comes again finds the district that they left, and its address
    if (!WEB || !here) return undefined;
    let tries = 0;
    const later = setInterval(() => { // the navigation writes its own address a moment after the page has come
      if (window.location.pathname === PATH) write(now.current.id, false);
      if ((tries += 1) > 4) clearInterval(later);
    }, 120);
    return () => clearInterval(later);
  }, [here]);
  const open = useCallback((next?: string) => {
    const before = now.current.id;
    if (next === before || leaving.current) return;
    if (WEB && !next && own()) { leaving.current = true; window.history.back(); return; } // the choice follows from there
    setId(next);
    if (WEB) write(next, !before);
  }, []);
  return [areaOf(id), open] as const;
}
