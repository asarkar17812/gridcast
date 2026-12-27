import { Go, Screen } from '../parts/basics';

const TAB = 'Not found | Gridcast';
export const generateMetadata = () => ({ title: TAB });

export default function NotFound() {
  return <Screen tab={TAB} title="This page does not exist"><Go href="/">Go to the forecast</Go></Screen>;
}
