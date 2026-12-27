import { useState } from 'react';
import { type GestureResponderEvent, type KeyDownEvent, Platform, type PointerEvent, StyleSheet, View } from 'react-native';
import Svg, { Circle, Line, Polygon, Polyline } from 'react-native-svg';

import type { Day, Hour } from '../api';
import { useColors, useTextScale } from '../theme';
import { T } from './basics';

export const mw = (value: number) => value.toLocaleString('en-US');
/** To the nearest 10. The bands are too wide for the last digit to mean anything. The table has it. */
export const about = (value: number) => mw(Math.round(value / 10) * 10);
export const range = (low: number, high: number, write = about) => `${write(low)} to ${write(high)}`;

/** What the reader has asked to see, besides the forecast. */
export type Shown = { outcome: boolean; operator: boolean };

/** One hour in words, for a screen reader. */
const spoken = (hour: Hour, shown: Shown) => `${hour.name}: forecast about ${about(hour.q50)} megawatts, blue band ${range(hour.q05, hour.q95)}`
  + (shown.outcome ? `, what happened ${about(hour.outcome)}${hour.outside ? ', outside the band' : ''}` : '')
  + (shown.operator ? `, grid operator ${about(hour.baseline)}` : '');

export function Chart({ day, at, shown, height, onHour }: { day: Day; at: number; shown: Shown; height: number; onHour: (at: number) => void }) {
  const colors = useColors();
  const [measured, setWidth] = useState(0);
  const width = measured || 340; // until then the bands and lines are stretched to fit, and the rest is left out
  const { hours } = day;
  const last = hours.length - 1;
  const scale = useTextScale();
  const top = 24 * scale; // room for the name of the hour

  // The scale leaves room for what happened from the start, so that nothing moves when it is shown.
  const all = hours.flatMap((hour) => [hour.q05, hour.q95, hour.baseline, hour.outcome]);
  const step = Math.max(...all) - Math.min(...all) > 3200 ? 1000 : 500;
  const [min, max] = [Math.floor(Math.min(...all) / step) * step, Math.ceil(Math.max(...all) / step) * step];
  const x = (i: number) => (width * i) / last;
  const y = (value: number) => top + ((height - top) * (max - value)) / (max - min);
  const every = [3, 6, 12].find((n) => (n * width) / last > 56 * scale) ?? 24; // hours between two labels
  const named = measured / scale > 230; // room for names inside the chart? Otherwise they stand below it
  const lines = Array.from({ length: (max - min) / step + 1 }, (_, i) => min + i * step);

  type Level = 'q05' | 'q25' | 'q50' | 'q75' | 'q95' | 'baseline' | 'outcome';
  const line = (key: Level) => hours.map((hour, i) => `${x(i).toFixed(1)},${y(hour[key]).toFixed(1)}`);
  const band = (low: Level, high: Level) => [...line(high), ...line(low).reverse()].join(' ');

  const go = (to: number) => onHour(Math.max(0, Math.min(to, last)));
  const point = (offset: number) => { if (measured) go(Math.round((offset / width) * last)); };
  const touch = (event: GestureResponderEvent) => point(event.nativeEvent.locationX);
  const web = Platform.OS !== 'web' ? {} : {
    tabIndex: 0 as const,
    onPointerMove: (event: PointerEvent) => { if (event.nativeEvent.pointerType === 'mouse') point(event.nativeEvent.offsetX); },
    onKeyDown: (event: KeyDownEvent) => {
      const to = { ArrowRight: at + 1, ArrowUp: at + 1, ArrowLeft: at - 1, ArrowDown: at - 1, Home: 0, End: last }[event.nativeEvent.key];
      if (to === undefined) return;
      event.preventDefault();
      go(to);
    },
  };

  return (
    <View style={styles.chart}>
      <View style={styles.scale} aria-hidden>
        <T kind="small" soft style={[styles.unit, { top: -8 * scale }]}>MW</T>
        {lines.map((value) => <T key={value} kind="small" soft style={[styles.mw, { top: y(value) - 10 * scale }]}>{mw(value)}</T>)}
        <T kind="small" style={styles.widest}>{mw(max)}</T>
      </View>
      <View style={styles.plot}>
        <View
          style={[{ height }, Platform.OS === 'web' && ({ cursor: 'crosshair', touchAction: 'pan-y' } as object)]}
          onLayout={(event) => setWidth(event.nativeEvent.layout.width)}
          onStartShouldSetResponder={() => true} onResponderGrant={touch} onResponderMove={touch}
          accessible role="slider" aria-label="Hour of the day"
          aria-valuemin={0} aria-valuemax={last} aria-valuenow={at} aria-valuetext={spoken(hours[at], shown)}
          accessibilityActions={[{ name: 'increment' }, { name: 'decrement' }]}
          onAccessibilityAction={(event) => go(at + (event.nativeEvent.actionName === 'increment' ? 1 : -1))}
          {...web}>
          <View style={StyleSheet.absoluteFill} pointerEvents="none">
            <Svg width="100%" height={height} viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" style={styles.drawing} aria-hidden>
              {lines.map((value) => <Line key={value} x1={0} x2={width} y1={y(value)} y2={y(value)} stroke={colors.grid}/>)}
              <Polygon points={band('q05', 'q95')} fill={colors.range90}/>
              <Polygon points={band('q25', 'q75')} fill={colors.range50}/>
              <Polyline points={line('q95').join(' ')} fill="none" stroke={colors.edge} strokeWidth={1.25}/>
              <Polyline points={line('q05').join(' ')} fill="none" stroke={colors.edge} strokeWidth={1.25}/>
              {shown.operator && <Polyline points={line('baseline').join(' ')} fill="none" stroke={colors.soft} strokeWidth={2} strokeDasharray="5 5"/>}
              <Polyline points={line('q50').join(' ')} fill="none" stroke={colors.ours} strokeWidth={3} strokeLinejoin="round"/>
              {measured > 0 && <Line x1={x(at)} x2={x(at)} y1={top - 4} y2={height} stroke={colors.soft}/>}
              {measured > 0 && <Circle cx={x(at)} cy={y(hours[at].q50)} r={6} fill={colors.ours} stroke={colors.panel} strokeWidth={2.5}/>}
              {shown.outcome && <Polyline points={line('outcome').join(' ')} fill="none" stroke={colors.ink} strokeWidth={2} strokeLinejoin="round"/>}
              {shown.outcome && hours.map((hour, i) => (
                <Circle key={i} cx={x(i)} cy={y(hour.outcome)} r={hour.outside ? 5 : 3.5} fill={hour.outside ? colors.out : colors.ink} stroke={colors.panel} strokeWidth={1.5}/>
              ))}
            </Svg>
            {measured > 0 && <T kind="smallStrong" numberOfLines={1} style={[styles.at, { width: 80 * scale, left: Math.max(-20 * scale, Math.min(x(at) - 40 * scale, width - 62 * scale)) }]}>{hours[at].name}</T>}
            {named && ( // where no example day has a line: above the night, and below the afternoon
              <>
                <View style={[styles.name, { top: top + 4, left: 4, backgroundColor: colors.panel }]}>
                  <T kind="smallStrong" color={colors.link}>Blue band:</T><T kind="small" color={colors.link}>9 times in 10</T>
                </View>
                <View style={[styles.name, { top: top + 0.72 * (height - top), left: '40%', backgroundColor: colors.panel }]}>
                  <T kind="smallStrong" color={colors.link}>Blue line:</T><T kind="small" color={colors.link}>the forecast</T>
                </View>
              </>
            )}
          </View>
        </View>
        <View style={{ height: 28 * scale }} aria-hidden>
          {hours.map((hour, i) => hour.clock % every === 0 && (
            <T key={i} kind="small" soft numberOfLines={1} style={[styles.hour, { width: 80 * scale, left: `${(100 * i) / last}%`, marginLeft: -40 * scale }]}>{hour.name === '12 PM' ? 'Noon' : hour.name}</T>
          ))}
        </View>
        {measured > 0 && !named && <T kind="small" aria-hidden style={styles.below}>Blue line: the forecast. Blue band: 9 times in 10.</T>}
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  chart: { flexDirection: 'row', gap: 10, paddingRight: 8 },
  scale: { alignItems: 'flex-end' },
  unit: { position: 'absolute', right: 0 },
  mw: { position: 'absolute', right: 0 },
  widest: { opacity: 0, height: 0 }, // gives the column its width
  plot: { flex: 1 },
  drawing: { overflow: 'visible' },
  at: { position: 'absolute', top: -2, textAlign: 'center' },
  name: { position: 'absolute', paddingHorizontal: 4 },
  below: { marginTop: 14 },
  hour: { position: 'absolute', top: 8, textAlign: 'center' },
});
