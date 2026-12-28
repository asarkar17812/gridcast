// The drawings of real places in the city: npm test
import { anyBut, LONGEST, type Place, PLACES, SKYLINES } from '../src/places/all';
import { frame } from '../src/street/scene';

test('a visit begins at any place but the last one', () => {
  const rolls = Array.from({ length: 100 }, (_, i) => i / 100);
  expect(new Set(rolls.map((roll) => anyBut(null, () => roll)))).toEqual(new Set(PLACES.keys()));
  for (const id of PLACES) expect(new Set(rolls.map((roll) => PLACES[anyBut(id, () => roll)]))).toEqual(new Set(PLACES.filter((each) => each !== id)));
});

test.each(PLACES)('%s is drawn whole, has a name, and has room for the billboard, also on a phone', (id) => {
  const place: Place = jest.requireActual(`../src/places/places/${id}.js`).default, drawing = place.draw();
  expect(place.id).toBe(id);
  for (const words of [place.name, place.where, place.text]) expect(words).toMatch(/\S/);
  expect((place.name + place.where).length).toBeLessThan((LONGEST.name + LONGEST.where).length + 4); // about as long
  expect(`${place.text} ${place.more ?? ''}`.length).toBeLessThan(LONGEST.text.length + 4);
  expect(drawing).not.toMatch(/NaN|undefined|null/);
  expect(drawing.match(/<svg/g)?.length).toBe(drawing.match(/<\/svg>/g)?.length);
  expect(SKYLINES[id]).toHaveLength(1344 / 24);
  for (const { x, w, up, h } of [place.board, place.small]) {
    expect(x).toBeGreaterThanOrEqual(0);
    expect(x + w).toBeLessThanOrEqual(1344);
    expect(up + h).toBeLessThan(200); // below the lowest line of the chart
  }
});

test.each(PLACES)('%s stands in the same spot on every page, however long its title is and however high its scale goes', (id) => {
  const place: Place = jest.requireActual(`../src/places/places/${id}.js`).default;
  for (const [width, height, narrow] of [[1280, 520, false], [1536, 604, false], [2560, 1040, false], [390, 634, true], [320, 592, true]] as const) {
    const [live, how] = [[narrow ? 252 : 187, 8000], [narrow ? 200 : 133, 10600]].map(([top, most]) => frame(width, height, top, 24, narrow, 98, 1, most, place));
    expect([how.town, how.sign, how.street]).toEqual([live.town, live.sign, live.street]);
  }
});
