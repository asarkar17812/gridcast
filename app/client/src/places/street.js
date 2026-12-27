// Puts one drawing into an element of the page and changes it with the hour, the month, the weather and the light.
// Nothing here touches the page before mount() is called. The styles are in drawing.css.
import { dice } from './draw.js';
import { colors } from './light.js';

/** What is true at a moment. A drawing names these words in data-if ("dry !cold") and the hours in data-h ("23-4"). */
export function facts({ hour, month, weather, light }) {
  const cold = weather === 'snow' || month < 4 || month > 10, dark = light.moon > 0.5, now = Math.floor(hour);
  return {
    hour: now, snow: weather === 'snow', storm: weather === 'storm', hot: weather === 'hot', dry: weather === 'normal' || weather === 'hot', cold, warm: !cold, dark, light: !dark,
    summer: weather === 'hot' || (month > 5 && month < 10), leaves: month > 3 && month < 11, last: month === 11, bare: month > 11 || month < 4,
    falls: month === 4 || month === 10 || month === 11, thunder: weather === 'storm' && month > 4 && month < 10, open: now > 5 && now < 24,
    boats: month > 3 && month < 12 && !dark && now > 9, holiday: month > 10, lunar: month === 2, spring: month === 4 || month === 5, autumn: month === 10 || month === 11,
  };
}
const inside = (spans, hour) => spans.some(([from, to]) => (from <= to ? hour >= from && hour <= to : hour >= from || hour <= to));

/**
 * mount(root, place, { letters }): `root` is an empty element, `place` one of the files in places/. The drawing is 1344 by 474 units with the
 * street at 440 from the top; scale `root` to fit the screen. `letters` is 'round' for the subway's
 * colored circles, or 'plain' for white letters without them.
 *   set({ hour, month, before, share, weather, light })  hour 0 to 23.99, month 1 to 12, weather normal | hot | storm | snow,
 *                                         light { sky, low, far, on, moon, lamps, homes }; while the month changes, `share` (0 to 1) says
 *                                         how much of the change from `before` is done
 *   still(yes, at)                        hold every movement, or let it go on. `at` says for how many milliseconds all has moved: two
 *                                         drawings of one place that get the same number look the same
 *   end()                                 take the drawing out again
 */
export function mount(root, place, { letters = 'round' } = {}) {
  root.classList.add('place');
  root.classList.toggle('plain', letters === 'plain');
  root.innerHTML = place.draw();
  const windows = [...root.querySelectorAll('.w')], roll = dice(21), values = {};
  for (let i = windows.length - 1; i > 0; i--) { const j = Math.floor(roll() * (i + 1)); [windows[i], windows[j]] = [windows[j], windows[i]]; }
  const parts = [...root.querySelectorAll('.if')].map((node) => ({ node, when: node.dataset.if.split(' ').filter(Boolean), hours: node.dataset.h?.split(',').map((span) => span.split('-').map(Number)) }));
  const hands = [[root.querySelectorAll('.hh'), 30, 12], [root.querySelectorAll('.mm'), 360, 1]];
  let lit = 0;
  return {
    set({ hour, month, before, share, weather, light }) {
      const now = facts({ hour, month, weather, light });
      for (const [name, value] of Object.entries(colors({ month, before, share }, light))) if (values[name] !== value) root.style.setProperty(name, values[name] = value);
      const count = Math.max(0, Math.min(windows.length, Math.round(light.homes * windows.length)));
      for (let i = Math.min(count, lit); i < Math.max(count, lit); i++) windows[i].classList.toggle('on', i < count);
      lit = count;
      for (const { node, when, hours } of parts) node.classList.toggle('off', !(when.every((word) => (word[0] === '!' ? !now[word.slice(1)] : now[word])) && (!hours || inside(hours, now.hour))));
      for (const [all, degrees, span] of hands) for (const hand of all) hand.setAttribute('transform', `rotate(${(hour % span) * degrees})`);
    },
    still(yes, at) {
      root.classList.toggle('still', yes);
      if (at !== undefined) for (const each of root.getAnimations({ subtree: true })) if (each.animationName) each.currentTime = at;
    },
    end() { root.replaceChildren(); root.classList.remove('place', 'still', 'plain'); },
  };
}
