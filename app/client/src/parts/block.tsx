// A year as a street: a house for each month, a window for each day with a forecast. Months to come are still scaffolding.
import { useMemo, useState } from 'react';
import { Platform, Pressable, StyleSheet, View } from 'react-native';
import Svg, { Path, Rect } from 'react-native-svg';

import type { Days, Line } from '../api';
import { rect } from '../street/plan';
import { COAL, DRAWN, PAPER, ROAD, useWalls } from '../theme';
import { T } from './basics';
import { MONTHS, shapeOf, useSpan } from './house';
import { Cornice, Scaffold, Shop, SKIES, Skyline, Snow, Tank, WALLS, winter } from './masonry';
import { Glow, lookOf, Panes, type Place } from './window';

type Props = { data: Days; found: Set<string>; open: (month: number) => void };

/** `found` are the days of the chosen kind, the others go dark. A house is a button: a window would be too small for a finger. */
export function Block({ data: { year, days, months }, found, open }: Props) {
  const walls = useWalls(), [width, onLayout] = useSpan();
  const [sign, setSign] = useState<{ line: Line; x: number; y: number }>();
  const plan = useMemo(() => {
    const per = width < 600 ? 3 : width < 1180 ? 6 : 12, one = per === 12, edge = one ? 20 : 8, gap = one ? 0 : 4;
    const lot = (width - 2 * edge - (per - 1) * gap) / per, step = Math.floor((lot - (one ? 12 : 8)) / 7), w = step - 3, h = Math.round(w * (one ? 1.9 : 1.18));
    const pad = one ? 20 : 17, foot = one ? 44 : 34, board = one ? 25 : 19, sky = one ? 96 : 30, road = one ? 0 : 9;
    const tall = 6 * (h + 4) + pad + foot, floor = sky + tall + road;
    const houses = months.map((_, i) => {
      const x = edge + (lot + gap) * (i % per), base = Math.floor(i / per) * floor + sky + tall, top = base - tall, [first, count] = shapeOf(year, i + 1);
      const lines = days.filter(({ day }) => Number(day.slice(5, 7)) === i + 1), left = Math.round(x + (lot - 7 * step) / 2);
      const windows = Array.from({ length: count }, (_, n): Place & { line?: Line } => {
        const line = lines.find(({ day }) => Number(day.slice(8)) === n + 1), at = first + n;
        return { x: left + step * (at % 7) + 1, y: Math.round(top + pad - 1 + Math.floor(at / 7) * (h + 4)), w, h, line, look: line ? lookOf(line, !found.has(line.day)) : { state: 'ahead' } };
      });
      return { month: i, x, top, base, windows, built: lines.length > 0 };
    });
    return { per, one, edge, gap, lot, step, w, h, foot, board, sky, floor, tall, road, houses, height: (floor * 12) / per };
  }, [width, year, days, months, found]);
  const { per, one, edge, gap, lot, foot, board, sky, floor, tall, road, houses, height } = plan;
  const drawn = useMemo(() => (
    <Svg width={width} height={height} aria-hidden style={StyleSheet.absoluteFill}>
      {houses.map(({ month, x, base }) => {
        const from = month % per ? x - gap / 2 : 0;
        return <Rect key={month} x={from} y={base - tall - sky} width={(month % per === per - 1 ? width : x + lot + gap / 2) - from + 0.5} height={sky + tall} fill={walls[SKIES[month]]}/>;
      })}
      {Array.from({ length: 12 / per }, (_, row) => <Skyline key={row} width={width} base={row * floor + sky + tall} share={one ? 0.94 : 0.56} walls={walls}/>)}
      {one && <Path d={rect(-6, height - 120, edge + 4, 121) + rect(width - edge + 2, height - 140, edge + 6, 141)} fill={walls.brown} stroke={COAL} strokeWidth={1.3}/>}
      {houses.filter(({ built }) => !built).map(({ month, x, top, base }) => <Scaffold key={month} x={x} w={lot} top={top} base={base} foot={foot} walls={walls}/>)}
      {houses.filter(({ built }) => built).map(({ month, x, top, base, windows }) => [
        month % 3 === 1 && <Tank key={`tank ${month}`} x={x + lot * 0.7} base={top - 1} w={one ? 21 : 14} h={one ? 34 : 22} walls={walls}/>,
        [0, 3, 8].includes(month) && <Rect key={`roof ${month}`} x={x + lot * 0.2} y={top - 10} width={lot * 0.3} height={12} fill={walls.tar} stroke={COAL} strokeWidth={1.1}/>,
        <Rect key={`wall ${month}`} x={x} y={top} width={lot} height={base - top} fill={walls[WALLS[month % 3]]} stroke={COAL} strokeWidth={1.3}/>,
        <Cornice key={`cornice ${month}`} x={x + 2} y={top} w={lot - 4} fill={month % 2 ? walls.wood : walls.steel} high={6} tooth={4}/>,
        winter(month) && <Snow key={`snow ${month}`} x={x - 3} y={top - 3} w={lot + 6}/>,
        <Glow key={`light ${month}`} all={windows.filter(({ line }) => line)}/>,
        <Panes key={`windows ${month}`} all={windows.filter(({ line }) => line)}/>,
        <Shop key={`shop ${month}`} x={x} y={base - foot} w={lot} h={foot} board={board} small walls={walls}/>,
      ])}
      {road > 0 && Array.from({ length: 12 / per }, (_, row) => <Path key={row} d={rect(0, (row + 1) * floor - road, width, road)} fill={ROAD}/>)}
      {road > 0 && Array.from({ length: 12 / per }, (_, row) => <Path key={row} d={rect(0, (row + 1) * floor - road, width, 3)} fill={walls.stone}/>)}
    </Svg>
  ), [plan, walls, width]); // eslint-disable-line react-hooks/exhaustive-deps -- all the others come from the plan
  /** A mouse reads one window at a time. */
  const point = (month: number) => (Platform.OS !== 'web' ? {} : {
    onPointerMove: ({ nativeEvent }: { nativeEvent: PointerEvent }) => {
      if (nativeEvent.pointerType !== 'mouse') return;
      const house = (nativeEvent.currentTarget ?? nativeEvent.target) as HTMLElement, { x, top, windows } = houses[month];
      const box = (house.closest('[data-house]') ?? house).getBoundingClientRect(), px = nativeEvent.clientX - box.left + x, py = nativeEvent.clientY - box.top + top;
      const over = windows.find((each) => px >= each.x - 1.5 && px < each.x + each.w + 1.5 && py >= each.y - 2 && py < each.y + each.h + 2);
      if (over?.line !== sign?.line) setSign(over?.line && { line: over.line, x: over.x, y: over.y });
    },
    onPointerLeave: () => setSign(undefined),
  }) as object;
  return (
    <View onLayout={onLayout} style={[{ height }, DRAWN]}>
      {drawn}
      {sign && <View pointerEvents="none" style={[styles.frame, { left: sign.x - 4, top: sign.y - 4, width: plan.w + 8, height: plan.h + 8 }]}/>}
      {houses.map(({ month, x, top, base, built }) => {
        const { days: many, miss, over } = months[month], name = one ? MONTHS[month] : MONTHS[month].slice(0, 3);
        const place = { left: x, width: lot, top, height: base - top }, kind = one ? 'phoneSign' : 'sill', short = one && lot < 104 ? name.slice(0, 3) : name;
        if (!built) return <View key={month} style={[styles.house, place]} aria-hidden><View style={[styles.plate, { top: base - top - foot + 4 }]}><T kind={kind} color={COAL} style={styles.middle}>{short}</T></View></View>;
        return (
          <Pressable key={month} role="button" {...{ dataSet: { house: '', spot: `${year}-${month + 1}` } }} style={[styles.house, place]} onPress={() => open(month + 1)} {...point(month)}
            aria-label={`${MONTHS[month]} ${year}${miss ? `, ${many} days scored${over ? '' : ' so far'}. Gridcast ${miss.gridcast} megawatts off on average, simple rule ${miss.simple_rule}, grid operator ${miss.operator}` : ''}. Show the month`}>
            <T aria-hidden kind={kind} color={PAPER} style={[styles.name, { top: base - top - foot + (one ? 3 : 1) }]}>{short}</T>
          </Pressable>
        );
      })}
      {sign && (
        <View pointerEvents="none" aria-hidden style={[styles.sign, sign.x > width / 2 ? { right: width - sign.x - plan.w - 4 } : { left: sign.x - 4 }, { top: sign.y - 48 }]}>
          <T kind="smallStrong" color={COAL} numberOfLines={1}>{sign.line.title}{sign.line.score ? `: ${sign.line.score.gridcast} MW off` : sign.line.state === 'none' ? ': no score' : ': no score yet'}</T>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  house: { position: 'absolute', userSelect: 'none' },
  name: { position: 'absolute', left: 0, right: 0, textAlign: 'center' },
  middle: { textAlign: 'center' },
  plate: { position: 'absolute', alignSelf: 'center', minWidth: 48, height: 24, justifyContent: 'center', paddingHorizontal: 6, backgroundColor: PAPER, borderWidth: 1.2, borderColor: COAL },
  sign: { position: 'absolute', backgroundColor: PAPER, borderWidth: 2, borderColor: COAL, paddingHorizontal: 10, paddingVertical: 6 },
  frame: { position: 'absolute', borderWidth: 2.4, borderColor: PAPER, outlineWidth: 2, outlineStyle: 'solid', outlineColor: COAL },
});
