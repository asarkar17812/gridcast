// The two vehicles on the Accuracy screen, seen from above and heading left. Their front bumper is at the drawing's left edge.
import type { ReactNode } from 'react';
import Svg, { Path } from 'react-native-svg';

import { COAL, GLOW, PAPER, TEAL, YELLOW } from '../theme';
import { PAINTS, rect } from './plan';

const LINE = { stroke: COAL, strokeWidth: 2.4, strokeLinejoin: 'round' } as const;

function Vehicle({ width, body, color, children }: { width: number; body: string; color: string; children: ReactNode }) {
  return (
    <Svg width={width} height={width / 2} viewBox="0 0 120 60" aria-hidden>
      <Path d={body} fill={PAPER} stroke={PAPER} strokeWidth={8} strokeLinejoin="round"/>
      <Path d={rect(22, 3, 18, 54) + rect(84, 3, 18, 54)} fill={COAL}/>
      <Path d={body} fill={color} {...LINE}/>
      {children}
    </Svg>
  );
}

/** A yellow cab, with its lamp on the roof. */
export const Cab = ({ width }: { width: number }) => (
  <Vehicle width={width} color={YELLOW} body="M16 8H106Q115 9 116 18V42Q115 51 106 52H16Q4 47 4 30Q4 13 16 8Z">
    <Path d="M8 17l7 -5v7ZM8 43l7 5v-7Z" fill={GLOW} {...LINE} strokeWidth={1.4}/>
    <Path d="M16 17Q28 15 36 17M16 43Q28 45 36 43" fill="none" {...LINE} strokeWidth={1.4}/>
    <Path d="M39 12L51 17V43L39 48Q34 30 39 12ZM101 13L91 17V43L101 47Q105 30 101 13ZM54 11H88L86 15H57ZM54 49H88L86 45H57Z" fill={PAINTS.glass} {...LINE} strokeWidth={1.6}/>
    <Path d="M42 9l-2 -6h5l2 6ZM42 51l-2 6h5l2 -6Z" fill={YELLOW} {...LINE} strokeWidth={1.6}/>
    <Path d={rect(63, 20, 9, 20)} fill={PAPER} {...LINE} strokeWidth={2}/>
    <Path d={[0, 1, 2, 3, 4].map((i) => rect(i % 2 ? 80 : 76, 20 + 4 * i, 4, 4)).join('')} fill={COAL}/>
  </Vehicle>
);

/** The grid operator's van, with a ladder on the roof. */
export const Van = ({ width }: { width: number }) => (
  <Vehicle width={width} color={TEAL} body="M10 7H112Q116 7 116 11V49Q116 53 112 53H10Q4 50 4 44V16Q4 10 10 7Z">
    <Path d="M16 11L28 15V45L16 49Q11 30 16 11Z" fill={PAINTS.glass} {...LINE} strokeWidth={1.6}/>
    <Path d="M20 8l-2 -6h5l2 6ZM20 52l-2 6h5l2 -6Z" fill={TEAL} {...LINE} strokeWidth={1.6}/>
    <Path d="M34 8V52" stroke={COAL} strokeWidth={1.6}/>
    <Path d={[44, 55, 66, 77, 88, 99].map((x) => `M${x} 22V38`).join('') + 'M38 21H108M38 39H108'} stroke={COAL} strokeWidth={6}/>
    <Path d={[44, 55, 66, 77, 88, 99].map((x) => `M${x} 22V38`).join('') + 'M38 21H108M38 39H108'} stroke={PAINTS.trim} strokeWidth={2.8}/>
  </Vehicle>
);
