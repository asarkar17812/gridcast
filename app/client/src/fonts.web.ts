// The two typefaces on the website: small files in public, named in app/+html.tsx.
import type { Face } from './fonts';

export const face = (kind: Face) => (kind === 'sign'
  ? { fontFamily: 'Sansita, Overpass, system-ui, sans-serif', fontWeight: 800 as const }
  : { fontFamily: 'Overpass, system-ui, sans-serif', fontWeight: kind === 'bold' ? 700 as const : 400 as const });
export const useAppFonts = () => {};
