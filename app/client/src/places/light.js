// The colours of the drawings. The sky and the light on the walls come from the app (street/light.ts).
export const COAL = '#122022', PAPER = '#f7f4e6';

const parts = (color) => [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16));
const hex = (rgb) => `#${rgb.map((part) => Math.round(Math.max(0, Math.min(255, part))).toString(16).padStart(2, '0')).join('')}`;
export const mix = (from, to, share) => { const a = parts(from), b = parts(to); return hex(a.map((part, i) => part + (b[i] - part) * share)); };
const lit = (color, on) => { const a = parts(color), b = parts(on); return hex(a.map((part, i) => (part * b[i]) / 255)); };

const LEAVES = { // four kinds of tree, from April to October. In November the last leaves hang there
  cherry: { 4: '#f3bccb', 5: '#93b85a', 10: '#e2912f', 11: '#b4562b', else: '#5d8a4a' },
  maple: { 4: '#a9c26a', 5: '#83ab54', 10: '#c9532c', 11: '#a8482a', else: '#4d7d47' },
  linden: { 4: '#c3d07c', 5: '#9dbd5f', 9: '#8d9f4a', 10: '#e6b73d', 11: '#c08a34', else: '#6c9750' },
  pine: { else: '#35614a' },
};

// Every colour in a drawing is a name in the style sheet. When the light turns, only the names get new values.
const used = new Map();
/** A colour that takes the light. `kind` far: it stands in the haze. haze: farther back in it. body: somebody who can still be seen at night. */
export function paint(color, kind = 'wall') {
  const name = `--${kind}-${color.replace('#', '')}`;
  used.set(name, [color, kind]);
  return `var(${name})`;
}

const leafOf = (color, month) => LEAVES[color][month] ?? LEAVES[color].else;

/** All of them in this light. While another month comes, the leaves still have a share of the colour that they had `before`. */
export function colors({ month, before = month, share = 1 }, light) {
  const all = { '--sky': light.sky, '--far': light.far, '--lamps': light.lamps.toFixed(2) };
  // The haze: what is farther away has more of the sky in it.
  all['--farther'] = mix(light.far, light.sky, 0.55);
  all['--far-mark'] = mix(light.far, light.sky, 0.42);
  all['--far-lit'] = mix(light.far, '#ffcb2e', 0.55);
  all['--far-top'] = mix(light.far, '#fff3d0', 0.22);
  all['--farther-top'] = mix(all['--farther'], '#fff3d0', 0.13);
  all['--water'] = mix(lit('#6fa3a0', light.on), light.sky, 0.32);
  all['--wave'] = mix(all['--water'], light.moon > 0.5 ? '#9fc4be' : '#ffffff', light.moon > 0.5 ? 0.28 : 0.5);
  all['--deep'] = mix(all['--water'], '#0d2b2e', 0.3);
  for (const [name, [color, kind]] of used) {
    const leaf = kind === 'leaf' || kind === 'shade' ? mix(leafOf(color, before), leafOf(color, month), share) : color, own = kind === 'shade' ? mix(leaf, '#16302a', 0.2) : leaf;
    const now = lit(own, light.on);
    all[name] = kind === 'far' ? mix(now, light.far, 0.42) : kind === 'haze' ? mix(now, light.far, 0.66) : kind === 'body' ? mix(now, own, 0.4 * light.moon) : now;
  }
  return all;
}
