// Who is out on the street: people on foot and on bikes, a dog, guests at the café, and late at night a rat. They keep to the
// hour, the season and the weather. No number depends on them.
import type { ReactNode } from 'react';
import { StyleSheet, View } from 'react-native';
import Svg, { Circle, G, Path } from 'react-native-svg';

import { COAL } from '../theme';
import { Fade } from './fade';
import { type Light, lit, mix, type Skies } from './light';
import { type Moment, near, useMoment } from './moment';
import { PAINTS } from './plan';
import type { Frame } from './scene';
import { Loop } from './weather';

const EDGE = { stroke: COAL, strokeWidth: 1.1, strokeLinejoin: 'round', strokeLinecap: 'round' } as const;

type Look = { skin: string; hair: string; top: string; legs: string; bag?: 'pack' | 'tote'; long?: boolean };
export const LOOKS = {
  office: { skin: '#8d5a3c', hair: '#1d1a18', top: '#2f7f86', legs: '#3a4650', bag: 'pack' },
  red: { skin: '#eebd96', hair: '#6b3a20', top: '#cf4a34', legs: '#2c3b52', bag: 'tote', long: true },
  walker: { skin: '#c98f62', hair: '#e6e2d6', top: '#7a9a55', legs: '#6d5a48' },
  rider: { skin: '#b87d52', hair: '#1d1a18', top: '#ef8a2c', legs: '#2f3d46' },
  late: { skin: '#5e3b28', hair: '#1d1a18', top: '#b79ad0', legs: '#39404c', long: true },
} satisfies Record<string, Look>;

type Dress = { coat: boolean; umbrella: boolean };
type Pose = 0 | 1; // two drawings take turns, and somebody walks

/** A limb: a line with an edge. */
const Limb = ({ d, color, wide = 2.7 }: { d: string; color: string; wide?: number }) => (
  <>
    <Path d={d} fill="none" stroke={COAL} strokeWidth={wide + 1.9} strokeLinecap="round" strokeLinejoin="round"/>
    <Path d={d} fill="none" stroke={color} strokeWidth={wide} strokeLinecap="round" strokeLinejoin="round"/>
  </>
);

function Head({ x, y, look, hat, tint }: { x: number; y: number; look: Look; hat?: string; tint: (color: string) => string }) {
  return (
    <G transform={`translate(${x} ${y})`}>
      {look.long && <Path d="M-3.4 -1.6Q-5.6 3.4 -3.8 5.6Q-1 6 0 2Z" fill={tint(look.hair)} {...EDGE}/>}
      <Circle r={3.7} fill={tint(look.skin)} {...EDGE}/>
      <Path d="M-3.6 1.4Q-4.8 -3.8 -0.4 -4.2Q3.4 -4.4 3.5 -1.6Q0.6 -2.4 -0.8 -0.6Q-1.4 1.8 -3.6 1.4Z" fill={tint(look.hair)} stroke={COAL} strokeWidth={0.7}/>
      {hat && <Path d="M-4.2 -1Q-4 -5.4 0.2 -5.4Q4 -5.2 4.2 -1ZM-0.9 -5.6a1.4 1.4 0 1 1 2.6 0Z" fill={tint(hat)} {...EDGE}/>}
    </G>
  );
}

/** Somebody on foot, heading right. The feet are at zero. */
function Walker({ look, dress: { coat, umbrella }, pose, tint }: { look: Look; dress: Dress; pose: Pose; tint: (color: string) => string }) {
  const hem = coat ? -6.6 : -10.4;
  return (
    <>
      <Limb d={pose ? 'M0.4 -11L2.4 -6L0.2 -2.6' : 'M0.4 -11L4.8 -1.4'} color={tint(look.legs)}/>
      <Limb d={pose ? 'M-0.2 -11L-0.4 -1.2' : 'M-0.2 -11L-3 -5.6L-5.8 -2'} color={tint(look.legs)}/>
      <Path d={pose ? 'M-1.2 -0.5h3.4M0 -1.9l2.6 0.8' : 'M4 -0.5h3.2M-6.6 -1.4l2.2 1'} fill="none" stroke={COAL} strokeWidth={2} strokeLinecap="round"/>
      {look.bag === 'pack' && <Path d="M-3 -20Q-8.4 -20.4 -7.8 -12.4H-3Z" fill={tint('#e2b13c')} {...EDGE}/>}
      <Path d={`M-3.3 -20.2Q-0.4 -22.8 3.2 -20.2L${coat ? 5 : 4.2} ${hem}H${coat ? -5 : -4}Z`} fill={tint(look.top)} {...EDGE}/>
      {look.bag === 'tote' && <Path d="M-5.4 -11.6h5v6h-5ZM-4.6 -11.6Q-3 -16 -1.2 -11.6" fill={tint(PAINTS.trim)} {...EDGE}/>}
      <Limb d={umbrella ? 'M0.4 -18.4L3.6 -15.6L4 -19' : pose ? 'M0 -18.4L-0.8 -13' : 'M0.4 -18.4L3.8 -13.4'} color={tint(coat || umbrella ? look.top : look.skin)} wide={2}/>
      <Head x={0.7} y={-25.4} look={look} hat={coat ? (look.top === LOOKS.red.top ? '#3f6a80' : '#cf4a34') : undefined} tint={tint}/>
      {umbrella && <Path d="M4 -17V-36" stroke={COAL} strokeWidth={1.5}/>}
      {umbrella && <Path d="M-10 -32.4Q-7 -42 4 -42.4Q15 -42 18 -32.4Q15.2 -34.6 12.6 -32.4Q8.4 -35 4 -32.4Q-0.4 -35 -4.6 -32.4Q-7.2 -34.6 -10 -32.4Z" fill={tint(look.top === LOOKS.red.top ? '#e2b13c' : '#cf4a34')} {...EDGE}/>}
    </>
  );
}

function Dog({ pose, tint }: { pose: Pose; tint: (color: string) => string }) {
  return (
    <>
      <Path d="M3.6 -13.6Q11 -7.6 19.6 -10.6" fill="none" stroke={COAL} strokeWidth={0.9}/>
      <Path d={pose ? 'M12.4 -4.6V-0.6M20 -4.6V-0.6' : 'M12.4 -4.6L10.4 -0.6M12.8 -4.6L14.6 -0.6M19.8 -4.6L18 -0.6M20.2 -4.6L22 -0.6'} fill="none" stroke={COAL} strokeWidth={2.2} strokeLinecap="round"/>
      <Path d={pose ? 'M11 -8Q7.6 -9.6 8 -12.6' : 'M11 -8Q6.6 -8.6 6.4 -11.6'} fill="none" stroke={COAL} strokeWidth={2} strokeLinecap="round"/>
      <Path d="M10.4 -8.8H18.6L19.6 -13L18.8 -15.6L21.6 -14Q24 -13.6 24.4 -11.8L27.4 -11Q27 -8.6 23.6 -8.8L22 -4.2H11.4Q9.4 -5.4 10.4 -8.8Z" fill={tint('#c58a4a')} {...EDGE}/>
      <Circle cx={22.6} cy={-12} r={0.7} fill={COAL}/>
    </>
  );
}

/** Somebody on a bike, heading right. The wheels stand on zero. */
export function Rider({ look, pose, tint, bike, wheel = COAL }: { look: Look; pose: Pose; tint: (color: string) => string; bike: string; wheel?: string }) {
  const leg = pose ? 'M-5 -20L1.6 -16.4L0.6 -9.6' : 'M-5 -20L0.8 -13.4L-1.6 -4.8';
  return (
    <>
      {[-10.5, 10.5].map((x) => <G key={x}><Circle cx={x} cy={-7.2} r={6.4} fill="none" stroke={wheel} strokeWidth={2.2}/><Circle cx={x} cy={-7.2} r={1.2} fill={wheel}/></G>)}
      <Limb d={pose ? 'M-5 -20L0.6 -13.6L-1.2 -5' : 'M-5 -20L1.8 -16.6L0.8 -9.8'} color={tint(look.legs)} wide={2.2}/>
      <Limb d="M-10.5 -7.2L-5 -15.6H6.4L-0.6 -7.2ZM-0.6 -7.2L-5.6 -17.6M10.5 -7.2L6 -18.4" color={tint(bike)} wide={1.3}/>
      <Path d="M-8 -18.2H-3.2M5.2 -18.8L9.4 -19.8" stroke={COAL} strokeWidth={2.2} strokeLinecap="round"/>
      <Limb d={leg} color={tint(look.legs)}/>
      <Path d="M-7.8 -18.8L-2.4 -29.6Q0.6 -31.8 3 -29L-1.6 -18Z" fill={tint(look.top)} {...EDGE}/>
      <Limb d="M1 -28L3.6 -22.4L8 -20.4" color={tint(look.top)} wide={2.1}/>
      <Head x={4.2} y={-33.6} look={look} tint={tint}/>
      <Path d="M-0.4 -34Q0 -39 4.6 -39Q9 -38.6 9 -34.8L8 -34.2Z" fill={tint(bike)} {...EDGE}/>
    </>
  );
}

/** A guest at a table, facing right. */
const Guest = ({ look, tint }: { look: Look; tint: (color: string) => string }) => (
  <>
    <Path d="M-4.6 -9V-18M-4.6 -8.4H3M-3.8 -8.4V0M2.4 -8.4V0" fill="none" stroke={COAL} strokeWidth={1.5}/>
    <Limb d="M-1 -10L5 -10L5.4 -1.4" color={tint(look.legs)}/>
    <Path d="M-3.8 -19Q-0.6 -21.6 2 -19L2.4 -9H-3.6Z" fill={tint(look.top)} {...EDGE}/>
    <Limb d="M-0.4 -17.4L3 -13.8L7 -14.8" color={tint(look.skin)} wide={1.9}/>
    <Head x={-0.4} y={-24.2} look={look} tint={tint}/>
  </>
);

/** The table outside the café, for the warm and dry months. */
function Table({ guests, tint }: { guests: boolean; tint: (color: string) => string }) {
  return (
    <>
      {guests && <G transform="translate(-13 0)"><Guest look={LOOKS.late} tint={tint}/></G>}
      {guests && <G transform="translate(13 0) scale(-1 1)"><Guest look={LOOKS.office} tint={tint}/></G>}
      <Path d="M0 -12V-1M-4 -0.6H4M0 -12V-37" stroke={COAL} strokeWidth={1.7} strokeLinecap="round"/>
      <Path d="M-7.4 -13.4H7.4V-11.6H-7.4Z" fill={tint(PAINTS.trim)} {...EDGE}/>
      <Path d="M-3.4 -13.6v-2.6h2.6v2.6ZM2 -13.6v-2.6h2.6v2.6Z" fill="#ffffff" stroke={COAL} strokeWidth={0.8}/>
      <Path d="M-19 -33.6L0 -41L19 -33.6Z" fill={tint(PAINTS.trim)} {...EDGE}/>
      <Path d="M-19 -33.6L-9.5 -37.3L-6.4 -33.6ZM6.4 -33.6L0 -41L-6.4 -33.6L-2 -33.6L0 -39L2 -33.6ZM19 -33.6L9.5 -37.3L6.4 -33.6Z" fill={tint('#cf4a34')} stroke={COAL} strokeWidth={0.6}/>
    </>
  );
}

const Rat = ({ tint }: { tint: (color: string) => string }) => (
  <>
    <Path d="M-6 -1.6Q-10 0.4 -12.4 -2Q-14 -3.8 -16.4 -2" fill="none" stroke={COAL} strokeWidth={1.4} strokeLinecap="round"/>
    <Path d="M-6.6 -0.6Q-8 -6 -2 -6.2Q3 -6.2 7.4 -1.8L6.4 -0.6Z" fill={tint('#a08c78')} {...EDGE}/>
    <Circle cx={2.2} cy={-5.6} r={1.5} fill={tint('#d8a79a')} stroke={COAL} strokeWidth={0.9}/>
    <Circle cx={4.6} cy={-3} r={0.6} fill={COAL}/>
  </>
);

const Bags = ({ tint }: { tint: (color: string) => string }) => (
  <Path d="M-13 0Q-16 -9 -9 -11L-10 -14H-6L-7 -11Q-1 -9 -2 0ZM-1 0Q-5 -12 3 -14.4L2 -17.4H7L5.4 -14.4Q13 -12 10 0ZM9 0Q7 -7 12 -8.6L11.4 -11H15L14 -8.6Q19 -7 17 0Z" fill={tint('#39464a')} {...EDGE}/>
);

const BOX = { x: 22, up: 46, w: 54, h: 48 };
/** A small sheet around somebody, whose feet are at this view's corner. */
const Sheet = ({ k, left, children }: { k: number; left?: boolean; children: ReactNode }) => (
  <Svg width={BOX.w * k} height={BOX.h * k} viewBox={`${-BOX.x} ${-BOX.up} ${BOX.w} ${BOX.h}`} style={{ position: 'absolute', left: -(left ? BOX.w - BOX.x : BOX.x) * k, top: -BOX.up * k, transform: [{ scaleX: left ? -1 : 1 }] }}>{children}</Svg>
);

type Out = { who: keyof typeof LOOKS; hours: [from: number, to: number][]; start: number; left?: boolean; dog?: boolean; bike?: boolean };
const OUT: Out[] = [ // `start` is how far along the street each one is at first
  { who: 'office', hours: [[6, 19]], start: 0.16 },
  { who: 'red', hours: [[8, 21]], start: 0.64, left: true },
  { who: 'walker', hours: [[7, 9], [16, 20]], start: 0.56, dog: true },
  { who: 'rider', hours: [[7, 18]], start: 0.3, bike: true },
  { who: 'late', hours: [[21, 24], [0, 0]], start: 0.24 },
];
const within = (hours: Out['hours'], clock: number) => hours.some(([from, to]) => clock >= from && clock <= to);

/** Everybody on the street at this moment. Never more than four at once, and on a phone fewer fit. */
export function People({ at: { width, street, narrow, plan }, skies, moment, light }: { at: Frame; skies: Skies; moment: Moment; light: (hour: number) => Light }) {
  const hour = useMoment(moment, (now) => near(now, skies.hours)), { clock } = skies.hours[hour], now = light(hour);
  const k = narrow ? 0.94 : 1.12, sx = width / plan.base, tint = (color: string) => (now.moon ? mix(lit(color, now), color, 0.4) : lit(color, now)); // who is out at night is still seen
  const wet = now.falls === 'rain', snowy = now.falls === 'snow' || !!skies.snow, cold = snowy || skies.month < 4 || skies.month > 10;
  const night = clock > 22 || clock < 5, long = Math.max(width, 900) + 80; // a phone shows only a part of the way, so fewer people
  const dress = { coat: cold && !wet, umbrella: wet };
  return (
    <View style={[styles.ground, { top: street }]}>
      <Fade on={!cold && !wet} style={{ position: 'absolute', left: plan.table * sx }}><Sheet k={k}><Table guests={clock >= 8 && clock <= 22} tint={tint}/></Sheet></Fade>
      {OUT.map(({ who, hours, start, left, dog, bike }) => {
        const far = bike ? long * 2 : long, pace = bike ? 95 : 27; // points a second
        const drawn = (pose: Pose) => (
          <Sheet k={k} left={left}>
            {bike ? <Rider look={LOOKS[who]} pose={pose} tint={tint} bike="#2f7f86"/> : <><Walker look={LOOKS[who]} dress={dress} pose={pose} tint={tint}/>{dog && <Dog pose={pose} tint={tint}/>}</>}
          </Sheet>
        );
        return (
          <Fade key={who} on={within(hours, clock) && !((bike || dog) && (wet || snowy))}>
            <Loop way={left ? 'west' : 'east'} lasts={(far / pace) * 1000} after={start / (bike ? 2 : 1)} far={far} style={{ left: -40, top: bike ? 1 : -3, width: far }}>
              <Loop way="first" lasts={bike ? 760 : 620}>{drawn(0)}</Loop>
              <Loop way="second" lasts={bike ? 760 : 620}>{drawn(1)}</Loop>
            </Loop>
          </Fade>
        );
      })}
      <Fade on={night}>
        <Loop way="sneak" after={0.45} far={(plan.subway - plan.bags) * sx} style={{ left: plan.bags * sx, width: (plan.subway - plan.bags) * sx }}><Sheet k={k * 0.95}><Rat tint={tint}/></Sheet></Loop>
        <View style={{ position: 'absolute', left: plan.bags * sx }}><Sheet k={k}><Bags tint={tint}/></Sheet></View>
      </Fade>
    </View>
  );
}

const styles = StyleSheet.create({
  ground: { position: 'absolute', left: 0, right: 0, height: 0 },
});
