// The two typefaces on a phone: one file for each weight.
import { Overpass_400Regular } from '@expo-google-fonts/overpass/400Regular';
import { Overpass_700Bold } from '@expo-google-fonts/overpass/700Bold';
import { Sansita_800ExtraBold } from '@expo-google-fonts/sansita/800ExtraBold';
import { useFonts } from 'expo-font';

/** Overpass, after the lettering of American road signs, for text. Sansita, like a painted shop sign, for headings and large numbers. */
export type Face = 'text' | 'bold' | 'sign';

const NAMES = { text: 'Overpass_400Regular', bold: 'Overpass_700Bold', sign: 'Sansita_800ExtraBold' };
export const face = (kind: Face) => ({ fontFamily: NAMES[kind] });

/** Until they are here, the device's own font stands in. */
export const useAppFonts = () => { useFonts({ Overpass_400Regular, Overpass_700Bold, Sansita_800ExtraBold }); };
