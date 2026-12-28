// How the website moves within a page: from a button such as "What is Gridcast?" to its part. Browsers have a movement of their
// own for that, but it differs between them, and Firefox drops it where the device asks for less movement, even if the reader
// has let the street move.
const HANDS = ['wheel', 'touchstart', 'pointerdown', 'keydown'] as const;
let stop: (() => void) | undefined; // ends the movement that still runs

const ease = (part: number) => (part < 0.5 ? 4 * part ** 3 : 1 - (2 - 2 * part) ** 3 / 2);

/** Ends the movement that still runs, for whoever has a better place for the page. */
export const stay = () => stop?.();

/** `to` is asked again on the way, because what lies above may still grow. The reader's own hand always wins. */
export function moveTo(page: HTMLElement, to: () => number, how: 'glide' | 'fade', done?: () => void) {
  stop?.();
  const from = page.scrollTop, room = () => Math.max(0, Math.min(to(), page.scrollHeight - page.clientHeight));
  const far = Math.abs(room() - from);
  if (far < 2) { done?.(); return; }
  if (how === 'fade') {
    page.scrollTop = room();
    done?.();
    page.firstElementChild?.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 280, easing: 'cubic-bezier(0.3, 0, 0.3, 1)' });
    return;
  }
  const long = Math.min(1100, 480 + far * 0.3); // a longer way takes longer, but never long
  let frame = 0, begun: number | undefined;
  const end = () => {
    cancelAnimationFrame(frame);
    HANDS.forEach((hand) => window.removeEventListener(hand, end));
    if (stop === end) stop = undefined;
    done?.();
  };
  const step = (now: number) => {
    begun ??= now;
    const part = Math.min(1, (now - begun) / long);
    page.scrollTop = from + (room() - from) * ease(part);
    if (part < 1) frame = requestAnimationFrame(step);
    else end();
  };
  stop = end;
  HANDS.forEach((hand) => window.addEventListener(hand, end, { passive: true }));
  frame = requestAnimationFrame(step);
}
