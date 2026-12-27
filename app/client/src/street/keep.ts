// What the visitor's own browser remembers until the next visit. Nothing is sent anywhere, and without a memory all works as well.
import { Platform } from 'react-native';

const NAME = 'gridcast.';
export function kept(what: string) {
  try { return Platform.OS === 'web' && typeof window !== 'undefined' ? window.localStorage.getItem(NAME + what) : null; } catch { return null; } // a browser may refuse
}
export function keep(what: string, value?: string) {
  if (Platform.OS !== 'web') return;
  try { if (value) window.localStorage.setItem(NAME + what, value); else window.localStorage.removeItem(NAME + what); } catch { /* the same */ }
}
