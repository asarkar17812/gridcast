import { useState } from 'react';
import { Platform, StyleSheet, View } from 'react-native';

import { type Saved, useApi } from '../api';
import { check, type Result } from '../check';
import { page } from '../page';
import { Button, Inside, Out, Screen, Section, T, Waiting } from '../parts/basics';
import { Compare } from '../parts/compare';
import { Letters } from '../parts/letters';
import { Mailbox } from '../street/mailbox';
import { COAL, useRoom, useWide } from '../theme';

const TAB = 'Record of saved forecasts | Gridcast';
export const generateMetadata = () => page('/record', TAB, "See Gridcast's newest forecasts and when each was saved, and check the files yourself.");
const TITLE = 'Each forecast is saved before its day begins';

const GITHUB = 'https://github.com/asarkar17812/gridcast';

export default function Record() {
  const wide = useWide();
  const beside = useRoom(700); // the mailbox stands beside the letters
  const { data, failed, retry } = useApi<Saved>('record');
  const [{ answer, how, checked }, setResult] = useState<Result>({ answer: '', checked: {} });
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
  const open = data.newest.filter((entry) => entry.public);
  const letters = (
    <View style={styles.pile}>
      <Letters entries={data.newest} checked={checked}/>
      {open.some(({ day }) => day <= '2026-12-27') && <T kind="small">Forecasts became public on December 27, 2026. Those for December 25 to 27 were saved in time but published late.</T>}
    </View>
  );
  const run = () => {
    setResult({ answer: 'Checking.', checked: {} });
    check(open).then(setResult, () => setResult({ answer: "GitHub didn't answer. Try again later.", checked: {} }));
  };
  const codes = (
    <View style={[styles.codes, !beside && styles.narrowText]}>
      <View style={styles.text}>
        <Section>Was anything changed later?</Section>
        <T>Each forecast above is a public file. A public list holds a code worked out from all its digits. If a digit changed later, the two would no longer match.</T>
        <T>{data.broken
          ? `Entry ${data.broken} of the list of full files doesn't fit the one before it. One of them was changed or damaged.`
          : 'Each entry also holds the code of the one before, so changing one means changing all later ones.'} Two outside services stamp the list, so a rewritten one would carry a later time.</T>
        {Platform.OS === 'web' && open.length > 0 && ( // phones have no such code calculator built in
          <View style={styles.check}>
            <Button label={open.length === 1 ? 'Check this file' : `Check these ${open.length} files`} onPress={run}/>
            <View aria-live="polite">{answer !== '' && <T kind="strong">{answer}</T>}{how && <T>{how}</T>}</View>
          </View>
        )}
        <T>The full files also hold the grid operator's forecast and stay private, so nobody else can check that the public numbers match them.</T>
        <T>The times above come from the author's computer. GitHub keeps its own.</T>
      </View>
      <View style={styles.links}>
        <Out href={`${GITHUB}/tree/public-forecast`}>Public files and codes</Out>
        <Out href={`${GITHUB}/tree/time-stamps`}>Time stamps</Out>
        <Out href={`${GITHUB}/blob/main/forecasts/ledger.jsonl`}>Codes of the full files</Out>
        <Out href={`${GITHUB}/activity`}>GitHub's times</Out>
      </View>
    </View>
  );
  const test = (
    <View style={[styles.text, !beside && styles.narrowText]}>
      <Section>The 2027 test</Section>
      <T>In 2027 Gridcast is tested against a simple rule: the grid operator's forecast, corrected for recent misses. December 2026 is practice. The final score comes once, on or after March 1, 2028.</T>
      <Out href={`${GITHUB}/blob/main/forecasts/README.md`}>Read the rules</Out>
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
      <Compare/>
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
  codes: { gap: 10 },
  check: { gap: 8, alignItems: 'flex-start' },
  pile: { gap: 10 },
  links: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 28 },
});
