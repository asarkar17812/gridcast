import { Go, Inside, Screen, T } from '../parts/basics';
import { useWide } from '../theme';

const TAB = 'Not found | Gridcast';
export const generateMetadata = () => ({ title: TAB });

export default function NotFound() {
  const wide = useWide();
  return <Screen path="" tab={TAB}><Inside style={{ paddingVertical: 28, gap: 8 }}><T kind={wide ? 'title' : 'phoneTitle'}>This page doesn't exist</T><Go href="/">Go to the live page</Go></Inside></Screen>;
}
