// How far off both forecasts were, as a distance on the road: the red line is what happened, and each rider stops as far
// from it as that forecast missed on average. The scale starts at the line.
import { StyleSheet, View } from 'react-native';
import Svg, { Line, Path } from 'react-native-svg';

import type { Scores } from '../api';
import { LOOKS, Rider } from '../street/people';
import { PAINTS, rect } from '../street/plan';
import { DRAWN, PAPER, RED, ROAD, useColors, useMargin, usePage, useScreenKnown, useTextScale, useWide, YELLOW } from '../theme';
import { T, Unseen } from './basics';
import { useOwn } from './daily';

type Group = Scores['groups'][number];
const BIG = 1.3; // from this text size on, the road is too short for words

/** The crossing that everybody stops in front of. */
const Crossing = ({ width, pitch }: { width: number; pitch: number }) => (
  <Svg width={width} height="100%" aria-hidden style={styles.crossing}>
    <Path d={Array.from({ length: 60 }, (_, i) => rect(0, 5 + pitch * i, width - 5, pitch / 2)).join('')} fill={PAPER}/>
  </Svg>
);

export const AZURE = '#58bcc8'; // the operator's teal, light enough for the asphalt
type Who = 'Gridcast' | 'Grid operator';
const LONG = { wide: 62, narrow: 42 }; // a bike, in points
/** Somebody on a bike, whose front wheel is at the drawing's left edge. Gridcast wears yellow. */
function Bike({ who, width }: { who: Who; width: number }) {
  const color = who === 'Gridcast' ? YELLOW : AZURE, look = who === 'Gridcast' ? LOOKS.office : LOOKS.red;
  return (
    <Svg width={width} height={width * 1.12} viewBox="-18 -40.3 36 40.3" style={styles.left} aria-hidden>
      <Rider look={{ ...look, top: color, legs: '#5d6d78', bag: undefined, long: false }} pose={0} tint={(paint) => paint} bike={color} wheel={PAPER}/>
    </Svg>
  );
}

function Lane({ mw, most, end, who, name }: { mw: number; most: number; end: number; who: Who; name: boolean }) {
  const wide = useWide();
  const scale = useTextScale();
  const long = wide ? LONG.wide : LONG.narrow, own = useOwn(), called = who === 'Gridcast' ? own : who;
  const at = `${(100 * mw) / most}%` as const;
  const behind = scale >= BIG && mw < most / 2; // large numbers don't fit between the line and the rider
  const number = <T kind={wide ? 'sign' : 'phoneSign'} color={PAPER} aria-label={`${called} ${mw} megawatts`} style={styles.number}>{mw}</T>;
  return (
    <View role="cell" style={[styles.lane, { height: Math.max(wide ? 74 : 52, 34 * scale), marginRight: end }]}>
      <View style={[styles.gap, { width: at }]}>
        <Svg width="100%" height={2} aria-hidden style={styles.chalk}><Line x1={5} x2="100%" y1={1} y2={1} stroke={PAPER} strokeWidth={2} strokeDasharray="6 4"/></Svg>
        {!behind && number}
      </View>
      <View style={[styles.rider, { left: at }]}>
        <Bike who={who} width={long}/>
        {name && <T aria-hidden kind={wide ? 'strong' : 'smallStrong'} color={PAPER} numberOfLines={1} style={styles.name}>{called}</T>}
        {behind && number}
      </View>
    </View>
  );
}

function Verdict({ group }: { group: Group }) {
  const wide = useWide();
  return (
    <>
      <T role="rowheader" kind="strong">{group.name}</T>
      <View role="cell" style={styles.verdict}><T kind={wide ? 'sign' : 'phoneSign'}>{group.verdict}</T><T>({group.interval})</T></View>
    </>
  );
}

export function Road({ groups }: { groups: Group[] }) {
  const colors = useColors(), own = useOwn();
  const wide = useWide();
  const scale = useTextScale();
  const most = Math.ceil(Math.max(...groups.flatMap((group) => [group.operator_mw, group.gridcast_mw])) / 50) * 50;
  const label = scale < BIG;
  const page = usePage(), width = useScreenKnown() ? page : 0, margin = useMargin();
  const crossing = wide ? 64 : 26, room = width - (wide ? 370 + margin : 0) - crossing - 12;
  // The first riders have their names beside them, which need a place on the road too.
  const named = room - (wide ? LONG.wide + (own === 'Gridcast' ? 134 : 156) * scale : LONG.narrow + (own === 'Gridcast' ? 116 : 136) * scale), farthest = Math.max(groups[0].gridcast_mw, groups[0].operator_mw) / most;
  const end = Math.max(wide ? 128 + margin : 72, width && label ? room - named / farthest : 0);
  const ticks = Array.from({ length: Math.floor(most / 100) + 1 }, (_, i) => i * 100);
  const lines = (
    <View aria-hidden style={[StyleSheet.absoluteFill, { left: crossing + 12, right: end }]}>
      {ticks.slice(1).map((mw) => <View key={mw} style={[styles.tick, { left: `${(100 * mw) / most}%` }]}/>)}
    </View>
  );
  return (
    <View role="table" aria-label="Average miss in megawatts, January to November 2026">
      <View role="row" style={styles.hidden}>
        {['Hours', 'The misses compared', own, 'Grid operator'].map((name) => <View key={name} role="columnheader"><Unseen>{name}</Unseen></View>)}
      </View>
      {!label && (
        <View aria-hidden style={[styles.key, wide && { paddingLeft: 40 + margin }]}>
          <View style={styles.pair}><Bike who="Gridcast" width={36}/><T kind="strong">{own}</T></View>
          <View style={styles.pair}><Bike who="Grid operator" width={36}/><T kind="strong">Grid operator</T></View>
        </View>
      )}
      {groups.map((group, i) => (
        <View key={group.name} role="row" style={wide && styles.row}>
          <View style={[styles.words, wide && [styles.wideWords, { width: 360 + margin, paddingLeft: 40 + margin }], { borderColor: colors.rule }]}><Verdict group={group}/></View>
          <View style={[styles.road, wide && styles.wideRoad]}>
            <Crossing width={crossing} pitch={wide ? 24 : 17}/>
            <View aria-hidden style={[styles.red, { left: crossing }]}/>
            {lines}
            <View style={{ paddingLeft: crossing + 12 }}>
              <Lane who="Gridcast" mw={group.gridcast_mw} most={most} end={end} name={label && !i}/>
              <Lane who="Grid operator" mw={group.operator_mw} most={most} end={end} name={label && !i}/>
              {label && i === groups.length - 1 && (
                <View aria-hidden style={{ height: 22 * scale, marginRight: end }}>
                  {ticks.map((mw) => <T key={mw} kind="small" color={PAPER} numberOfLines={1} style={[styles.scale, { left: `${(100 * mw) / most}%`, width: 74 * scale }]}>{mw}{mw === ticks.at(-1) ? ' MW' : ''}</T>)}
                </View>
              )}
            </View>
          </View>
        </View>
      ))}
    </View>
  );
}

const styles = StyleSheet.create({
  hidden: { position: 'absolute' },
  row: { flexDirection: 'row' },
  words: { paddingHorizontal: 16, paddingTop: 16, paddingBottom: 10, gap: 2 },
  wideWords: { justifyContent: 'center', borderTopWidth: 1.5 },
  verdict: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'baseline', columnGap: 8, rowGap: 2 },
  road: { ...DRAWN, backgroundColor: ROAD, paddingVertical: 8, overflow: 'hidden', borderTopWidth: 6, borderColor: PAINTS.stone },
  wideRoad: { flex: 1, borderTopWidth: 3, borderColor: PAPER, paddingVertical: 14, borderLeftWidth: 10 },
  crossing: { position: 'absolute', left: 0, top: 0 },
  red: { position: 'absolute', top: 0, bottom: 0, width: 12, backgroundColor: RED, borderColor: '#ffffff', borderLeftWidth: 2, borderRightWidth: 2 },
  tick: { position: 'absolute', top: 0, bottom: 0, width: 1.5, marginLeft: -0.75, backgroundColor: PAPER, opacity: 0.3 },
  lane: { justifyContent: 'center' },
  gap: { alignItems: 'center', justifyContent: 'center' },
  chalk: { position: 'absolute', left: 0, right: 0, top: '50%', marginTop: -1 },
  key: { paddingHorizontal: 16, paddingBottom: 10, gap: 6 },
  pair: { flexDirection: 'row', alignItems: 'center', gap: 12 },
  left: { transform: [{ scaleX: -1 }] },
  number: { backgroundColor: ROAD, paddingHorizontal: 7 },
  rider: { position: 'absolute', flexDirection: 'row', alignItems: 'center' },
  scale: { position: 'absolute', marginLeft: 6 },
  name: { marginLeft: 10, backgroundColor: ROAD, paddingHorizontal: 4 },
});
