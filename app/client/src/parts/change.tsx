// What a reader chooses changes a part of the page. The old part stays until the new one stands there, and what lies below glides to
// its new place. The browser runs all of it, with opacity and transform alone. Without a website, or for who asked for less
// movement, the new part is there at once.
import { Component, createRef, type ReactNode, useEffect, useLayoutEffect, useRef, useState } from 'react';
import { Platform, StyleSheet, Text, View, type ViewInstance } from 'react-native';

import { useStill } from '../street/moment';

export const GO = 120, COME = 240, TRAVEL = 320, HOUSE = 420; // milliseconds: words go, things come, things move, and a house comes near
export const CURVE = 'cubic-bezier(0.65, 0, 0.35, 1)';
/** For what goes to another place by itself, such as the line under a choice. */
export const glides = (still: boolean, long = TRAVEL) => Platform.OS === 'web' && !still && ({ transition: `transform ${long}ms ${CURVE}` } as object);

/** Marks words that are gone before the new ones can be read, in a part whose other things turn into the new ones. */
export const GOES = { dataSet: { goes: '' } } as object;

type Spot = { x: number; y: number; w: number; h: number };
type Was = { ghost?: HTMLElement; high: number; near: Map<HTMLElement, DOMRect>; spots: Map<string, Spot>; quick: boolean };
type Turn = { box: HTMLElement; was: Was; from: number; words?: boolean };
type Run = { moves: Animation[]; clean: (() => void)[] };

const WEB = Platform.OS === 'web', STAYS = '[data-stay],[data-spot]';
let batch: Turn[] = [], run: (Run & { boxes: HTMLElement[] }) | undefined, cut: HTMLElement[] = []; // the parts whose movement a faster reader has cut short

function end() {
  const now = run;
  run = undefined;
  now?.moves.forEach((move) => move.cancel());
  now?.clean.forEach((clean) => clean());
}

/** Where things stand within the part: a rectangle for each name. */
function spotsOf(part: HTMLElement) {
  const { left, top } = part.getBoundingClientRect(), spots = new Map<string, Spot>();
  part.querySelectorAll<HTMLElement>(STAYS).forEach((node) => {
    const own = node.getBoundingClientRect();
    if (own.width) spots.set(node.dataset.stay ?? node.dataset.spot!, { x: own.left - left, y: own.top - top, w: own.width, h: own.height });
  });
  return spots;
}

/** The part, and everything beside, above and below it, up to the page itself: where each stands in the window. */
function nearOf(box: HTMLElement) {
  const near = new Map<HTMLElement, DOMRect>([[box, box.getBoundingClientRect()]]), page = box.closest('main')?.firstElementChild;
  for (let node: HTMLElement | null = box; node && node !== page; node = node.parentElement) {
    for (const each of node.parentElement!.children) if (each !== node && each instanceof HTMLElement && each.dataset.ghost === undefined) near.set(each, each.getBoundingClientRect());
  }
  return near;
}

/** The colour that something stands on. */
function groundOf(node: Element | null): string {
  if (!node) return 'transparent';
  const { backgroundColor: own } = getComputedStyle(node);
  return /^rgba\(.*, 0\)$/.test(own) ? groundOf(node.parentElement) : own;
}

function before(box: HTMLElement): Was | null {
  if (run?.boxes.some((each) => each !== box && each.contains(box))) return null; // something within a part that is moving: it goes along
  const near = nearOf(box); // also in the middle of a movement: the next one goes on from there
  if (run) { cut = run.boxes; end(); }
  const quick = cut.some((each) => each === box || each.contains(box) || box.contains(each));
  const inner = box.firstElementChild!.firstElementChild as HTMLElement, ghost = inner.childElementCount ? inner.cloneNode(true) as HTMLElement : undefined;
  return { ghost, quick, high: box.offsetHeight, near, spots: spotsOf(box) };
}

function play() {
  const all = batch.filter(({ box }) => box.isConnected && !batch.some((other) => other.box !== box && other.box.contains(box)));
  batch = cut = [];
  if (!all.length) return;
  end();
  const now: NonNullable<typeof run> = { moves: [], clean: [], boxes: all.map(({ box }) => box) };
  const dress = (node: HTMLElement, style: Partial<CSSStyleDeclaration>) => {
    const old = Object.fromEntries(Object.keys(style).map((name) => [name, node.style[name as 'width']]));
    Object.assign(node.style, style);
    now.clean.push(() => { Object.assign(node.style, old); });
  };
  const move = (node: HTMLElement, frames: Keyframe[], duration: number, easing = CURVE) => { now.moves.push(node.animate(frames, { duration, easing, fill: 'both' })); };
  const place = ({ x, y }: { x: number; y: number }) => `translate(${x}px, ${y}px)`;

  // Where all will stand. While things move, each part is as high as the higher of the two, so that nothing shows its own ground in between.
  const main = all[0].box.closest('main')!, page = main.getBoundingClientRect(), edge = page.bottom;
  const goals = all.map(({ box }) => ({ high: box.offsetHeight, near: nearOf(box), spots: spotsOf(box) }));
  all.forEach(({ box, was }, i) => { if (was.high > goals[i].high) dress(box, { minHeight: `${was.high}px` }); });
  dress(main, { overflowAnchor: 'none' }); // a browser that holds the page still by itself would do it twice
  const meanwhile = new Map(all.flatMap(({ box }) => [...nearOf(box)])), ways = new Map<HTMLElement, { a: DOMPoint; b: DOMPoint }>();
  const far = 1.5 * (edge - page.top); // whatever goes out of sight goes no further than this, all of it alike, so that nothing races and nothing overlaps
  all.forEach(({ was: { near } }, i) => near.forEach((old, node) => {
    const goal = goals[i].near.get(node), here = meanwhile.get(node);
    if (!goal || !here || ways.has(node)) return;
    const [was, will] = [old, goal].map(({ top, bottom }) => top < edge && bottom > page.top), a = new DOMPoint(old.left - here.left, old.top - here.top), b = new DOMPoint(goal.left - here.left, goal.top - here.top);
    if (!was && !will || ![a.x, a.y, b.x, b.y].some((each) => Math.abs(each) > 0.6)) return;
    if (Math.abs(b.y - a.y) > far) { if (was) b.y = a.y + Math.sign(b.y - a.y) * far; else a.y = b.y - Math.sign(b.y - a.y) * far; }
    ways.set(node, { a, b });
  }));
  const grounds = [...ways.keys()].map((node) => [node, groundOf(node)] as const);
  ways.forEach(({ a, b }, node) => { // what stands in something that moves goes along with it
    let over = node.parentElement;
    while (over && !ways.has(over)) over = over.parentElement;
    const along = over && ways.get(over)!, from = { x: a.x - (along?.a.x ?? 0), y: a.y - (along?.a.y ?? 0) }, to = { x: b.x - (along?.b.x ?? 0), y: b.y - (along?.b.y ?? 0) };
    if ([from.x, from.y, to.x, to.y].some((each) => Math.abs(each) > 0.6)) move(node, [{ transform: place(from) }, { transform: place(to) }], TRAVEL);
  });
  grounds.forEach(([node, color]) => dress(node, { backgroundColor: color }));

  all.forEach(({ box, was, from, words }, i) => {
    const clip = box.firstElementChild as HTMLElement, inner = clip.firstElementChild as HTMLElement, { ghost } = was, { spots } = goals[i];
    const some = inner.childElementCount > 0, ground = groundOf(box);
    if (ghost) {
      ghost.dataset.ghost = '';
      ghost.ariaHidden = 'true';
      ghost.inert = true;
      ghost.style.cssText += `;position:absolute;left:0;right:0;top:0;height:${was.high}px;z-index:0;pointer-events:none`;
      box.prepend(ghost);
      now.clean.push(() => ghost.remove());
      if (words) move(ghost, [{ opacity: 1 }, { opacity: 0 }], GO);
      else if (!some) move(ghost, [{ opacity: 1 }, { opacity: 0 }], TRAVEL); // what lies below comes up over it
      else if (!from) ghost.querySelectorAll<HTMLElement>('[data-goes]').forEach((node) => move(node, [{ opacity: 1 }, { opacity: 0 }], GO));
    }
    if (!some) return;
    if (ghost) dress(clip, { zIndex: '1', backgroundColor: ground });
    if (!ghost || was.quick || !from) move(clip, [{ opacity: 0 }, { opacity: 1 }], was.quick ? GO : COME);
    else { // a clean edge crosses the part, from the side where the new one lies in time. Firefox moves only what isn't much larger than the window
      const { top } = box.getBoundingClientRect(), high = `${Math.round(Math.min(goals[i].high, Math.max(0, edge - top) + innerHeight / 2))}px`;
      if (was.high <= goals[i].high) dress(box, { minHeight: `${goals[i].high}px` });
      dress(clip, { overflow: 'hidden', height: high });
      dress(inner, { overflow: 'hidden', height: high });
      move(clip, [{ transform: `translateX(${100 * from}%)` }, { transform: 'none' }], TRAVEL);
      move(inner, [{ transform: `translateX(${-100 * from}%)` }, { transform: 'none' }], TRAVEL);
    }
    if (!ghost || was.quick || from) return;
    // What is in both, such as the street of a year, goes to its new place in both. A house comes out of its place in the street, or goes back.
    const go = (node: HTMLElement, a: Spot, b: Spot, own: Spot) => {
      const at = (to: Spot) => `translate(${to.x - own.x}px, ${to.y - own.y}px) scale(${to.w / own.w}, ${to.h / own.h})`, same = Math.abs(a.w - b.w) < 2;
      if (same && Math.abs(a.x - b.x) + Math.abs(a.y - b.y) < 1) return;
      node.style.transformOrigin = '0 0';
      move(node, [{ transform: same ? place({ x: a.x - own.x, y: a.y - own.y }) : at(a) }, { transform: same ? place({ x: b.x - own.x, y: b.y - own.y }) : at(b) }], same ? TRAVEL : HOUSE);
    };
    inner.querySelectorAll<HTMLElement>('[data-stay]').forEach((node) => { const name = node.dataset.stay!, a = was.spots.get(name), b = spots.get(name); if (a && b) go(node, a, b, b); });
    ghost.querySelectorAll<HTMLElement>('[data-stay]').forEach((node) => {
      const name = node.dataset.stay!, a = was.spots.get(name), b = spots.get(name);
      if (!a || !b) return;
      if (Math.abs(a.w - b.w) > 2) { // it goes back into the street, in front of it
        node.dataset.ghost = '';
        node.inert = true;
        node.style.cssText += `;position:absolute;left:${a.x}px;top:${a.y}px;width:${a.w}px;height:${a.h}px;z-index:2;pointer-events:none`;
        box.append(node);
        now.clean.push(() => node.remove());
        move(node, [{ opacity: 1 }, { opacity: 1, offset: 0.4 }, { opacity: 0, offset: 0.85 }, { opacity: 0 }], HOUSE, 'linear');
      }
      go(node, a, b, a);
    });
  });
  run = now;
  Promise.all(now.moves.map((each) => each.finished)).then(() => { if (run === now) end(); }, () => {});
}

type Props = { mark: string; from?: number; words?: boolean; children?: ReactNode };

class Box extends Component<Props & { still: boolean }> {
  box = createRef<ViewInstance>();

  getSnapshotBeforeUpdate({ mark }: this['props']) { // React has no hook for the moment before the page changes
    return WEB && mark !== this.props.mark && !this.props.still ? before(this.box.current as unknown as HTMLElement) : null;
  }

  componentDidUpdate(_: this['props'], __: unknown, was: Was | null) {
    if (!was) return;
    batch.push({ box: this.box.current as unknown as HTMLElement, was, from: this.props.from ?? 0, words: this.props.words });
    if (batch.length === 1) queueMicrotask(play); // once all parts that change together have changed, and still before anything is drawn
  }

  render() {
    return <View ref={this.box} style={styles.box}><View><View>{this.props.children}</View></View></View>;
  }
}

/** `mark` says what is shown: another one is a change. `from` is the side that the new part lies on, if it is a neighbour in time.
    `words` says that there is nothing but words. */
export const Change = (props: Props) => <Box still={useStill()} {...props}/>;

/** What a button opens. */
export const Opens = ({ open, children }: { open: boolean; children: ReactNode }) => <Change mark={open ? 'open' : ''}>{open && children}</Change>;

const FAINT = 0.2; // the place of words that change is never empty
/** Other words don't jump into place: the old ones grow faint, and the new ones come out of that. `inline` is for the end of a line. */
export function Words({ mark, go = GO, come = COME, inline, children }: { mark: string; go?: number; come?: number; inline?: boolean; children: ReactNode }) {
  const still = useStill(), box = useRef<ViewInstance>(null), latest = useRef({ mark, children }), leaves = useRef<Animation>(undefined);
  const [shown, setShown] = useState({ mark, children }), at = WEB ? shown : { mark, children };
  latest.current = { mark, children };
  const animate = (from: string | number, to: number, duration: number) => (box.current as unknown as HTMLElement).animate([{ opacity: from }, { opacity: to }], { duration, easing: 'ease-out', fill: to === 1 ? 'none' : 'forwards' });
  useLayoutEffect(() => {
    if (!leaves.current) return;
    animate(FAINT, 1, come);
    leaves.current.cancel();
    leaves.current = undefined;
  }, [shown, come]);
  useLayoutEffect(() => {
    if (!WEB || mark === shown.mark || leaves.current) return;
    if (still) setShown(latest.current);
    else {
      leaves.current = animate(getComputedStyle(box.current as unknown as HTMLElement).opacity, FAINT, go);
      leaves.current.onfinish = () => setShown({ ...latest.current });
    }
  }, [mark, shown, still, go]);
  const now = mark === at.mark ? children : at.children;
  return inline ? <Text ref={box as never}>{now}</Text> : <View ref={box} style={styles.words}>{now}</View>;
}

/** What takes a new place far from its old one comes there, instead of going all the way over other things. */
export function Comes({ on, children }: { on: boolean; children: ReactNode }) {
  const still = useStill(), box = useRef<ViewInstance>(null);
  useLayoutEffect(() => {
    if (WEB && on && !still) (box.current as unknown as HTMLElement).animate([{ opacity: 0 }, { opacity: 1 }], { duration: COME, delay: GO, easing: 'ease-out', fill: 'backwards' });
  }, []); // eslint-disable-line react-hooks/exhaustive-deps -- once, when it is there
  return <View ref={box}>{children}</View>;
}

/** What comes and goes in a place of its own, and keeps that place, so that nothing around it moves. */
export const Fades = ({ on, style, children }: { on: boolean; style?: object; children: ReactNode }) => (WEB || on ? <View style={[style, WEB && (on ? styles.here : styles.gone)]}>{children}</View> : null);

/** What goes with a slider waits until the slider rests: it stays as it is until its mark has been the same for some milliseconds. */
export function useRest<One>(now: One, mark: string, rest: number) {
  const [kept, setKept] = useState({ now, mark }), latest = useRef(now), calm = mark === kept.mark || !rest;
  latest.current = now;
  useEffect(() => {
    const wait = setTimeout(() => setKept({ now: latest.current, mark }), rest);
    return () => clearTimeout(wait);
  }, [mark, rest]);
  return calm ? now : kept.now;
}

const styles = StyleSheet.create({
  box: Platform.select<object>({ web: { overflowX: 'clip' }, default: {} }), // nothing may cut off a focus ring below
  words: { flexShrink: 1 },
  here: { transition: `opacity ${COME}ms ease-out ${GO}ms` } as object,
  gone: { visibility: 'hidden', opacity: 0, transition: `opacity ${GO}ms ease-out, visibility 0s ${GO}ms` } as object,
});
