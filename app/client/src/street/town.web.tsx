// The place that the street is on this visit: one of eleven drawings of the city, which lie in ../places. They are plain outlines that
// a style sheet moves and colours, so they stand in the page as they are, without React.
import { type ReactNode, useEffect, useLayoutEffect, useMemo, useRef, useState, useSyncExternalStore } from 'react';
import { StyleSheet, View, type ViewInstance } from 'react-native';

import '../places/drawing.css';

import { anyBut, load, type Place, PLACES } from '../places/all';
import { mount, type Now } from '../places/street';
import { type Light, mix, type Skies, turned } from './light';
import { between, Moment, near, useRuns, WALK } from './moment';
import { keep, kept } from './keep';
import type { Frame } from './scene';

let town: Place | null | undefined, asked = -1;
const watchers = new Set<() => void>();
const watch = (tell: () => void) => { watchers.add(tell); return () => { watchers.delete(tell); }; };

function go(to: number) {
  asked = to % PLACES.length;
  keep('place', PLACES[asked]); // so that the next visit begins somewhere else
  const mine = asked, show = (place: Place | null) => { if (mine === asked) { town = place; watchers.forEach((tell) => tell()); } };
  load(PLACES[mine]).then(show, () => { if (!town) show(null); }); // without a connection, the street that every version has
}
if (typeof window !== 'undefined') { // ?place=canal opens that one
  const wish = PLACES.indexOf(new URLSearchParams(window.location.search).get('place') ?? '');
  go(wish < 0 ? anyBut(kept('place')) : wish);
}

let moved = 0, since: number | undefined; // milliseconds: all drawings keep the same time, which stands still while none of them is in sight. So the street goes on where it was
const beat = () => moved + (since === undefined ? 0 : performance.now() - since);
function run(yes: boolean) {
  if (yes === (since !== undefined)) return;
  moved = beat();
  since = yes ? performance.now() : undefined;
}

// Only the street in front of the reader moves, and only once the page has changed: for some browsers, two streets full of
// people that glide over each other are too much.
const streets = new Map<Moment, (still: boolean) => void>(); // each picture has its own moment
let front: Moment | undefined, wait: ReturnType<typeof setTimeout> | undefined, was: string | undefined, may = true, due = false;
function soon() {
  if (due) return;
  due = true;
  queueMicrotask(() => {
    due = false;
    run(may && front !== undefined && wait === undefined);
    streets.forEach((hold, moment) => hold(since === undefined || moment !== front));
  });
}
export function useFront(path: string, moment: Moment, here: boolean) {
  const runs = useRuns();
  useLayoutEffect(() => { may = runs; soon(); }, [runs]);
  useLayoutEffect(() => {
    if (!here) return undefined;
    front = moment;
    if (was && was !== path) wait = setTimeout(() => { wait = undefined; soon(); }, WALK);
    was = path;
    soon();
    return () => { clearTimeout(wait); wait = front = undefined; soon(); };
  }, [here, path, moment]);
}

type Coming = 'on' | 'lost' | undefined;
let coming: Coming; // the place that somebody asked for last: on its way, or it didn't load
export const useComing = () => useSyncExternalStore(watch, () => coming, () => undefined);
export function another() {
  go(asked + 1);
  const mine = asked, tell = (now: Coming) => { if (mine === asked) { coming = now; watchers.forEach((each) => each()); } };
  tell('on');
  load(PLACES[mine]).then(() => tell(undefined), () => tell('lost'));
}

/** The place. Until it is known there is none, and `null` stands for the street that every version has. A screen that is out of
    sight follows once the street is quiet, so that only one of them has to draw at a time. */
export function useTown(here = true) {
  const now = useSyncExternalStore(watch, () => town, () => undefined), [seen, setSeen] = useState(now);
  if (here && seen !== now) setSeen(now);
  useEffect(() => {
    if (here) return undefined;
    const later = setTimeout(() => setSeen(now), 1800);
    return () => clearTimeout(later);
  }, [here, now]);
  return here ? now : seen;
}

const SOFT = 420; // milliseconds in which the first place appears
const shown = new Set<string>(); // a place that has been seen is there at once on the next screen

// Another place comes as if seen from a train: one street follows the other, and what stands far behind them passes more slowly.
// The browser moves both by itself, as pictures that it has already drawn.
const FAR = 0.35; // the share of the way that the far houses stay behind
const lasts = (width: number) => Math.min(750 + width * 0.3, 1400); // a wide screen has further to go
const curve = (lean = 0) => `cubic-bezier(0.33, ${lean.toFixed(3)}, 0.5, 1)`;

/** What stands on the roofs of a place but belongs to the numbers. It stays in sight and glides to its next roof while the street
    passes. Without a place to stand it only waits until the street is there. */
export function Ride({ of, x, y, width, still, open, children }: { of?: string; x?: number; y?: number; width: number; still: boolean; open?: boolean; children: ReactNode }) {
  const box = useRef<ViewInstance>(null), was = useRef({ of, x, y, still });
  useLayoutEffect(() => {
    const before = was.current;
    was.current = { of, x, y, still };
    if (!before.of || before.of === of || still || before.still) return;
    const node = box.current as unknown as HTMLElement, { m41, m42 } = new DOMMatrix(getComputedStyle(node).transform); // it may still be on its way
    const aside = (before.x ?? 0) - (x ?? 0) + m41, up = (before.y ?? 0) - (y ?? 0) + m42;
    node.getAnimations().forEach((each) => each.cancel());
    if (x === undefined) node.animate([{ opacity: 0 }, { opacity: 0, offset: 0.7 }, { opacity: 1 }], lasts(width));
    else if (aside || up) node.animate([{ transform: `translate(${aside}px, ${up}px)` }, { transform: 'none' }], { duration: lasts(width), easing: curve() });
  }, [of, x, y, width, still]);
  return <View ref={box} pointerEvents={open ? 'box-none' : 'none'} style={StyleSheet.absoluteFill}>{children}</View>;
}

type Stop = { at: number; pane: HTMLElement; node: HTMLElement; street: ReturnType<typeof mount> }; // one place, and which one it is along the way
const leave = ({ pane, street }: Stop) => { street.end(); pane.remove(); };

export type Drawn = {
  at: Frame; place: Place; skies: Skies; lights: Light[]; moment: Moment; homes: number[]; still: boolean; here: boolean;
  time?: number; // the clock right now, for the clocks in the drawing, while the picture shows this moment
};

export function Drawing({ at, place, skies, lights, moment, homes, still, here, time }: Drawn) {
  const box = useRef<HTMLDivElement>(null), all = useRef<Stop[]>([]), ride = useRef<{ from: number; to: number; moves: Animation[] }>(undefined), seen = useRef(here);
  const { month, hours } = skies;
  const [year] = useMemo(() => [new Moment(1)], []), months = useRef({ before: month, month });
  const draw = () => {
    const now = moment.at, end = Math.min(lights.length, hours.length) - 1; // while one day turns into another, they can differ by the hour of a clock change
    const low = Math.max(0, Math.min(Math.floor(now), end)), high = Math.min(low + 1, end), way = turned(now - low), i = near(now, hours);
    const a = lights[low], b = lights[high], share = (of: (light: Light) => unknown) => (of(a) ? 1 - way : 0) + (of(b) ? way : 0);
    const lies = skies.snow || hours.slice(0, i + 1).some(({ sky }) => sky === 'snow'), { falls } = lights[i];
    const weather: Now['weather'] = falls === 'rain' ? 'storm' : falls === 'snow' || lies ? 'snow' : skies.hot ? 'hot' : 'normal';
    const at: Now = {
      hour: time ?? Math.min(hours[low].clock + Math.max(0, Math.min(now - low, 0.99)), 23.99), ...months.current, share: year.at, weather,
      light: { sky: mix(a.sky, b.sky, way), low: mix(a.low, b.low, way), far: mix(a.far, b.far, way), on: mix(a.on, b.on, way), moon: share((light) => light.moon), lamps: share((light) => light.moon || light.bolts), homes: between(homes, now) },
    };
    all.current.forEach(({ street }) => street.set(at));
  };
  const latest = useRef(draw);
  latest.current = draw;

  useLayoutEffect(() => {
    const old = all.current, on = ride.current, move = on?.moves[0], part = () => move?.effect?.getComputedTiming().progress ?? 1;
    let now = old.at(-1)?.at ?? 0, speed = 0; // where the ride is right now, and how fast: it goes on from there
    if (on) {
      now = on.from + (on.to - on.from) * part();
      move!.currentTime = Number(move!.currentTime ?? 0) + 8;
      speed = (on.from + (on.to - on.from) * part() - now) / 8;
    }
    const rides = old.length > 0 && !still && here && seen.current, stay = rides ? old.filter((each) => Math.abs(each.at - now) < 1) : [];
    old.filter((each) => !stay.includes(each)).forEach(leave); // it has passed, or nobody has seen it yet
    on?.moves.forEach((each) => each.cancel());
    ride.current = undefined;

    const pane = document.createElement('div'), node = document.createElement('div'), to = (stay.at(-1)?.at ?? -1) + 1;
    pane.style.cssText = 'position:absolute;inset:0;overflow:hidden;will-change:transform';
    pane.append(node);
    box.current!.append(pane);
    all.current = [...stay, { at: to, pane, node, street: mount(node, place) }];
    if (!old.length && !still && !shown.has(place.id)) pane.animate([{ opacity: 0 }, { opacity: 1 }], { duration: SOFT, easing: 'ease-out' });
    shown.add(place.id);
    if (!rides) return;

    const duration = lasts(at.width), timing = { duration, easing: curve(Math.min(1, (0.33 * speed * duration) / (to - now))), fill: 'forwards' as const };
    const moves = all.current.flatMap((each) => {
      const go = (what: Element, far: number, unit: string) => what.animate([now, to].map((spot) => ({ transform: `translateX(${(each.at - spot) * far}${unit}` })), timing);
      return [go(each.pane, 100, '%)'), go(each.node.firstElementChild!, (-FAR * at.width) / at.town!.x, 'px)')];
    });
    ride.current = { from: now, to, moves };
    moves[0].onfinish = () => {
      ride.current = undefined;
      all.current.slice(0, -1).forEach(leave);
      all.current = all.current.slice(-1);
      moves.forEach((each) => each.cancel());
    };
  }, [place]); // eslint-disable-line react-hooks/exhaustive-deps -- a drawing is made once
  useEffect(() => { seen.current = here; }, [here]);
  useEffect(() => { if (still) ride.current?.moves.forEach((each) => each.finish()); }, [still]);
  useEffect(() => { // the next place is fetched ahead, once the page is quiet
    if (!here) return undefined;
    const later = setTimeout(() => { load(PLACES[(asked + 1) % PLACES.length]).catch(() => {}); }, 2500);
    return () => clearTimeout(later);
  }, [place, here]);
  useLayoutEffect(() => () => all.current.forEach(leave), []);

  const { x, y, left } = at.town!;
  useLayoutEffect(() => {
    const { style } = all.current.at(-1)!.node;
    style.setProperty('--even', (y / x).toFixed(4)); // circles stay round
    style.transform = `translate(${(-left * x).toFixed(2)}px,${(at.street - 440 * y).toFixed(2)}px) scale(${x.toFixed(4)},${y.toFixed(4)})`;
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
  useLayoutEffect(() => {
    streets.set(moment, (still) => all.current.forEach(({ street }) => street.still(still, beat())));
    soon();
    return () => { streets.delete(moment); };
  }, [place, moment]);
  useLayoutEffect(() => latest.current());
  useEffect(() => { const tell = () => latest.current(), ends = [moment.subscribe(tell), year.subscribe(tell)]; return () => ends.forEach((end) => end()); }, [moment, year]);
  return <div ref={box} style={{ position: 'absolute', inset: 0, overflow: 'hidden' }}/>;
}
