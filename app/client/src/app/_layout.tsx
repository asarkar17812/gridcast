import { Archivo_400Regular } from '@expo-google-fonts/archivo/400Regular';
import { Archivo_600SemiBold } from '@expo-google-fonts/archivo/600SemiBold';
import { Archivo_700Bold } from '@expo-google-fonts/archivo/700Bold';
import { useFonts } from 'expo-font';
import { TabList, type TabListProps, Tabs, TabSlot, TabTrigger, type TabTriggerSlotProps } from 'expo-router/ui';
import type { ComponentProps } from 'react';
import { Platform, Pressable, StyleSheet, View } from 'react-native';
import { SafeAreaProvider, useSafeAreaInsets } from 'react-native-safe-area-context';
import Svg, { Path, Rect } from 'react-native-svg';

import { T } from '../parts/basics';
import { useColors, useWide } from '../theme';

function Brand() {
  return (
    <View style={styles.brand}>
      <Svg width={30} height={30} viewBox="0 0 36 36" aria-hidden>
        <Rect width={36} height={36} rx={8} fill="#14213a"/>
        <Path d="M5 23c4 0 5-3 8-8s5-7 8-7 5 5 10 12" fill="none" stroke="#5aa5f5" strokeWidth={3.4} strokeLinecap="round"/>
      </Svg>
      <T kind="strong">Gridcast</T>
    </View>
  );
}

type TabProps = Omit<TabTriggerSlotProps, 'ref'> & Pick<ComponentProps<typeof Pressable>, 'ref'>;

function Tab({ isFocused, children, ...link }: TabProps) {
  const colors = useColors();
  return (
    <Pressable {...link} aria-current={isFocused ? 'page' : undefined} style={styles.tab}>
      <T kind={isFocused ? 'strong' : 'body'} color={isFocused ? colors.ink : colors.soft}>{children}</T>
      <View style={[styles.under, { backgroundColor: isFocused ? colors.ours : 'transparent' }]}/>
    </Pressable>
  );
}

/** At the bottom on a phone, within reach of a thumb, and at the top elsewhere. */
function Bar({ children, ...list }: TabListProps) {
  const colors = useColors();
  const wide = useWide();
  const { bottom } = useSafeAreaInsets();
  return (
    <View {...list} role="navigation" style={wide ? styles.barWide : [styles.bar, { backgroundColor: colors.panel, borderColor: colors.line, paddingBottom: Platform.OS === 'web' ? 0 : bottom }]}>
      {wide && <Brand/>}
      <View style={[styles.tabs, !wide && styles.spread]}>{children}</View>
    </View>
  );
}

function App() {
  const colors = useColors();
  const wide = useWide();
  const { top } = useSafeAreaInsets();
  return (
    <Tabs options={{ backBehavior: 'history' }} style={[styles.app, { backgroundColor: colors.page, paddingTop: Platform.OS === 'web' ? 0 : top, flexDirection: wide ? 'column' : 'column-reverse' }]}>
      <TabList asChild>
        <Bar>
          <TabTrigger name="index" href="/" asChild><Tab>Forecast</Tab></TabTrigger>
          <TabTrigger name="scores" href="/scores" asChild><Tab>Accuracy</Tab></TabTrigger>
          <TabTrigger name="record" href="/record" asChild><Tab>Record</Tab></TabTrigger>
        </Bar>
      </TabList>
      <TabSlot style={styles.screen}/>
    </Tabs>
  );
}

export default function Layout() {
  useFonts({ Archivo_400Regular, Archivo_600SemiBold, Archivo_700Bold }); // until they are here, the device's own font stands in
  return <SafeAreaProvider><App/></SafeAreaProvider>;
}

const styles = StyleSheet.create({
  app: { flex: 1 },
  screen: { flex: 1 },
  bar: { borderTopWidth: 1 },
  barWide: { flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', width: '100%', maxWidth: 1120, alignSelf: 'center', paddingHorizontal: 24, paddingTop: 14 },
  brand: { flexDirection: 'row', alignItems: 'center', gap: 10 },
  tabs: { flexDirection: 'row', gap: 12 },
  spread: { justifyContent: 'space-around' },
  tab: { minWidth: 88, minHeight: 52, alignItems: 'center', justifyContent: 'center' },
  under: { position: 'absolute', bottom: 4, height: 3, width: 36, borderRadius: 2 },
});
