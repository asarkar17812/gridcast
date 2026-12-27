// The place that the street is today: one of eleven drawings of the city, which lie in ../places. They are plain outlines that
// a style sheet moves and colours, so they stand in the page as they are, without React.
import { useEffect, useLayoutEffect, useMemo, useRef, useSyncExternalStore } from 'react';

import '../places/drawing.css';

import { load, type Place, placeOn, PLACES } from '../places/all';
import { mount, type Now } from '../places/street';
import { type Light, mix, type Skies, turned } from './light';
import { between, Moment, near } from './moment';
import type { Frame } from './scene';
import { useRuns } from './weather';

let town: Place | null | undefined, asked = -1;
const watchers = new Set<() => void>();
const watch = (tell: () => void) => { watchers.add(tell); return () => { watchers.delete(tell); }; };

function go(to: number) {
  asked = to % PLACES.length;
  const mine = asked, show = (place: Place | null) => { if (mine === asked) { town = place; watchers.forEach((tell) => tell()); } };
  load(PLACES[mine]).then(show, () => { if (!town) show(null); }); // without a connection, the street that every version has
}
if (typeof window !== 'undefined') { // ?place=canal opens that one
  const wish = PLACES.indexOf(new URLSearchParams(window.location.search).get('place') ?? '');
  go(wish < 0 ? placeOn(new Date()) : wish);
}
/** Today's place. Until it is known there is none, and `null` stands for the street that every version has. */
export const useTown = () => useSyncExternalStore(watch, () => town, () => undefined);
export const another = () => go(asked + 1);

const SOFT = 420; // milliseconds in which one place shows through the other
const shown = new Set<string>(); // a place that has been seen is there at once on the next screen

export type Drawn = {
  at: Frame; place: Place; skies: Skies; lights: Light[]; moment: Moment; homes: number[]; still: boolean; here: boolean;
  time?: number; // the clock right now, for the clocks in the drawing, while the picture shows this moment
};

export function Drawing({ at, place, skies, lights, moment, homes, still, here, time }: Drawn) {
  const box = useRef<HTMLDivElement>(null), all = useRef<{ node: HTMLElement; street: ReturnType<typeof mount> }[]>([]);
  const runs = useRuns(), { month, hours } = skies;
  const [year] = useMemo(() => [new Moment(1)], []), months = useRef({ before: month, month });
  const draw = () => {
    const now = moment.at, low = Math.max(0, Math.min(Math.floor(now), lights.length - 1)), high = Math.min(low + 1, lights.length - 1), way = turned(now - low), i = near(now, hours);
    const a = lights[low], b = lights[high], share = (of: (light: Light) => unknown) => (of(a) ? 1 - way : 0) + (of(b) ? way : 0);
    const lies = skies.snow || hours.slice(0, i + 1).some(({ sky }) => sky === 'snow'), { falls } = lights[i];
    const weather: Now['weather'] = falls === 'rain' ? 'storm' : falls === 'snow' || lies ? 'snow' : skies.hot ? 'hot' : 'normal';
    all.current.at(-1)?.street.set({
      hour: time ?? Math.min(hours[low].clock + Math.max(0, Math.min(now - low, 0.99)), 23.99), ...months.current, share: year.at, weather,
      light: { sky: mix(a.sky, b.sky, way), low: mix(a.low, b.low, way), far: mix(a.far, b.far, way), on: mix(a.on, b.on, way), moon: share((light) => light.moon), lamps: share((light) => light.moon || light.bolts), homes: between(homes, now) },
    });
  };
  const latest = useRef(draw);
  latest.current = draw;

  useLayoutEffect(() => { // another place comes in over the one before it
    const node = document.createElement('div'), street = mount(node, place), old = all.current;
    box.current!.append(node);
    all.current = [...old, { node, street }];
    const end = () => { all.current = all.current.filter((each) => !old.includes(each)); old.forEach((each) => { each.street.end(); each.node.remove(); }); };
    const soft = !still && (old.length > 0 || !shown.has(place.id)) ? node.animate([{ opacity: 0 }, { opacity: 1 }], { duration: SOFT, easing: 'ease-out' }) : undefined;
    shown.add(place.id);
    if (soft) soft.onfinish = end;
    else end();
    return () => soft?.finish();
  }, [place]); // eslint-disable-line react-hooks/exhaustive-deps -- a drawing is made once
  useLayoutEffect(() => () => all.current.forEach(({ street, node }) => { street.end(); node.remove(); }), []);

  const { x, y, left } = at.town!;
  useLayoutEffect(() => {
    all.current.at(-1)!.node.style.transform = `translate(${(-left * x).toFixed(2)}px,${(at.street - 440 * y).toFixed(2)}px) scale(${x.toFixed(4)},${y.toFixed(4)})`;
  }, [place, x, y, left, at.street]);
  useEffect(() => { // the leaves turn together with the sky
    const { month: before } = months.current;
    if (before === month) return undefined;
    months.current = { before, month };
    year.still = still;
    year.set(0);
    year.glide(1, 340);
    return () => { year.stop(); months.current = { before: month, month }; };
  }, [month, still, year]);
  useEffect(() => { all.current.forEach(({ street }) => street.still(!runs || !here)); }, [place, runs, here]);
  useLayoutEffect(() => latest.current());
  useEffect(() => { const tell = () => latest.current(), ends = [moment.subscribe(tell), year.subscribe(tell)]; return () => ends.forEach((end) => end()); }, [moment, year]);
  return <div ref={box} style={{ position: 'absolute', inset: 0, overflow: 'hidden' }}/>;
}
