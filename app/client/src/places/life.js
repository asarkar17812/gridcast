// Who lives in the drawings: people, animals, boats and trains, and how they move. The people are those of the app
// (app/client/src/street/people.tsx). Everybody is drawn with the feet at zero, heading right.
import { COAL, paint, PAPER } from './light.js';
import { at, dice, G, HIGH, P, WIDE } from './pen.js';

const b = (color) => paint(P[color] ?? color, 'body');
const E = `stroke="${COAL}" stroke-width="1.1" stroke-linejoin="round" stroke-linecap="round"`;
const shape = (d, color, extra = E) => `<path d="${d}" fill="${b(color)}" ${extra}/>`;
const ink = (d, wide = 1.6) => `<path d="${d}" fill="none" stroke="${COAL}" stroke-width="${wide}" stroke-linecap="round" stroke-linejoin="round"/>`;
const limb = (d, color, wide = 2.7) => `<path d="${d}" fill="none" stroke="${COAL}" stroke-width="${wide + 1.9}" stroke-linecap="round" stroke-linejoin="round"/><path d="${d}" fill="none" stroke="${b(color)}" stroke-width="${wide}" stroke-linecap="round" stroke-linejoin="round"/>`;
const ball = (x, y, r, color, extra = E) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${b(color)}" ${extra}/>`;
const eye = (x, y, r = 0.7) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${COAL}"/>`;

export const LOOKS = {
  office: { skin: '#8d5a3c', hair: '#1d1a18', top: '#2f7f86', legs: '#3a4650', bag: 'pack', hat: '#cf4a34' },
  red: { skin: '#eebd96', hair: '#6b3a20', top: '#cf4a34', legs: '#2c3b52', bag: 'tote', long: true, hat: '#3f6a80' },
  green: { skin: '#c98f62', hair: '#e6e2d6', top: '#7a9a55', legs: '#6d5a48', hat: '#cf4a34' },
  rider: { skin: '#b87d52', hair: '#1d1a18', top: '#ef8a2c', legs: '#2f3d46', hat: '#3f6a80' },
  lilac: { skin: '#5e3b28', hair: '#1d1a18', top: '#b79ad0', legs: '#39404c', long: true, hat: '#e2b13c' },
  blue: { skin: '#d9a37c', hair: '#3a2a20', top: '#4c7fa8', legs: '#5a4a3c', hat: '#e2b13c' },
  gold: { skin: '#7a4a30', hair: '#1d1a18', top: '#e2b13c', legs: '#2f4a4a', hat: '#2f7f86' },
  pink: { skin: '#f0c7a6', hair: '#b4562b', top: '#e58fa0', legs: '#3f5a6a', long: true, hat: '#7a9a55' },
};

const head = (x, y, look, hat) => `<g transform="translate(${x} ${y})">${look.long ? shape('M-3.4 -1.6Q-5.6 3.4 -3.8 5.6Q-1 6 0 2Z', look.hair) : ''}${ball(0, 0, 3.7, look.skin)}<path d="M-3.6 1.4Q-4.8 -3.8 -0.4 -4.2Q3.4 -4.4 3.5 -1.6Q0.6 -2.4 -0.8 -0.6Q-1.4 1.8 -3.6 1.4Z" fill="${b(look.hair)}" stroke="${COAL}" stroke-width=".7"/>${hat ? shape('M-4.2 -1Q-4 -5.4 0.2 -5.4Q4 -5.2 4.2 -1ZM-0.9 -5.6a1.4 1.4 0 1 1 2.6 0Z', hat) : ''}</g>`;
const UMBRELLA = 'M-10 -32.4Q-7 -42 4 -42.4Q15 -42 18 -32.4Q15.2 -34.6 12.6 -32.4Q8.4 -35 4 -32.4Q-0.4 -35 -4.6 -32.4Q-7.2 -34.6 -10 -32.4Z';

function figure(look, pose, { coat, umbrella, push, run } = {}) {
  const hem = coat ? -6.6 : -10.4, arm = coat || umbrella ? look.top : look.skin;
  return limb(pose ? 'M0.4 -11L2.4 -6L0.2 -2.6' : run ? 'M0.4 -11L5 -7L6.4 -2' : 'M0.4 -11L4.8 -1.4', look.legs) + limb(pose ? 'M-0.2 -11L-0.4 -1.2' : run ? 'M-0.2 -11L-3 -6L-8 -5.4' : 'M-0.2 -11L-3 -5.6L-5.8 -2', look.legs)
    + ink(pose ? 'M-1.2 -0.5h3.4M0 -1.9l2.6 0.8' : run ? 'M5.6 -1h3.2M-9 -4.6l1.2 2' : 'M4 -0.5h3.2M-6.6 -1.4l2.2 1', 2)
    + (look.bag === 'pack' && !push && !run ? shape('M-3 -20Q-8.4 -20.4 -7.8 -12.4H-3Z', 'yellow') : '')
    + shape(`M-3.3 -20.2Q-0.4 -22.8 3.2 -20.2L${coat ? 5 : 4.2} ${hem}H${coat ? -5 : -4}Z`, look.top)
    + (look.bag === 'tote' && !push && !run ? shape('M-5.4 -11.6h5v6h-5ZM-4.6 -11.6Q-3 -16 -1.2 -11.6', 'trim') : '')
    + limb(umbrella ? 'M0.4 -18.4L3.6 -15.6L4 -19' : push ? 'M0.4 -18.4L4.6 -14L9 -14.6' : run ? (pose ? 'M0 -18.4L-3.4 -14.6L0 -13' : 'M0.4 -18.4L3 -14.4L6.6 -16.6') : pose ? 'M0 -18.4L-0.8 -13' : 'M0.4 -18.4L3.8 -13.4', arm, 2)
    + head(0.7, -25.4, look, coat ? look.hat : undefined)
    + (umbrella ? ink('M4 -17V-36', 1.5) + shape(UMBRELLA, look.top === '#cf4a34' ? 'yellow' : 'red') : '');
}

const dog = (pose, color = '#c58a4a', leash = true) => (leash ? ink('M3.6 -13.6Q11 -7.6 19.6 -10.6', 0.9) : '')
  + ink(pose ? 'M12.4 -4.6V-0.6M20 -4.6V-0.6' : 'M12.4 -4.6L10.4 -0.6M12.8 -4.6L14.6 -0.6M19.8 -4.6L18 -0.6M20.2 -4.6L22 -0.6', 2.2) + ink(pose ? 'M11 -8Q7.6 -9.6 8 -12.6' : 'M11 -8Q6.6 -8.6 6.4 -11.6', 2)
  + shape('M10.4 -8.8H18.6L19.6 -13L18.8 -15.6L21.6 -14Q24 -13.6 24.4 -11.8L27.4 -11Q27 -8.6 23.6 -8.8L22 -4.2H11.4Q9.4 -5.4 10.4 -8.8Z', color) + eye(22.6, -12);

const stroller = () => `<g transform="translate(14 0)">${ink('M-6 -15L3 -5M-1 -5H9', 1.4)}${shape('M-2 -7Q-2.6 -14 5 -16.6Q11 -14 10.6 -7Z', 'blue')}${ink('M5 -16.6V-7', 0.8)}${[0, 9].map((x) => ball(x, -2.4, 2.2, 'stone')).join('')}</g>`;

const rider = (look, pose, bike = '#2f7f86') => [-10.5, 10.5].map((x) => `<circle cx="${x}" cy="-7.2" r="6.4" fill="none" stroke="${COAL}" stroke-width="2.2"/><circle cx="${x}" cy="-7.2" r="1.2" fill="${COAL}"/>`).join('')
  + limb(pose ? 'M-5 -20L0.6 -13.6L-1.2 -5' : 'M-5 -20L1.8 -16.6L0.8 -9.8', look.legs, 2.2) + limb('M-10.5 -7.2L-5 -15.6H6.4L-0.6 -7.2ZM-0.6 -7.2L-5.6 -17.6M10.5 -7.2L6 -18.4', bike, 1.3) + ink('M-8 -18.2H-3.2M5.2 -18.8L9.4 -19.8', 2.2)
  + limb(pose ? 'M-5 -20L1.6 -16.4L0.6 -9.6' : 'M-5 -20L0.8 -13.4L-1.6 -4.8', look.legs) + shape('M-7.8 -18.8L-2.4 -29.6Q0.6 -31.8 3 -29L-1.6 -18Z', look.top) + limb('M1 -28L3.6 -22.4L8 -20.4', look.top, 2.1) + head(4.2, -33.6, look) + shape('M-0.4 -34Q0 -39 4.6 -39Q9 -38.6 9 -34.8L8 -34.2Z', bike);

/** Somebody on a chair, facing right. */
const sitter = (look, coat) => ink('M-4.6 -9V-18M-4.6 -8.4H3M-3.8 -8.4V0M2.4 -8.4V0', 1.5) + limb('M-1 -10L5 -10L5.4 -1.4', look.legs) + shape('M-3.8 -19Q-0.6 -21.6 2 -19L2.4 -9H-3.6Z', look.top) + limb('M-0.4 -17.4L3 -13.8L7 -14.8', coat ? look.top : look.skin, 1.9) + head(-0.4, -24.2, look, coat ? look.hat : undefined);
/** Somebody standing still, for instance behind a counter. */
export const stander = (look, { coat, arm = 'M0.4 -18.4L4 -14.6L8.4 -16', apron } = {}) => limb('M1.4 -11V-1.2', look.legs) + limb('M-1.4 -11V-1.2', look.legs) + ink('M0.4 -0.5h3.6M-2.4 -0.5h3.2', 2) + shape(`M-3.3 -20.2Q-0.4 -22.8 3.2 -20.2L4.2 ${coat ? -6.6 : -10.4}H-4Z`, look.top) + (apron ? shape('M-1 -18.6H3.4L4.2 -8.6H-1.6Z', 'trim') : '') + limb(arm, coat ? look.top : look.skin, 2) + head(0.7, -25.4, look, coat ? look.hat : undefined);

export const chess = (a, d, coat) => `<g transform="translate(-14 0)">${sitter(LOOKS[a], coat)}</g><g transform="translate(14 0) scale(-1 1)">${sitter(LOOKS[d], coat)}</g>${ink('M0 -12V-1M-5 -0.6H5', 1.8)}${shape('M-8 -13.6H8V-11.6H-8Z', 'stone')}${ink('M-5 -14v-2.6M-2 -14v-3.6M1.6 -14v-2.2M5 -14v-3.2', 1.5)}`;

const skater = (pose) => { const look = LOOKS.gold; return shape('M-10 -4.4Q-12 -4.8 -12.6 -6.4M10 -4.4Q12 -4.8 12.6 -6.4M-10.4 -4.6H10.4V-3H-10.4Z', 'red') + ball(-6.4, -1.5, 1.5, 'trim') + ball(6.4, -1.5, 1.5, 'trim') + limb('M-0.4 -14L-4.4 -9.6L-5.4 -5.6', look.legs) + limb(pose ? 'M0.4 -14L5 -10.4L5.6 -5.6' : 'M0.4 -14L4 -10L6.4 -5.6', look.legs) + shape('M-3 -23.4Q0 -25.6 3.4 -23L3.6 -13.4H-3.4Z', look.top) + limb(pose ? 'M0 -21.6L-6 -19.4L-10 -21' : 'M0 -21.6L-6 -21L-10 -23.4', look.skin, 2) + limb('M1 -21.6L6.4 -19.4L10 -21.6', look.skin, 2) + head(1.4, -28.8, look, '#2f7f86'); };

/** Two children on a sled, going down to the right. */
const sled = () => shape('M-15 -4H13Q17 -4 17 -8', 'none', `stroke="${COAL}" stroke-width="2" stroke-linecap="round" fill-opacity="0"`) + ink('M-11 -4V-1M8 -4V-1M-15 -0.6H14', 1.5) + limb('M-5 -7L3 -6L6 -9', '#3f5a6a') + shape('M-9 -16Q-6 -18 -3.6 -16L-3 -5.6H-9.4Z', 'yellow') + limb('M-6 -14L-1 -10', '#e2b13c', 2) + head(-5.4, -20.6, LOOKS.blue, '#cf4a34') + limb('M4 -7L11 -6L13 -9', '#2c3b52') + shape('M0 -15Q3 -17 5.4 -15L6 -5.6H-0.4Z', 'red') + limb('M3 -13L8 -9.6', '#cf4a34', 2) + head(3.6, -19.4, LOOKS.pink, '#7a9a55');

const pigeon = (pose) => ink('M-0.6 -2V0M1 -2V0', 0.9) + shape('M-7 -3Q-3 -7.4 1 -6.4Q2 -9.6 4 -9.4Q6 -9 5.6 -7L7 -6.4L5.4 -6Q5 -2 0 -1.8Q-3 -1.8 -7 -3Z', '#8a94a0') + (pose ? '' : ink('M-3 -4.6Q0 -3.6 2 -5', 0.8)) + eye(4.2, -7.8, 0.5);
/** A bird in the air, seen from the front: one wing, which turns about the shoulder, and a body. */
const wing = (color) => `<path d="M0 -0.7Q3.6 -3.2 9 -1.4Q4.8 0 0 1.1Z" fill="${b(color)}" stroke="${COAL}" stroke-width=".8" stroke-linejoin="round"/>`;
const body = (color) => `<ellipse cx="0" cy=".5" rx="1.7" ry="1.4" fill="${b(color)}" stroke="${COAL}" stroke-width=".7"/>`;
/** The wing that a pigeon on the ground lifts now and then. */
const lifted = shape('M-3.6 0Q-7 -7.6 -11.6 -9Q-9.6 -1.6 1.4 0.6Z', '#a3adb8');
const rat = (pizza) => ink('M-6 -1.6Q-10 0.4 -12.4 -2Q-14 -3.8 -16.4 -2', 1.4) + shape('M-6.6 -0.6Q-8 -6 -2 -6.2Q3 -6.2 7.4 -1.8L6.4 -0.6Z', '#a08c78') + ball(2.2, -5.6, 1.5, '#d8a79a') + eye(4.6, -3, 0.6)
  + (pizza === 'bun' ? shape('M6.6 -0.4Q5.4 -8.6 13.6 -9Q21.6 -8.6 20.4 -0.4Z', 'marble') + ink('M13.6 -9l-1.4 3.4M13.6 -9l1.8 3M13.6 -9l0.2 3.8', 0.8) : pizza ? shape('M6.6 -2.6L24 -7.4L23 0.2Z', '#f0c04e') + shape('M24 -8.4Q26.6 -8 25.6 0.6Q24.4 1.4 22.8 0.6Z', '#b5713a') + [[13, -3], [18.6, -4.2], [18.4, -1.6]].map(([x, y]) => ball(x, y, 1.3, 'red', '')).join('') : '');
const cat = (pose) => pose === 2 ? shape('M-5 0Q-8 -8 -2 -11Q-3 -14 -1.6 -18L0.8 -15.6H3L5 -18Q6.6 -13.6 4.6 -11Q7 -4 5.4 0Z', '#d98a3c') + ink('M5 -0.6Q11 0.6 11 -4', 2.2) + eye(0.4, -13.4) + eye(3.4, -13.4)
  : ink(pose ? 'M-6 -4V-0.6M5 -4V-0.6' : 'M-6 -4L-9 -0.6M-5.6 -4L-3.4 -0.6M5 -4L3 -0.6M5.4 -4L8 -0.6', 2) + ink('M-8 -7Q-14 -7 -14 -13', 2.2) + shape('M-8.4 -8.6Q-2 -10.4 5 -9L6 -13.4L8 -11.4H10L12 -13.4Q13 -9 11 -7Q8 -4 6 -4H-6.4Q-9.4 -5 -8.4 -8.6Z', '#d98a3c') + eye(10, -9.6);
const raccoon = (pose) => ink(pose ? 'M-6 -4V-0.6M5 -4V-0.6' : 'M-6 -4L-8.4 -0.6M-5 -4L-3 -0.6M5 -4L3 -0.6M5.6 -4L8 -0.6', 2.2) + shape('M-9 -8Q-16 -13 -20 -8Q-18 -4.4 -9 -5Z', '#8d8a80') + ink('M-12.4 -10.4L-12 -5.2M-16 -11L-16 -6', 1.9) + shape('M-9.6 -5Q-9.6 -12.6 -1 -12.6Q4 -12.6 6 -11L6.4 -14L9 -12Q12.6 -11.4 15.4 -6.6Q12 -4.4 8 -4H-7Z', '#a19d92') + `<path d="M8 -9.8L13 -8.8L11.6 -7L8 -7.6Z" fill="${COAL}"/>` + `<circle cx="10.6" cy="-8.6" r=".8" fill="${PAPER}"/>`;
const owl = (pose) => shape('M-6.4 -1Q-9 -14 -5 -18L-5.4 -22L-2 -19.8H2L5.4 -22L5 -18Q9 -14 6.4 -1Q0 2 -6.4 -1Z', '#b98a55') + ink('M-4 -8q1.6 2 3 0M1 -8q1.6 2 3 0M-1.6 -4.6q1.6 2 3 0', 0.9) + [-2.7, 2.7].map((x) => `<circle cx="${x}" cy="-15.4" r="2.5" fill="${pose ? '#ffb52e' : b('#b98a55')}" stroke="${COAL}" stroke-width=".9"/>${pose ? eye(x, -15.4, 1.2) : ''}`).join('') + shape('M-1 -13.6L0 -11.4L1 -13.6Z', 'stone');
const duck = (color = '#3f7a5a') => shape('M-9 -2Q-11 -5.6 -8 -6Q-4 -4.6 1 -5.6Q2 -10.6 5 -10.6Q8 -10.4 7.8 -7.6L10.6 -6.8L7.8 -6Q8.6 -1 4 0H-5Q-8 0 -9 -2Z', '#b9a184') + `<path d="M1 -5.6Q2 -10.6 5 -10.6Q8 -10.4 7.8 -7.6L7.8 -6Q6 -4.4 1 -5.6Z" fill="${b(color)}" stroke="${COAL}" stroke-width=".9"/>` + eye(5.4, -8.4, 0.6);
const turkey = (pose) => ink(pose ? 'M-1 -7V0M3 -7V0' : 'M-1 -7L-4 0M3 -7L6 0', 1.4) + shape('M-6 -10Q-20 -14 -17 -26Q-8 -28 -3 -15Z', '#7a4a30') + ink('M-15.6 -24.6Q-9 -20 -6.4 -13M-17 -20Q-11 -17 -7 -12', 1) + shape('M-9 -12Q-6 -19 3 -17Q6 -20 7 -26Q8.4 -28.4 10.6 -26.6L13 -25L10.6 -24.2Q10.4 -16 8 -11Q5 -5.6 -2 -6.4Q-8 -7 -9 -12Z', '#5e4334') + shape('M7 -26Q8.4 -28.4 10.6 -26.6L13 -25L10.8 -24.4Q10.8 -21 10 -18.6L7.6 -20Q6.6 -23 7 -26Z', '#c8553f') + eye(9.2, -25.8, 0.5);
const deer = (pose) => ink(pose ? 'M-9 -14V-0.6M-6 -14V-0.6M7 -14V-0.6M10 -14V-0.6' : 'M-9 -14L-12 -0.6M-7 -14L-4 -0.6M7 -14L4 -0.6M10 -14L13 -0.6', 2) + shape('M-12 -17Q-12 -23 -6 -23Q3 -21.4 9 -24L12 -34L10.4 -38.6L14 -36.4L17 -36Q21 -34 22 -31.4L16.6 -30.6L13.6 -19Q12.6 -13.4 8 -13.4H-8Q-12 -13.4 -12 -17Z', '#a9774a') + shape('M-12.6 -21.6L-15.4 -18L-11.6 -17Z', 'trim') + eye(16.4, -33.6) + ink('M12.4 -37L10 -45M10.8 -41.6L7 -43.6M13.6 -37L16 -44.6', 1.3);
const squirrel = () => shape('M-3 0Q-11 -3 -9 -10Q-4 -13 -4.4 -6Q-2 -9.4 2 -8.4Q3 -12 6 -11Q8.6 -9.4 7 -7Q5 -6 5.4 0Z', '#8a7a6c') + eye(5.6, -9.4, 0.6);

/** Two people on a blanket. */
const lounger = (look) => limb('M-1 -4L6 -9L11 -2', look.legs) + shape('M-5 -13Q-2 -16 1 -13L2.4 -3H-5.4Z', look.top) + limb('M-2 -12L-7 -7L-8 -1', look.skin, 2) + head(-1.6, -18, look);
export const picnic = shape('M-34 3L-24 -5H28L36 3Z', 'red') + ink('M-14 -5L-22 3M4 -5L4 3M20 -5L25 3M-29 -1H32', 0.6) + `<g transform="translate(-14 0)">${lounger(LOOKS.gold)}</g><g transform="translate(20 0) scale(-1 1)">${lounger(LOOKS.pink)}</g>` + shape('M-1 -1V-6H7V-1ZM0.6 -6Q3 -10.6 5.4 -6', 'yellow');

/** A rowing boat with two people in it, and one stroke of the oars in two drawings. */
const rowboat = (pose, one = 'red', two = 'office', hull = '#b8562f') => { const a = LOOKS[one], d = LOOKS[two]; return `<g transform="translate(-13 1) scale(.92)">${limb('M3 -10L9 -9', a.legs) + shape(`M${pose ? '-4 -19Q-1 -21.6 2 -19' : '-7 -18Q-4 -21 -1 -18.6'}L3 -7H-4Z`, a.top) + limb(pose ? 'M0 -17L6 -13L10 -13' : 'M-3 -16.6L2 -13L5 -13', a.skin, 2) + head(pose ? 0 : -4, -24, a)}</g><g transform="translate(17 1) scale(-.92 .92)">${limb('M3 -10L9 -9', d.legs) + shape('M-4 -19Q-1 -21.6 2 -19L3 -7H-4Z', d.top) + limb('M0 -17L5 -11', d.skin, 2) + head(0, -24, d)}</g>`
  + ink(pose ? 'M-3 -10L-26 3' : 'M-7 -10L4 5', 1.8) + shape('M-33 -10Q0 -5 36 -11Q32 3 22 3.6H-22Q-30 2 -33 -10Z', hull) + ink('M-31 -6Q0 -2 34 -7', 1) + ink(pose ? 'M-26 3l-6 2' : 'M4 5l4 3', 3); };

/* ---------- how they move ---------- */

/** Everything that depends on the hour, the month or the weather: `when` holds words that must all be true, `hours` a list like 7-19,22-1. */
export const only = (when, hours, inner, tag = 'div') => `<${tag} class="if" data-if="${when ?? ''}"${hours ? ` data-h="${hours}"` : ''}>${inner}</${tag}>`;
const own = (inner, k) => `<svg class="own" width="1" height="1"><g transform="scale(${k})">${inner}</g></svg>`;
/** Two drawings that take turns. */
export const turns = (draw, ms = 620, k = 1.12) => `<div class="one" style="animation-duration:${ms}ms">${own(draw(0), k)}</div><div class="two" style="animation-duration:${ms}ms">${own(draw(1), k)}</div>`;
export const stay = (inner, k = 1.12) => own(inner, k);
/** The app shows nothing below the street, so nobody has their feet there. */
const floor = (up) => G - Math.max(up, 0);
/** Somebody or something at a place. */
export const put = (x, up, inner, left) => `<div class="at" style="left:${x}px;top:${floor(up)}px${left ? ';transform:scaleX(-1)' : ''}">${inner}</div>`;
/** Goes from one place to another, again and again. `after` is the share of the way that is behind them at first. */
export const go = (from, to, up, speed, inner, { after = 0, wait = 0, way = 'go', left = from > to, style = '' } = {}) => { const secs = Math.abs(to - from) / speed / (1 - wait); return `<div class="at ${way}" style="top:${floor(up)}px;--a:${from}px;--b:${to}px;animation-duration:${secs.toFixed(1)}s;animation-delay:${(-after * secs).toFixed(1)}s;${style}"><div${left ? ' style="transform:scaleX(-1)"' : ''}>${inner}</div></div>`; };

/** Somebody on foot, dressed for the weather. */
export const walker = (who, { ms = 620, k = 1.12, dogs, pram, push = pram, extra: more = '' } = {}) => {
  const look = LOOKS[who], extra = (pose) => (dogs ? dog(pose, dogs === true ? undefined : dogs) : '') + (pram ? stroller() : '') + more;
  return only('warm !storm', '', turns((pose) => figure(look, pose, { push }) + extra(pose), ms, k)) + only('cold !storm', '', turns((pose) => figure(look, pose, { coat: true, push }) + extra(pose), ms, k)) + only('storm', '', turns((pose) => figure(look, pose, { umbrella: true }) + more, ms, k));
};
export const runner = (who, k = 1.12) => turns((pose) => figure(LOOKS[who], pose, { run: true }), 460, k);
export const child = (who, coat, k = 0.8) => turns((pose) => figure({ ...LOOKS[who], bag: '' }, pose, { run: true, coat }), 420, k);
export const biker = (who, bike, k = 1.12) => turns((pose) => rider(LOOKS[who], pose, bike), 760, k);
export const free = (color, k = 1.12) => turns((pose) => `<g transform="translate(-18 0)">${dog(pose, color, false)}</g>`, 340, k);
export const beasts = { sled: () => stay(sled()), pigeon: (wait = 0, k = 0.95) => turns(pigeon, 1300, k) + `<div class="flutter" style="top:${-5 * k}px;animation-delay:-${wait}s">${own(lifted, k)}</div>`,
  bird: (color, { k = 1, wait = 0, glides = true } = {}) => [1, -1].map((side) => `<div class="at" style="transform:scaleX(${side})"><div class="${glides ? 'glide' : 'beat'}" style="animation-delay:-${wait}s">${own(wing(color), k)}</div></div>`).join('') + own(body(color), k), rat: (pizza, k = 1.05) => stay(rat(pizza), k), cat: () => turns(cat, 560, 1.1), catSits: (k = 1.1) => stay(cat(2), k),
  raccoon: () => turns(raccoon, 640, 1.15), owl: () => `<div class="blink">${own(owl(1), 1.2)}</div><div class="shut">${own(owl(0), 1.2)}</div>`, duck: (color, k = 1) => stay(duck(color), k), turkey: (k = 1.05) => turns(turkey, 900, k), deer: () => turns(deer, 1100, 1.05), squirrel: () => stay(squirrel(), 1), skater: () => turns(skater, 900), rowboat: (a, d, hull) => turns((pose) => rowboat(pose, a, d, hull), 2200, 1.05) };

/** Steam that rises from a pot. */
export const steam = (x, y, wait) => `<div class="steam" style="animation-delay:-${wait}s"><svg class="own" width="1" height="1"><path d="M${x} ${y}q-4 -5 0 -9t0 -9" fill="none" stroke="#f7f4e6" stroke-width="2" stroke-linecap="round"/></svg></div>`;

/* ---------- what falls ---------- */
const TILE = 240;
function falling(way, from, to, apart, look, one, seed = 3) {
  const roll = dice(seed), drift = -110, high = to - from, wide = WIDE + 2 * Math.abs(drift) + 60;
  let d = '';
  for (let i = 0; i < (wide * TILE) / apart; i++) {
    const x = roll() * wide - 30, y = roll() * TILE, made = one(roll);
    for (let j = -1; j * TILE < high; j++) d += `M${(x + drift * j).toFixed(0)} ${(y + TILE * j).toFixed(0)}${made}`;
  }
  return `<div class="between" style="top:${from}px;height:${high}px"><div class="${way}"><svg width="${WIDE}" height="${high}" class="own"><path d="${d}" ${look}/></svg></div></div>`;
}
const leaf = (roll) => { const turn = roll() * 6.3, x = 5 * Math.cos(turn), y = 5 * Math.sin(turn); return `q${(x - y * 0.8).toFixed(1)} ${(y + x * 0.8).toFixed(1)} ${(2 * x).toFixed(1)} ${(2 * y).toFixed(1)}q${(-x + y * 0.8).toFixed(1)} ${(-y - x * 0.8).toFixed(1)} ${(-2 * x).toFixed(1)} ${(-2 * y).toFixed(1)}Z`; };
/** In the app, rain, snow and lightning cover the whole picture, not only the drawing: see street/weather.tsx. */
export const weather = () => '';
export const drifting = (kind, from = 160, to = G) => only('falls !storm', '', falling('leaves', from, to, 15000, `fill="${paint(kind, 'leaf')}" stroke="${COAL}" stroke-width=".7"`, leaf));
export const bolts = () => '';
export const layer = (inner) => `<svg class="layer" width="${WIDE}" height="${HIGH}" viewBox="0 0 ${WIDE} ${HIGH}">${inner}</svg>`;
export { at };
