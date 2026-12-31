import { readFileSync } from 'fs';
import { join } from 'path';

// The website's stylesheet is made smaller when it is built. That step once turned `animation:1s linear infinite`, which names no
// movement, into `animation:none`. Everybody on the street then took one step and stood still with four legs.
const { transform } = require('lightningcss') as { transform: (of: { filename: string; code: Buffer; minify: boolean }) => { code: Buffer } };
const source = readFileSync(join(__dirname, '../src/places/drawing.css'));
const built = transform({ filename: 'drawing.css', code: source, minify: true }).code.toString();

test('what moves in the drawings keeps moving in the built website', () => {
  const rules = [...built.replace(/@keyframes [^{]+\{(?:[^{}]*\{[^{}]*\})*\}/g, '').matchAll(/([^{}]+)\{([^{}]*)\}/g)];
  const of = (name: string) => rules.filter(([, who]) => who.split(',').includes(name)).map(([, , what]) => what).join(';');
  const movers = new Set(rules.filter(([, , what]) => /animation(-name)?:[^;]*place-/.test(what)).flatMap(([, who]) => who.split(',')));
  expect(movers.size).toBeGreaterThan(15);
  movers.forEach((name) => {
    expect(`${name} ${of(name)}`).toMatch(/infinite/);
    expect(`${name} ${of(name)}`).not.toMatch(/animation:none/);
  });
});
