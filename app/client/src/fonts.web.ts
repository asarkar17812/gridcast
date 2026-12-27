// Archivo on the website: one small file for all weights, public/archivo.woff2, named in app/+html.tsx.
import type { Weight } from './fonts';

export const face = (weight: Weight) => ({ fontFamily: 'Archivo, system-ui, sans-serif', fontWeight: weight });
export const useAppFonts = () => {};
