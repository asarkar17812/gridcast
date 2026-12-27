// The drawings of real places in the city: npm test
import { anyBut, LONGEST, type Place, PLACES, SKYLINES } from '../src/places/all';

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
