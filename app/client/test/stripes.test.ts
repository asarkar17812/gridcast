import { stripes } from '../src/street/stripes';

test('the stripes of a band lie between its edges and within the day', () => {
  const low = Array.from({ length: 24 }, (_, i) => 5000 + 40 * i), high = low.map((mw, i) => mw + 200 + 10 * (i % 5));
  const corners = stripes(low, high, 0.5, (hour) => hour, (mw) => mw).split('Z').filter(Boolean).map((one) => one.slice(1).split('L').map((each) => each.split(' ').map(Number)));
  expect(corners).toHaveLength(45);
  for (const [from, up, over, back] of corners) {
    expect(from[0]).toBeGreaterThan(0);
    expect(over[0]).toBeLessThan(23);
    expect(up[0] - from[0]).toBeCloseTo(0.5, 1);
    expect([from[1], back[1]]).toEqual([from, back].map(([hour]) => expect.closeTo(5000 + 40 * hour, -0.5)));
    expect(up[1]).toBeGreaterThan(from[1]);
  }
});
