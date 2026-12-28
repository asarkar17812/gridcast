// Gridcast's mark: a water tank on a New York roof, lit like a window, with the forecast's line on it. public/icon.svg is the same
// tank with less detail, assets/icon.png with more.
import Svg, { Path } from 'react-native-svg';

import { PAINTS } from '../street/plan';
import { COAL, YELLOW } from '../theme';

const LEGS = 'M4.5 12V16M11.5 12V16M4.5 12.7L11.5 16M11.5 12.7L4.5 16';
const BARREL = 'M3.5 4.5V11.9Q8 13.3 12.5 11.9V4.5Z';
const LINE = 'M3.5 9.9C6.8 9.9 6.3 7 8.9 7C10.5 7 11 7.6 12.5 8.6';
const ROOF = 'M8 .6L15.2 4.3Q8 5.9 .8 4.3Z';

/** `edge` is the colour of the words beside it, so that its outline and its legs show on every sky. `turn` is how it changes, if not at once. */
export const Mark = ({ size, edge, turn }: { size: number; edge: string; turn?: object }) => (
  <Svg width={size} height={size} viewBox="0 0 16 16" aria-hidden>
    <Path d={LEGS} fill="none" stroke={edge} strokeWidth={1.1} {...{ style: turn }}/>
    <Path d={BARREL} fill={YELLOW}/>
    <Path d={LINE} fill="none" stroke={COAL} strokeWidth={1.4}/>
    <Path d={BARREL} fill="none" stroke={edge} strokeWidth={1} {...{ style: turn }}/>
    <Path d={ROOF} fill={PAINTS.brick} stroke={edge} strokeWidth={1} strokeLinejoin="round" {...{ style: turn }}/>
  </Svg>
);
