// The map of the city: a model that lies in water of the sky's colour. Each district has the colour of its use at the chosen hour.
import { memo, type ReactNode, useEffect, useMemo, useRef, useState } from 'react';
import { Platform, StyleSheet, View, type ViewInstance } from 'react-native';
import Svg, { Defs, G, Path, Pattern, Rect, Text } from 'react-native-svg';

import { T } from '../parts/basics';
import { face } from '../fonts';
import { ease, Moment, near, useMoment } from '../street/moment';
import type { Light } from '../street/light';
import { COAL, PAPER, useTextScale } from '../theme';
import { type Area, AREAS, AROUND, areaOf, HEIGHT, inside, OTHERS, otherOf, ringsOf, short, toward, under, WIDTH } from './areas';
import { type Ground, groundOf, keyAt } from './ground';
import { type Hover, useHover } from './hover';
import { against, say, SHADES, shadeOf } from './numbers';

export type Camera = { s: number; x: number; y: number }; // points for each unit of the map, and where its corner is
export type Use = Record<string, number[]>; // megawatts in each hour, by district
const FIXED = { vectorEffect: 'non-scaling-stroke', strokeLinejoin: 'round' } as const; // lines are as thick as they are, however close the map is

/** Where the whole city stands. It leaves the free corner at the left to the title, and on a phone to the search field and the colours' meaning. */
export function whole(width: number, height: number, beside: boolean): Camera {
  const air = beside ? 14 : 4, s = Math.min((width - 2 * air) / WIDTH, (height - 2 * air) / HEIGHT);
  return { s, x: beside ? width - air - WIDTH * s : Math.max((width - WIDTH * s) / 2, Math.min(width - air - WIDTH * s, 195 - 470 * s)), y: beside ? (height - HEIGHT * s) / 2 : air };
}
/** On a phone, a district and those around it, in the upper part of the picture. */
export function close({ box: [l, t, r, b] }: Area, width: number, height: number): Camera {
  const least = whole(width, height, false).s, s = Math.max(least * 1.35, Math.min((height * 0.6) / (b - t), (width * 0.4) / (r - l), least * 4.2));
  return { s, x: width / 2 + 20 - ((l + r) / 2) * s, y: height / 2 - ((t + b) / 2) * s };
}

/** The camera goes from one place to another in one movement: the scale grows evenly, and the point that both views share stands still. */
export function useCamera(goal: Camera, still: boolean, long: (closer: boolean) => number) {
  const [way] = useState(() => new Moment(1)), ends = useRef({ from: goal, to: goal });
  const at = (part: number): Camera => {
    const { from, to } = ends.current;
    if (part >= 1) return to;
    const s = from.s * (to.s / from.s) ** part, share = Math.abs(to.s / from.s - 1) < 0.05 ? part : (s - from.s) / (to.s - from.s);
    return { s, x: from.x + (to.x - from.x) * share, y: from.y + (to.y - from.y) * share };
  };
  const { s, x, y } = goal;
  useEffect(() => {
    const now = at(way.at), closer = s > now.s;
    ends.current = { from: now, to: { s, x, y } };
    way.set(0);
    way.still = still || Math.abs(now.s - s) + Math.abs(now.x - x) + Math.abs(now.y - y) < 0.01;
    way.glide(1, long(closer));
  }, [s, x, y]); // eslint-disable-line react-hooks/exhaustive-deps -- it goes only where the goal goes
  useEffect(() => () => way.stop(), [way]);
  return { way, at };
}

const n = (value: number) => Math.round(value * 10) / 10;
const CITY = [...AREAS, ...OTHERS].map(({ path }) => path).join('');
/** The large bridges, and the runways of both airports, which help to recognize the city. In units of the map. */
const BRIDGES = 'M461.1 488.7L470.8 498.3M472.6 484.4L480.8 498.1M503.5 471.7L517.8 480.2M533.9 369.5L550.5 380M586.5 304.3L598.2 319.6M757.2 256.4L771.4 280.6M823.1 255.3L833.9 285.1M523.9 145.9L557.8 156.3M360.2 735.7L397 720.4',
  RUNWAYS = 'M843.7 690.6L883.4 624.2M870.9 682.5L898.9 636.4M835.2 606.7L890.6 639.4M787.8 628.7L868 676.6M667 344.9L690.7 307.3M676.8 314.1L714.9 338';


/** Trees on the parks, in rows. */
const TREES = OTHERS.filter(({ name }) => !/Airport|beaches|Field/.test(name)).map((park) => {
  const rings = ringsOf(park), [l, t, r, b] = park.box, step = 17, size = 4.8, dots: string[] = [];
  for (let row = 0, y = t + step / 2; y < b; y += step * 0.86, row++) for (let x = l + (row % 2 ? step : step / 2); x < r; x += step) {
    if ([[x - size, y - size], [x + size, y + size], [x + size, y - size], [x - size, y + size]].every((corner) => inside(corner as [number, number], rings))) dots.push(`M${n(x - size)} ${n(y)}a${size} ${size} 0 1 1 ${2 * size} 0a${size} ${size} 0 1 1 ${-2 * size} 0z`);
  }
  return dots.join('');
}).join('');

const useGround = (moment: Moment, lights: Light[]): Ground => groundOf(useMoment(moment, (at) => keyAt(lights, at)));

/** What lies under the districts, and between them. */
const Land = memo(({ moment, lights, large }: { moment: Moment; lights: Light[]; large: boolean }) => {
  const { shoal, land, ink, park, tar } = useGround(moment, lights);
  return (
    <>
      <Path d={AROUND} fill="none" stroke={shoal} strokeWidth={large ? 9 : 6} {...FIXED}/>
      <Path d={CITY} fill="none" stroke={shoal} strokeWidth={large ? 17 : 10} {...FIXED}/>
      <Path d={AROUND} fill={land} stroke={ink} strokeWidth={1} strokeOpacity={0.28} {...FIXED}/>
      <G transform={`translate(0 ${large ? 9.5 : 10.5})`}><Path d={CITY} fill={COAL} stroke={COAL} strokeWidth={1.6} {...FIXED}/></G>
      <Path d={CITY} fill="none" stroke={ink} strokeWidth={3.2} {...FIXED}/>
      {OTHERS.map(({ id, name, path }) => <Path key={id} d={path} fill={/Airport/.test(name) ? tar : park} stroke={COAL} strokeWidth={1} {...FIXED}/>)}
      <Path d={RUNWAYS} fill="none" stroke={ink} strokeWidth={large ? 3 : 1.6} strokeOpacity={0.6} {...FIXED}/>
    </>
  );
});
const Trees = memo(({ moment, lights }: { moment: Moment; lights: Light[] }) => <Path d={TREES} fill={useGround(moment, lights).tree}/>);
const Bridges = memo(({ moment, lights, large }: { moment: Moment; lights: Light[]; large: boolean }) => (
  <>
    <Path d={BRIDGES} fill="none" stroke={COAL} strokeWidth={large ? 5 : 3.4} {...FIXED}/>
    <Path d={BRIDGES} fill="none" stroke={useGround(moment, lights).deck} strokeWidth={large ? 2.4 : 1.6} {...FIXED}/>
  </>
));

export const HATCH = 'url(#nonumber)';
/** Stripes for a district without a number. */
const Hatch = ({ scale }: { scale: number }) => (
  <Defs>
    <Pattern id="nonumber" width={7} height={7} patternUnits="userSpaceOnUse" patternTransform={`scale(${n(1 / scale)}) rotate(45)`}>
      <Rect width={7} height={7} fill="#8f9992"/><Path d="M0 0V7" stroke={COAL} strokeWidth={3}/>
    </Pattern>
  </Defs>
);

type Numbers = { use?: Use; moment: Moment };
/** The colour of a district at the chosen hour. */
function usePaint({ id, sqmi }: Area, { use, moment }: Numbers) {
  const mw = use?.[id], shade = useMoment(moment, (at) => (mw ? shadeOf(mw[near(at, mw)] / sqmi) : -1));
  return mw ? SHADES[shade] : use ? HATCH : '#8f9992';
}
const District = memo(({ area, ...numbers }: { area: Area } & Numbers) => <Path d={area.path} fill={usePaint(area, numbers)} stroke={COAL} strokeWidth={1.1} {...FIXED}/>);

/** A district with an edge of paper around it, and lifted a little if it is the chosen one. */
function Edge({ area, lift, thick, scale, ...numbers }: { area: Area; lift: number; thick: number; scale: number } & Numbers) {
  const paint = usePaint(area, numbers), { path } = area;
  return (
    <>
      {lift > 0 && <Path d={path} fill={COAL} stroke={COAL} strokeWidth={3} {...FIXED}/>}
      <G transform={`translate(0 ${n(-lift / scale)})`}>
        <Path d={path} fill="none" stroke={COAL} strokeWidth={thick + 3} {...FIXED}/>
        <Path d={path} fill="none" stroke={PAPER} strokeWidth={thick} {...FIXED}/>
        <Path d={path} fill={paint} stroke={COAL} strokeWidth={0.8} {...FIXED}/>
      </G>
    </>
  );
}
function Pointed({ hover, chosen, scale, ...numbers }: { hover: Hover; chosen?: string; scale: number } & Numbers) {
  const area = areaOf(useHover(hover, ({ id }) => id));
  return area && area.id !== chosen ? <Edge area={area} lift={0} thick={4} scale={scale} {...numbers}/> : null;
}

/** Close by, there is room for the megawatts of each district. */
function Close({ camera: { s, x, y }, width, high, use, moment, chosen }: { camera: Camera; width: number; high: number; chosen: string } & Numbers) {
  const hour = useMoment(moment, (at) => near(at, Array.from({ length: 24 })));
  return AREAS.map((area) => {
    const mw = use?.[area.id], left = area.at[0] * s + x, top = area.at[1] * s + y;
    if (!mw || area.at[2] * s < 12 || left < 16 || left > width - 16 || top < 14 || top > high - 10) return null;
    const words = `${say(mw[Math.min(hour, mw.length - 1)])}${area.id === chosen ? ' MW' : ''}`, look = { x: left, y: top + 5, fontSize: 13.5, textAnchor: 'middle', ...face('bold') } as const;
    return <G key={area.id}><Text {...look} fill={COAL} stroke={COAL} strokeWidth={3.4} strokeLinejoin="round">{words}</Text><Text {...look} fill="#ffffff">{words}</Text></G>;
  });
}

/** Moves everything on the map at once. What is in it doesn't draw again for that. */
function Moved({ way, at, children }: { way: Moment; at: (part: number) => Camera; children: ReactNode }) {
  const { s, x, y } = at(useMoment(way, (part) => part));
  return <G transform={`translate(${x.toFixed(2)} ${y.toFixed(2)}) scale(${s.toFixed(4)})`}>{children}</G>;
}

const SHOWN = [['Manhattan', 408, 452, 'end'], ['The Bronx', 852, 58, 'start'], ['Queens', 1012, 672, 'end'], ['Brooklyn', 470, 852, 'middle'], ['Staten Island', 258, 900, 'start']] as const;
function Boroughs({ camera: { s, x, y }, moment, lights }: { camera: Camera; moment: Moment; lights: Light[] }) {
  const { ink, water } = useGround(moment, lights);
  return SHOWN.map(([name, left, top, textAnchor]) => <G key={name}>{[true, false].map((ring) => <Text key={+ring} x={n(left * s + x)} y={n(top * s + y)} fontSize={14} {...face('bold')} textAnchor={textAnchor} fill={ring ? water : ink} {...(ring && { stroke: water, strokeWidth: 3, strokeLinejoin: 'round' })}>{name}</Text>)}</G>);
}

type MapProps = Numbers & {
  width: number; height: number; beside: boolean; still: boolean; lights: Light[]; hover: Hover; chosen?: Area; onChoose: (id: string) => void; own?: number; // how much of the height is the map's while a street stands below
};
export const CityMap = memo(({ width, height, beside, still, lights, hover, chosen, onChoose, own = height, use, moment }: MapProps) => {
  const rest = useMemo(() => whole(width, height, beside), [width, height, beside]), goal = useMemo(() => (chosen && !beside ? close(chosen, width, own) : rest), [chosen, beside, width, own, rest]);
  const { way, at } = useCamera(goal, still, (closer) => (closer ? 420 : 320)), there = useMoment(way, (part) => part >= 1), numbers = { use, moment }, large = beside;
  const box = useRef<ViewInstance>(null), latest = useRef({ at, way, onChoose, beside });
  latest.current = { at, way, onChoose, beside };
  useEffect(() => {
    if (Platform.OS !== 'web') return undefined;
    const node = box.current as unknown as HTMLElement, ends = new AbortController(), options = { signal: ends.signal };
    let press: { x: number; y: number; touch: boolean } | undefined;
    const on = ({ clientX, clientY }: PointerEvent, touch: boolean) => {
      const { left, top } = node.getBoundingClientRect(), { s, x, y } = latest.current.at(latest.current.way.at);
      return under([(clientX - left - x) / s, (clientY - top - y) / s], (touch ? 22 : 12) / s, !touch);
    };
    node.addEventListener('pointermove', (event) => {
      if (event.pointerType === 'mouse') hover.set(on(event, false), 'mouse');
      else if (press) hover.set(on(event, true), 'finger');
    }, options);
    node.addEventListener('pointerleave', ({ pointerType }) => { if (pointerType === 'mouse') hover.set(); }, options);
    node.addEventListener('pointerdown', (event) => {
      press = { x: event.clientX, y: event.clientY, touch: event.pointerType !== 'mouse' };
      if (!press.touch) return;
      try { node.setPointerCapture(event.pointerId); } catch { /* the finger is gone already */ }
      hover.set(on(event, true), 'finger');
    }, options);
    node.addEventListener('pointercancel', () => { press = undefined; hover.set(); }, options); // the page scrolls
    node.addEventListener('pointerup', (event) => {
      if (!press) return;
      const { touch } = press, id = on(event, touch);
      press = undefined;
      if (touch) hover.set();
      if (areaOf(id)) latest.current.onChoose(id!);
    }, options);
    return () => ends.abort();
  }, [hover]);
  const tap = Platform.OS === 'web' ? {} : {
    onStartShouldSetResponder: () => true,
    onResponderRelease: ({ nativeEvent: { locationX, locationY } }: { nativeEvent: { locationX: number; locationY: number } }) => { const { s, x, y } = at(way.at), id = under([(locationX - x) / s, (locationY - y) / s], 22 / s, false); if (id) onChoose(id); },
  };
  return (
    <View ref={box} style={[StyleSheet.absoluteFill, WEB]} {...tap}>
      <View aria-hidden pointerEvents="none" style={StyleSheet.absoluteFill}>
        <Svg width="100%" height="100%">
          <Hatch scale={rest.s}/>
          <Moved way={way} at={at}>
            <Land moment={moment} lights={lights} large={large}/>
            <Trees moment={moment} lights={lights}/>
            {AREAS.map((area) => <District key={area.id} area={area} {...numbers}/>)}
            <Bridges moment={moment} lights={lights} large={large}/>
            {chosen && <Edge area={chosen} lift={large ? 7 : 5} thick={large ? 6 : 4} scale={goal.s} {...numbers}/>}
            <Pointed hover={hover} chosen={chosen?.id} scale={goal.s} {...numbers}/>
          </Moved>
          {large && <Boroughs camera={rest} moment={moment} lights={lights}/>}
          {there && chosen && !beside && <Close camera={goal} width={width} high={own} chosen={chosen.id} {...numbers}/>}
        </Svg>
      </View>
    </View>
  );
});
const WEB = Platform.OS === 'web' ? { touchAction: 'pan-y', userSelect: 'none', cursor: 'default', WebkitTapHighlightColor: 'transparent' } as object : undefined;

/** The sign that tells about the district under the mouse, on a post that stands in it. */
export function Sign({ hover, chosen, camera, width, height, corner, use, moment, hourName }: { hover: Hover; chosen?: Area; camera: Camera; width: number; height: number; corner: { right: number; bottom: number }; hourName: (hour: number) => string } & Numbers) {
  const id = useHover(hover, ({ id: on, by }) => (by === 'finger' ? undefined : on)), hour = useMoment(moment, (at) => Math.round(at));
  const [size, setSize] = useState<{ of?: string; w: number; h: number }>({ w: 0, h: 0 });
  const area = areaOf(id), shape = area ?? otherOf(id), mw = area && use?.[area.id];
  if (!shape || (area && !use)) return null;
  const now = mw ? mw[Math.min(hour, mw.length - 1)] : 0, other = chosen && chosen !== area ? use?.[chosen.id] : undefined;
  const lines = !area ? ['No number for parks, airports and beaches'] : !mw ? ['No number: another utility serves it'] : [`About ${say(now)} MW`, `${say(now / area.sqmi)} MW per square mile`, `Busiest around ${hourName(mw.indexOf(Math.max(...mw)))}`,
    ...(other ? [against(now, other[Math.min(hour, other.length - 1)], short(chosen!))] : [])];
  const px = shape.at[0] * camera.s + camera.x, py = shape.at[1] * camera.s + camera.y, up = 24, { w, h } = size;
  const above = py - up - h >= 4, top = above ? py - up - h : Math.min(py + up, height - h - 4), low = top < corner.bottom ? corner.right : 6;
  const left = Math.max(Math.min(low, width - w - 6), Math.min(px - w / 2, width - w - 6)), [from, to] = above ? [top + h, py] : [py, top];
  return (
    <View aria-hidden pointerEvents="none" style={[StyleSheet.absoluteFill, { opacity: w ? 1 : 0 }]}>
      <View style={[styles.post, { left: Math.max(left + 8, Math.min(px, left + w - 8)) - 2.5, top: from - 2, height: to - from + 4 }]}/>
      <View onLayout={({ nativeEvent: { layout } }) => setSize({ of: id, w: layout.width, h: layout.height })} style={[styles.sign, { left, top, maxWidth: Math.max(230, Math.min(330, width - corner.right - 8)) }]}>
        <T kind="strong" color={PAPER}>{shape.name}</T>
        {lines.map((line) => <T key={line} kind="small" color={PAPER} style={styles.figures}>{line}</T>)}
      </View>
    </View>
  );
}


const LISTBOX = { role: 'listbox' } as object; // React Native has no name for it
const ARROWS: Record<string, [number, number]> = { ArrowRight: [1, 0], ArrowLeft: [-1, 0], ArrowDown: [0, 1], ArrowUp: [0, -1] };
/** The districts for the keyboard and for a screen reader: one stop, from which the arrows lead to all of them. */
export function Stops({ hover, chosen, camera, said, onChoose }: { hover: Hover; chosen?: Area; camera: Camera; said: (area: Area) => string; onChoose: (id: string) => void }) {
  const [stop, setStop] = useState('105'), each = useRef(new Map<string, HTMLElement>()), now = chosen?.id ?? stop;
  if (Platform.OS !== 'web') return null;
  const go = (id: string) => { setStop(id); each.current.get(id)?.focus({ preventScroll: true }); };
  return (
    <View pointerEvents="none" {...LISTBOX} aria-label="Districts of the city. The arrow keys move, Enter opens one." style={StyleSheet.absoluteFill}>
      {AREAS.map((area) => (
        <View key={area.id} ref={(view: ViewInstance | null) => { if (view) each.current.set(area.id, view as unknown as HTMLElement); }} role="option" aria-selected={area === chosen} aria-label={said(area)}
          style={[styles.stop, { left: area.at[0] * camera.s + camera.x - 6, top: area.at[1] * camera.s + camera.y - 6 }]}
          {...{
            tabIndex: area.id === (hover.by === 'keys' ? hover.id : now) ? 0 : -1,
            onFocus: () => hover.set(area.id, 'keys'), onBlur: () => { if (hover.by === 'keys') hover.set(); }, onClick: () => onChoose(area.id),
            onKeyDown: (event: { key: string; preventDefault: () => void }) => {
              if (ARROWS[event.key]) { event.preventDefault(); const to = toward(area.id, ARROWS[event.key]); if (to) go(to); }
              else if (event.key === 'Enter' || event.key === ' ') { event.preventDefault(); onChoose(area.id); }
            },
          } as object}/>
      ))}
    </View>
  );
}

const LINES = ['10', '20', '40', '80', '160'];
/** What the colours mean. */
export function Key({ small, color }: { small: boolean; color: string }) {
  const scale = useTextScale(), kind = small ? 'tiny' : 'smallStrong';
  return (
    <View style={{ width: (small ? 168 : 264) * Math.min(scale, 1.4) }}>
      <T kind={kind} color={color}>{small ? 'MW per square mile' : 'Megawatts (MW) per square mile'}</T>
      <View style={styles.shades}>{SHADES.map((shade) => <View key={shade} style={[styles.shade, { backgroundColor: shade }]}/>)}</View>
      <View style={styles.limits}>{LINES.map((limit, i) => <T key={limit} kind={kind} color={color} style={[styles.limit, { left: `${((i + 1) * 100) / 6}%` }]}>{limit}</T>)}</View>
    </View>
  );
}

const styles = StyleSheet.create({
  sign: { position: 'absolute', backgroundColor: '#1f5a47', borderWidth: 2, borderColor: PAPER, outlineWidth: 2, outlineStyle: 'solid', outlineColor: COAL, paddingHorizontal: 12, paddingVertical: 6 },
  post: { position: 'absolute', width: 5, backgroundColor: PAPER, borderWidth: 1.2, borderColor: COAL },
  figures: { fontVariant: ['tabular-nums'] },
  stop: { position: 'absolute', width: 12, height: 12, outlineStyle: 'none', boxShadow: 'none' } as object,
  shades: { flexDirection: 'row', height: 14, borderWidth: 1.5, borderColor: COAL, marginTop: 2 },
  shade: { flex: 1 },
  limits: { height: 19 },
  limit: { position: 'absolute', top: 1, width: 40, marginLeft: -20, textAlign: 'center' },
});
