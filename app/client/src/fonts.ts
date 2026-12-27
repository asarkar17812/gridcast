// Archivo on a phone: one file for each weight.
import { Archivo_400Regular } from '@expo-google-fonts/archivo/400Regular';
import { Archivo_600SemiBold } from '@expo-google-fonts/archivo/600SemiBold';
import { Archivo_700Bold } from '@expo-google-fonts/archivo/700Bold';
import { useFonts } from 'expo-font';

export type Weight = 400 | 600 | 700;

const NAMES = { 400: 'Archivo_400Regular', 600: 'Archivo_600SemiBold', 700: 'Archivo_700Bold' };
export const face = (weight: Weight) => ({ fontFamily: NAMES[weight] });

/** Until they are here, the device's own font stands in. */
export const useAppFonts = () => { useFonts({ Archivo_400Regular, Archivo_600SemiBold, Archivo_700Bold }); };
