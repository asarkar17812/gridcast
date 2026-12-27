// The drawings of real places in the city: npm test
import { LONGEST, type Place, placeOn, PLACES, SKYLINES } from '../src/places/all';

test('each day has another place, and the day begins at midnight in New York', () => {
  const day = (n: number) => placeOn(new Date(Date.UTC(2026, 11, 27 + n, 17)));
  expect(new Set(PLACES.map((_, n) => day(n))).size).toBe(PLACES.length);
  expect(day(PLACES.length)).toBe(day(0));
  expect(placeOn(new Date('2026-12-28T04:59:00Z'))).toBe(day(0));
  expect(placeOn(new Date('2026-12-28T05:00:00Z'))).toBe(day(1));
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
