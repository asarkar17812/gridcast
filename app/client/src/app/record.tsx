import { useState } from 'react';
import { Platform, StyleSheet, View } from 'react-native';

import { type Saved, useApi } from '../api';
import { page } from '../page';
import { Button, Inside, Out, Screen, Section, T, Waiting } from '../parts/basics';
import { Letters } from '../parts/letters';
import { Mailbox } from '../street/mailbox';
import { COAL, useRoom, useWide } from '../theme';

const TAB = 'Record of saved forecasts | Gridcast';
export const generateMetadata = () => page('/record', TAB, 'Each Gridcast forecast is saved before its day begins. See when each was made, and check the record yourself.');
const TITLE = 'Each forecast is saved before its day begins';

const LEDGER = 'https://raw.githubusercontent.com/asarkar17812/gridcast/main/forecasts/ledger.jsonl';

/** Reads the record from GitHub, not from this app's service, and works every code out again. */
async function check() {
  const lines = (await (await fetch(LEDGER, { cache: 'no-store' })).text()).split('\n').slice(0, -1);
  let before: string | null = null;
  for (const [i, line] of lines.entries()) {
    if (JSON.parse(line).previous_line_sha256 !== before) return `Entry ${i + 1} doesn't fit the one before it.`;
    const code = await crypto.subtle.digest('SHA-256', new TextEncoder().encode(line));
    before = Array.from(new Uint8Array(code), (byte) => byte.toString(16).padStart(2, '0')).join('');
  }
  return `Your browser read ${lines.length} entries from GitHub, usually two a day. They all fit together.`;
}

/** Only on the website: phones have no such code calculator built in. */
function Check() {
  const [answer, setAnswer] = useState('');
  const run = () => {
    setAnswer('Checking.');
    check().then(setAnswer, () => setAnswer("GitHub didn't answer. Try again later."));
  };
  return (
    <View style={styles.check}>
      <Button label="Check the entries yourself" onPress={run}/>
      <T aria-live="polite">{answer}</T>
    </View>
  );
}

export default function Record() {
  const wide = useWide();
  const beside = useRoom(700); // the mailbox stands beside the letters
  const { data, failed, retry } = useApi<Saved>('record');
  const title = <T kind={wide ? 'title' : 'phoneTitle'}>{TITLE}</T>;
  if (!data) return <Screen path="/record" tab={TAB}><Inside style={styles.top}>{title}<Waiting failed={failed} retry={retry}/></Inside></Screen>;
  const { tomorrow } = data;
  const mailbox = (
    <Mailbox full={tomorrow.made !== null}>
      <View>
        <T kind={wide ? 'large' : 'phoneLarge'} color={COAL}>{data.days} {data.days === 1 ? 'day' : 'days'} saved.</T>
        <T kind={wide ? 'large' : 'phoneLarge'} color={COAL}>{data.missed || 'None'} missed.</T>
      </View>
      <T color={COAL}>{tomorrow.made ? "Tomorrow's is included." : "Tomorrow's isn't saved yet. The first try is at 9:30 AM."}</T>
    </Mailbox>
  );
  const letters = <Letters entries={data.newest}/>;
  const codes = (
    <View style={[styles.text, !beside && styles.narrowText]}>
      <Section>What the codes are for</Section>
      <T>Each code belongs to a day's full file, which stays private because it also holds the grid operator's forecast. If that file is shown later, its code tells whether a digit was changed. It can't tell whether the forecast was any good.</T>
      <T>Gridcast's own numbers are public, with codes of their own.</T>
      <Out href="https://github.com/asarkar17812/gridcast/tree/public-forecast">See them on GitHub</Out>
      <T>{data.broken
        ? `Entry ${data.broken} doesn't fit the one before it. One of them was changed or damaged.`
        : `Each entry holds the code of the one before, so changing an old one means changing all later ones.${Platform.OS === 'web' ? '' : ` All ${data.entries} fit together.`}`}</T>
      {Platform.OS === 'web' && <Check/>}
      <T>The times come from the author's computer.</T>
      <Out href="https://github.com/asarkar17812/gridcast/activity">See GitHub's own times</Out>
    </View>
  );
  const test = (
    <View style={[styles.text, !beside && styles.narrowText]}>
      <Section>The 2027 test</Section>
      <T>The test covers all of 2027. December 2026 is practice. The final score comes once, on or after March 1, 2028.</T>
      <Out href="https://github.com/asarkar17812/gridcast/blob/main/forecasts/README.md">Read the rules</Out>
    </View>
  );
  return (
    <Screen path="/record" tab={TAB}>
      <Inside style={styles.top}>
        {title}
        {beside ? (
          <View style={[styles.corner, wide && styles.wideCorner]}>
            <View style={{ width: wide ? 360 : 270, gap: 44 }}>{mailbox}{test}</View>
            <View style={styles.letters}>{letters}{codes}</View>
          </View>
        ) : <>{mailbox}{letters}{codes}{test}</>}
      </Inside>
    </Screen>
  );
}

const styles = StyleSheet.create({
  top: { paddingTop: 4, paddingBottom: 48, gap: 20 },
  corner: { flexDirection: 'row', gap: 28, alignItems: 'flex-start' },
  wideCorner: { gap: 56 },
  letters: { flex: 1, gap: 30 },
  text: { gap: 10, maxWidth: 600 },
  narrowText: { marginTop: 20 },
  check: { gap: 8, alignItems: 'flex-start' },
});
