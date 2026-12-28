// Gridcast's mark: a water tank on a New York roof, lit like a window, with the forecast's line on it. The same drawing is in
// public/icon.svg, and with more detail in assets/icon.png.
import Svg, { Path } from 'react-native-svg';

import { PAINTS } from '../street/plan';
import { COAL, YELLOW } from '../theme';

const BARREL = 'M3.5 4.5V11.5Q8 13 12.5 11.5V4.5Z';

/** `edge` is the colour of the words beside it, so that its outline shows on a dark sky too. `turn` is how it changes, if not at once. */
export const Mark = ({ size, edge, turn }: { size: number; edge: string; turn?: object }) => (
  <Svg width={size} height={size} viewBox="0 0 16 16" aria-hidden>
    <Path d="M5 12.6L11 16M11 12.6L5 16" stroke={PAINTS.wood} strokeWidth={0.8}/>
    <Path d="M4.75 11.5V16M11.25 11.5V16" stroke={PAINTS.wood} strokeWidth={1.5}/>
    <Path d={BARREL} fill={YELLOW}/>
    <Path d="M3.5 9.5H5C7 9.5 6.4 7.5 8.6 7.5H10.2C11.2 7.5 11.7 8 12.5 8.6" fill="none" stroke={COAL} strokeWidth={1.15}/>
    <Path d={BARREL} fill="none" stroke={edge} strokeWidth={1} {...{ style: turn }}/>
    <Path d="M8 .8L14.8 4.5H1.2Z" fill={PAINTS.brick} stroke={edge} strokeWidth={1} strokeLinejoin="round" {...{ style: turn }}/>
  </Svg>
);
