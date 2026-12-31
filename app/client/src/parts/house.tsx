// A month as an apartment house. Each window is a day, its number stands on the sill, and the chosen one has a frame.
import { type ReactNode, useMemo, useState } from 'react';
import { type LayoutChangeEvent, Pressable, StyleSheet, useWindowDimensions, View } from 'react-native';
import Svg, { G, Path } from 'react-native-svg';

import type { Line } from '../api';
import { useStill } from '../street/moment';
import { rect } from '../street/plan';
import { COAL, DRAWN, PAPER, useGutter, useWalls, useWide } from '../theme';
import { T } from './basics';
import { glides } from './change';
import { useKeys } from './days';
import { Around, Cornice, Roof, Shop, Snow, winter } from './masonry';
import { Drawing, Glow, lookOf, Panes, type Place, told } from './window';

export const MONTHS = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
const PANEL = 28; // how far down stands what is beside the house
const WEEK = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'];

/** The weekday of a month's first day, and its number of days. The month counts from 1. */
export const shapeOf = (year: number, month: number) => [new Date(Date.UTC(year, month - 1, 1)).getUTCDay(), new Date(Date.UTC(year, month, 0)).getUTCDate()] as const;

/** How wide a drawing may be: as wide as the page, without its scroll bar. */
export function useSpan() {
  const { width } = useWindowDimensions(), [real, setReal] = useState<{ width: number; of: number }>();
  const onLayout = ({ nativeEvent }: LayoutChangeEvent) => setReal({ width: Math.round(nativeEvent.layout.width), of: width });
  return [real?.of === width ? real.width : width, onLayout] as const;
}

type Props = { year: number; month: number; lines: Line[]; found: Set<string>; chosen?: string; choose: (day: string, keys?: boolean) => void; children?: ReactNode };

/** `found` are the days of the chosen kind. The others keep their date and go dark. What stands beside the house may be higher than
    it. Then there is more sky, so that nothing of it is cut off, and it
    stays, so that the house doesn't move with every day that is chosen. */
export function House({ year, month, lines, found, chosen, choose, children }: Props) {
  const wide = useWide(), walls = useWalls(), gutter = useGutter(), still = useStill();
  const [width, onLayout] = useSpan();
  const [first, count] = shapeOf(year, month), rows = Math.ceil((first + count) / 7);
  const g = wide
    ? { x: gutter, cell: Math.min(97, (width - 2 * gutter - 28) / 7), side: 14, lintel: 22, window: 42, floor: 97, pane: 62, over: 5, foot: 78, sky: 62, frieze: 26, board: 38, mark: 17, gap: 3 }
    : { x: 7, cell: (width - 26) / 7, side: 6, lintel: 18, window: 31, floor: 80, pane: Math.min(42, (width - 26) / 7 - 9), over: 3, foot: 56, sky: 44, frieze: 22, board: 27, mark: 12, gap: 1 };
  const [panel, setPanel] = useState(0), least = g.sky + 14 + g.frieze + rows * g.floor + 6 + g.foot;
  const w = 7 * g.cell + 2 * g.side, top = g.sky + (children ? Math.max(0, PANEL + panel + 24 - least) : 0), begin = top + 14 + g.frieze, shop = begin + rows * g.floor + 6, height = shop + g.foot, left = g.x + g.side;
  const days = Array.from({ length: count }, (_, i) => {
    const line = lines.find((one) => Number(one.day.slice(8)) === i + 1), at = first + i;
    return { number: i + 1, line, lit: !!line && found.has(line.day), x: left + g.cell * (at % 7) + (g.cell - g.pane) / 2, y: begin + 4 + Math.floor(at / 7) * g.floor };
  });
  const lit = days.filter((one) => one.lit), names = lit.map((one) => one.line!.day), keys = useKeys(names, chosen ?? '', (day) => choose(day, true), undefined, (i, way) => { // a week further, or to the next lit day beyond it
    const to = lit[i].number + 7 * way, all = names.map((_, at) => at).filter((at) => (lit[at].number - to) * way >= 0);
    return all.length ? (way > 0 ? all[0] : all.at(-1)!) : i;
  }), marked = width >= 360; // below that, a window's plate has no room for its marks
  const plate = { width: g.pane + 2 * g.over, sill: g.lintel - 1 };
  const panes = days.map(({ line, lit: on, x, y }): Place => ({ x, y: y + g.lintel + 3, w: g.pane, h: g.window, look: line ? lookOf(line, !on) : { state: 'ahead' } }));
  const behind = <Svg width={width} height={height} aria-hidden style={StyleSheet.absoluteFill}><Around width={width} height={height} month={month - 1} x={g.x} w={w} top={top} big={wide} walls={walls}/></Svg>;
  const picture = (
    <Svg width={width} height={height} aria-hidden style={StyleSheet.absoluteFill}>
      <Roof x={g.x} w={w} top={top} big={wide} walls={walls}/>
      <Path d={rect(g.x, top, w, height - top)} fill={walls.ox} stroke={COAL} strokeWidth={1.4}/>
      <Cornice x={g.x} y={top} w={w} fill={walls.steel}/>
      {winter(month - 1) && <Snow x={g.x - 6} y={top - 3} w={w + 12} thick={6}/>}
      <Glow all={panes}/>
      <Path d={lit.map(({ x, y }) => rect(x - g.over, y, plate.width, g.lintel) + rect(x - g.over, y + g.lintel + g.window + 6, plate.width, plate.sill)).join('')} fill={PAPER} stroke={COAL} strokeWidth={1.2}/>
      <Panes all={panes}/>
      {marked && lit.flatMap(({ line, x, y }) => line!.kinds.slice(0, 2).map((kind, i) => (
        <G key={line!.day + kind} transform={`translate(${x + g.pane + g.over - g.gap - (i + 1) * (g.mark + g.gap)} ${y + (g.lintel - g.mark) / 2}) scale(${g.mark / 24})`}><Drawing of={kind}/></G>
      )))}
      <Shop x={g.x} y={shop} w={w} h={g.foot} board={g.board} walls={walls}/>
    </Svg>
  );
  const drawn = useMemo(() => picture, [width, top, year, month, wide, lines, found, gutter, walls]); // eslint-disable-line react-hooks/exhaustive-deps -- only these change it, not the choice of a day
  const far = useMemo(() => behind, [width, height, month, wide, gutter, walls]); // eslint-disable-line react-hooks/exhaustive-deps
  const small = wide ? 'smallStrong' : 'tiny', frame = lit.find((one) => one.line!.day === chosen);
  return (
    <View onLayout={onLayout} style={[{ height }, DRAWN]}>
      {far}
      <View {...{ dataSet: { stay: `${year}-${month}` } }} pointerEvents="box-none" style={{ position: 'absolute', left: g.x, top, width: w, height: height - top }}>
        <View pointerEvents="box-none" style={{ position: 'absolute', left: -g.x, top: -top, width, height }}>
          {drawn}
          {WEEK.map((name, i) => <T key={name} aria-hidden kind={small} color={PAPER} style={[styles.middle, { left: left + g.cell * i, width: g.cell, top: begin - 22 }]}>{name}</T>)}
          <View role="radiogroup" aria-label={`Days of ${MONTHS[month - 1]} ${year}`} style={StyleSheet.absoluteFill} pointerEvents="box-none">
            {frame && <View key={`${year}-${month}`} aria-hidden style={[styles.ring, { width: plate.width + 10, height: 2 * g.lintel + g.window + 15, transform: [{ translateX: frame.x - g.over - 5 }, { translateY: frame.y - 5 }] }, glides(still)]}/>}
            {lit.map(({ number, line, x, y }, i) => (
              <Pressable key={line!.day} role="radio" aria-checked={line!.day === chosen} aria-label={told(line!)} onPress={() => choose(line!.day)} {...keys(i)}
                style={[styles.day, { left: x + g.pane / 2 - g.cell / 2 + (wide ? 4 : 0), width: g.cell - (wide ? 8 : 0), top: y, height: g.floor - 2 }]}>
                <T kind={small} color={COAL} style={[styles.date, { left: (g.cell - (wide ? 8 : 0) - g.pane) / 2 + (wide ? 2 : 0), top: wide ? 1 : 0 }]}>{number}</T>
                <T kind={line!.score ?? line!.trial ? small : wide ? 'small' : 'tinyText'} color={COAL} style={[styles.middle, { left: 0, right: 0, top: g.lintel + g.window + (wide ? 6 : 5) }]}>{(line!.score ?? line!.trial)?.gridcast ?? (line!.state === 'none' ? 'none' : '')}</T>
              </Pressable>
            ))}
          </View>
          {days.filter((one) => !one.lit).map(({ number, x, y }) => <T key={number} aria-hidden kind={small} color={PAPER} style={[styles.date, styles.dark, { left: x + (wide ? 2 : 0), top: y + (wide ? 1 : 0) }]}>{number}</T>)}
          <T role="heading" aria-level={2} kind={wide ? 'sign' : 'unit'} color={PAPER} style={[styles.middle, { left: g.x, width: w, top: shop + (wide ? 5 : 1) }]}>{MONTHS[month - 1]} {year}</T>
        </View>
      </View>
      {children && <View onLayout={({ nativeEvent }) => setPanel(Math.max(panel, Math.ceil(nativeEvent.layout.height)))} style={{ position: 'absolute', top: PANEL, left: g.x + w + 44, width: Math.min(448, width - g.x - w - 84) }}>{children}</View>}
    </View>
  );
}

const styles = StyleSheet.create({
  middle: { position: 'absolute', textAlign: 'center' },
  day: { position: 'absolute', userSelect: 'none' },
  date: { position: 'absolute' },
  dark: { opacity: 0.85 },
  ring: { position: 'absolute', left: 0, top: 0, pointerEvents: 'none', borderWidth: 2.6, borderColor: PAPER, outlineWidth: 2, outlineStyle: 'solid', outlineColor: COAL },
});
