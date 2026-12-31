// The street beside the map, or below it on a phone, with the line of the chosen district above its roofs. The whole city has the band of its forecast.
import { memo, type ReactNode, useCallback, useMemo, useState } from 'react';
import { StyleSheet, View } from 'react-native';
import Svg, { Rect } from 'react-native-svg';

import type { Hour } from '../api';
import type { Place } from '../places/all';
import type { Light, Skies } from '../street/light';
import { Moment, near, useMoment } from '../street/moment';
import { Labels, useMorph } from '../street/picture';
import { THUMB } from '../street/rail';
import { frame, type Frame, Scene } from '../street/scene';
import { COAL, PAPER, ROAD, useTextScale, YELLOW } from '../theme';
import { FULL } from './numbers';

const NEVER = new Moment(0), SHOWN = { outcome: false, normal: false };
/** The hours in ten thousandths of the picture's height, the lines of its scale in the same, and what those are called. */
export type Line = { hours: Hour[]; marks: number[]; names: string[]; alone: boolean };

/** The room below the street for the hours, their names and the slider. */
export const footOf = (narrow: boolean, scale: number) => (narrow ? 16 : 18) + 24 * scale + THUMB + 4;
export function useFrame(width: number, height: number, top: number, count: number, narrow: boolean, place: Place | null | undefined, line?: Line): Frame | undefined {
  const scale = useTextScale();
  return useMemo(() => (width > 0 && height > 0 ? { ...frame(width, height, top, count, narrow, footOf(narrow, scale), scale, FULL, place), marks: line?.marks ?? [], names: line?.names } : undefined), [width, height, top, count, narrow, scale, place, line?.marks, line?.names]);
}

export const Street = memo(({ width, height, top, narrow, line, place, skies, lights, soft, moment, still, here, bare, time, children }: {
  width: number; height: number; top: number; narrow: boolean; line: Line; place: Place | null | undefined; skies: Skies; lights: Light[]; soft: Light[]; moment: Moment; still: boolean; here: boolean; bare: boolean; time?: number; children?: ReactNode;
}) => {
  const hours = useMorph(line.hours, still, bare), at = useFrame(width, height, top, hours.length, narrow, place, line), [numbers, setNumbers] = useState(''), tell = useCallback((next: string) => setNumbers(next), []);
  if (!at) return null;
  return (
    <>
      <Scene at={at} place={place} hours={hours} skies={skies} lights={lights} soft={soft} time={time} moment={moment} shown={SHOWN} until={NEVER} still={still} here={here} bare={bare} alone={line.alone} paint={line.alone ? PAPER : YELLOW} numbers={numbers}/>
      {!bare && <Labels at={at} place={place} still={still || !here} hours={line.hours} moment={moment} lights={lights} shown={SHOWN} onNumbers={tell} only="scale"/>}
      {children}
    </>
  );
});

/** The hours of the day in the colours of their sky, on the road, as below every street. */
export const Hours = memo(({ at, lights, moment, hours }: { at: Frame; lights: Light[]; moment: Moment; hours: Hour[] }) => {
  const { width, height, street, strip, cell, x } = at, last = hours.length - 1, now = useMoment(moment, (value) => value);
  return (
    <Svg width="100%" height={height - street} viewBox={`0 0 ${width} ${height - street}`} preserveAspectRatio="none" style={[StyleSheet.absoluteFill, { top: street }]}>
      <Rect width={width} height={height - street} fill={ROAD}/>
      {hours.map((_, i) => { const from = i ? x(i) - cell / 2 : 0; return <Rect key={i} x={from} width={(i < last ? x(i) + cell / 2 : width) - from} height={strip} fill={lights[i].sky} stroke={COAL} strokeWidth={1.4}/>; })}
      <Rect x={x(now) - cell / 2 - 1} y={1.5} width={cell + 2} height={strip} fill={lights[near(now, hours)].sky} stroke={PAPER} strokeWidth={3}/>
    </Svg>
  );
});
export const Low = ({ children }: { children: ReactNode }) => <View pointerEvents="box-none" style={StyleSheet.absoluteFill}>{children}</View>;
