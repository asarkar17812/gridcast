import { useRef, useState } from 'react';
import { Platform, StyleSheet, View, type ViewInstance } from 'react-native';
import Svg from 'react-native-svg';

import { type Saved, useApi } from '../api';
import { check, type Result } from '../check';
import { page } from '../page';
import { Button, CELL, closing, COMES, GRID, Inside, Out, Quiet, Screen, Section, T, Waiting } from '../parts/basics';
import { Compare } from '../parts/compare';
import { LittleBox } from '../parts/masonry';
import { Views } from '../parts/views';
import { useStill } from '../street/moment';
import { useTextScale, useWalls, useWide } from '../theme';

const TAB = 'Record of saved forecasts | Gridcast';
export const generateMetadata = () => page('/record', TAB, "See Gridcast's forecasts by week, month and year, how far off they were, and check the files yourself.");
const TITLE = "Gridcast's record, day by day";

const GITHUB = 'https://github.com/asarkar17812/gridcast', web = Platform.OS === 'web';

/** What was changed later, if anything: the reader's own browser works it out. */
function Unchanged({ data, result: { answer, how }, run }: { data: Saved; result: Result; run: () => void }) {
  const wide = useWide(), [more, setMore] = useState(false), rest = useRef<ViewInstance>(null), still = useStill(), open = data.newest.filter((letter) => letter.public).length;
  return (
    <Inside style={styles.codes}>
      <Section>Was anything changed later?</Section>
      <T style={styles.line}>Each forecast is a public file, and a public list holds its check code, worked out from the whole file. Change one digit, and they no longer match.</T>
      {data.broken && <T kind="strong">Entry {data.broken} of the list of full files doesn't fit the one before it. One of them was changed or damaged.</T>}
      {web && open > 0 && ( // phones have no such code calculator built in
        <View style={styles.check}>
          <Button label={open === 1 ? 'Check the newest file' : `Check the newest ${open} files`} onPress={run}/>
          <View aria-live="polite">{answer !== '' && <T kind="strong">{answer}</T>}{how && <T>{how}</T>}</View>
        </View>
      )}
      <Quiet label={more ? 'Show less' : 'How the check works, and what it can’t show'} aria-expanded={more} onPress={() => (more ? closing(rest.current, still, () => setMore(false)) : setMore(true))}/>
      {more && (
        <View ref={rest} style={[styles.more, wide && styles.wideMore, COMES]}>
          <View style={[styles.text, wide && styles.half]}>
            <T>Each entry of the list also holds the code of the one before, so changing one means changing all later ones. Two outside services stamp the list, so a rewritten one would carry a later time.</T>
            <T>The full files also hold the grid operator's forecast and stay private, so nobody else can check that the public numbers match them. The times above come from the author's computer. GitHub keeps its own.</T>
          </View>
          <View style={wide && styles.half}>
            <Out href={`${GITHUB}/tree/public-forecast`}>Public files and codes</Out>
            <Out href={`${GITHUB}/tree/time-stamps`}>Time stamps</Out>
            <Out href={`${GITHUB}/blob/main/forecasts/ledger.jsonl`}>Codes of the full files</Out>
            <Out href={`${GITHUB}/activity`}>GitHub's times</Out>
          </View>
        </View>
      )}
    </Inside>
  );
}

export default function Record() {
  const wide = useWide(), walls = useWalls(), large = useTextScale() >= 1.3;
  const { data, failed, retry } = useApi<Saved>('record');
  const [result, setResult] = useState<Result>({ answer: '', checked: {} });
  const title = <T kind={wide ? 'title' : 'phoneTitle'}>{TITLE}</T>;
  if (!data) return <Screen path="/record" tab={TAB}><Inside style={styles.top}>{title}<Waiting failed={failed} retry={retry}/></Inside></Screen>;
  const { tomorrow } = data;
  const run = () => {
    setResult({ answer: 'Checking.', checked: {} });
    check(data.newest.filter((letter) => letter.public)).then(setResult, () => setResult({ answer: "GitHub didn't answer. Try again later.", checked: {} }));
  };
  return (
    <Screen path="/record" tab={TAB}>
      <Views data={data} checked={result.checked} top={(tested) => (
        <Inside style={styles.top}>
          {title}
          <View style={web && GRID}>
            {(web || tested) && (
              <View style={[styles.tested, web && CELL, web && !tested && styles.gone]}>
                <T kind={wide ? 'large' : 'unit'}>These forecasts weren't saved in advance.</T>
                <T>These days were forecast in December 2026, after they were over.</T>
              </View>
            )}
            {(web || !tested) && (
              <View style={[styles.saved, wide && styles.wideSaved, large && styles.high, web && CELL, web && tested && styles.gone]}>
                <Svg width={wide ? 86 : 64} height={wide ? 125 : 93} viewBox="0 0 72 105" aria-hidden><LittleBox full={tomorrow.made !== null} walls={walls}/></Svg>
                <View style={styles.words}>
                  <T kind={wide ? 'large' : 'unit'}>{data.days} {data.days === 1 ? 'day' : 'days'} saved in advance, {data.missed ? `${data.missed} ${data.missed === 1 ? 'day' : 'days'} skipped` : 'none skipped'}</T>
                  <T>{tomorrow.made ? "Tomorrow's is included." : "Tomorrow's isn't saved yet. The first try is at 9:30 AM."} All of 2027 is a test against a simple rule: the grid operator's forecast, corrected for its recent misses. <Out inline href={`${GITHUB}/blob/main/forecasts/README.md`}>Read the rules</Out></T>
                </View>
              </View>
            )}
          </View>
        </Inside>
      )}/>
      <View style={styles.next}><Compare/></View>
      <Unchanged data={data} result={result} run={run}/>
    </Screen>
  );
}

const styles = StyleSheet.create({
  top: { paddingTop: 4, paddingBottom: 22, gap: 16 },
  tested: { gap: 6, justifyContent: 'center', maxWidth: 720 },
  gone: { visibility: 'hidden' } as object, // keeps its place, so that the buttons below stay under the reader's finger
  saved: { flexDirection: 'row', alignItems: 'center', gap: 14 },
  wideSaved: { gap: 24 },
  high: { alignItems: 'flex-start' },
  words: { flex: 1, gap: 6, maxWidth: 720 },
  next: { paddingTop: 48 },
  codes: { gap: 10, paddingBottom: 56 },
  line: { maxWidth: 720 },
  text: { gap: 10 },
  check: { gap: 8, alignItems: 'flex-start' },
  more: { gap: 14 },
  wideMore: { flexDirection: 'row', gap: 56 },
  half: { flex: 1 },
});
