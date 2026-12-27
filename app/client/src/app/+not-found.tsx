import { Link } from 'expo-router';

import { Screen, T } from '../parts/basics';
import { useColors } from '../theme';

const TAB = 'Not found | Gridcast';
export const generateMetadata = () => ({ title: TAB });

export default function NotFound() {
  const colors = useColors();
  return (
    <Screen tab={TAB} title="This page does not exist">
      <Link href="/"><T color={colors.link} style={{ textDecorationLine: 'underline' }}>Go to the forecast</T></Link>
    </Screen>
  );
}
