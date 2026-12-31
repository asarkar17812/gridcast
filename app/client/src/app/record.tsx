import { useLayoutEffect, useRef, useState } from 'react';
import { Platform, StyleSheet, View, type ViewInstance } from 'react-native';

import { type Saved, useApi } from '../api';
import { BACKUP, check, OFFICIAL, type Result } from '../check';
import { page } from '../page';
import { Button, CELL, closing, GRID, hold, Inside, Out, Quiet, Screen, Section, T, Waiting } from '../parts/basics';
import { Fades, Opens, Words } from '../parts/change';
import { Compare } from '../parts/compare';
import { Views } from '../parts/views';
import { useStill } from '../street/moment';
import { size, useRoom, useWide } from '../theme';

const TAB = 'Forecast and reality, day by day | Gridcast';
export const generateMetadata = () => page('/record', TAB, "What Gridcast forecast for New York City's electricity use, what the city used, and how far off the forecast was. The days of 2027 are a public test.",
  'preview-record-2.png', "Seven drawn houses, one for each month from May to November 2026. Each window is a day, and the lower its shade, the further off Gridcast's forecast was. The lowest shades are in summer. The forecasts were made afterward, in December.");
const TITLE = 'Forecast and reality, day by day';

const GITHUB = 'https://github.com/asarkar17812/gridcast', web = Platform.OS === 'web';

/** What was changed later, if anything: the reader's own browser works it out. */
function Unchanged({ data, result, setResult }: { data: Saved; result: Result; setResult: (result: Result) => void }) {
  const wide = useWide(), [more, setMore] = useState(false), rest = useRef<ViewInstance>(null), still = useStill(), { answer, how } = result;
  const button = useRef<ViewInstance>(null), grown = useRef<() => void>(undefined);
  useLayoutEffect(() => { // each letter above gets a line more, and the button stays where it was pressed
    grown.current?.();
    grown.current = undefined;
  }, [result]);
  const run = () => {
    const tell = (next: Result) => { grown.current = hold(button.current); setResult(next); };
    setResult({ answer: 'Checking.', checked: {} });
    check(data.newest.filter((letter) => letter.public)).then(tell, () => tell({ answer: "GitHub didn't answer. Try again later.", checked: {} }));
  };
  const open = data.newest.filter((letter) => letter.public).length;
  return (
    <Inside style={styles.codes}>
      <Section>Was anything changed later?</Section>
      <T style={styles.line}>Each forecast is a public file, and a public list holds its check code, worked out from the whole file. Change one digit of the file, and its code no longer matches.</T>
      {data.broken && <T kind="strong">Entry {data.broken} of the list of full files doesn't fit the one before it. One of them was changed or damaged.</T>}
      {web && open > 0 && ( // phones have no such code calculator built in
        <View style={styles.check}>
          <Button ref={button} label={open === 1 ? 'Check the newest file' : `Check the newest ${open} files`} onPress={run}/>
          <View aria-live="polite" style={styles.wholeWidth}>
            <Opens open={answer !== ''}><View style={[styles.answer, wide && styles.wideAnswer]}><Words mark={answer}><T kind="strong">{answer}</T>{how && <T>{how}</T>}</Words></View></Opens>
          </View>
        </View>
      )}
      <Quiet label={more ? 'Show less' : "How the check works, and what it can't show"} aria-expanded={more} onPress={() => (more ? closing(rest.current, still, () => setMore(false)) : setMore(true))}/>
      <Opens open={more}>
        <View ref={rest} style={[styles.more, wide && styles.wideMore]}>
          <View style={[styles.text, wide && styles.half]}>
            <T>Each entry of the list also holds the code of the one before, so changing one means changing all later ones. Two outside services stamp the list, so a rewritten one would carry a later time.</T>
            <T>{data.official ? 'The full files stay private, so' : "The full files also hold the grid operator's forecast and stay private, so"} nobody else can check that the public numbers match them. {data.official && "The backup model's also hold the grid operator's forecast. "}The times above come from the program that makes the forecasts. Since the evening of December 30, 2026, it runs on Amazon's cloud. Before that, it ran on a home computer. GitHub keeps its own times.</T>
          </View>
          <View style={wide && [styles.half, styles.links]}>
            {data.official && <Out href={`${GITHUB}/tree/${OFFICIAL.files}`}>Public files and codes</Out>}
            <Out href={`${GITHUB}/tree/${BACKUP.files}`}>{data.official ? "The backup model's files" : 'Public files and codes'}</Out>
            <Out href={`${GITHUB}/tree/time-stamps`}>Time stamps</Out>
            {data.official && <Out href={`${GITHUB}/blob/${OFFICIAL.full}`}>Codes of the full files</Out>}
            <Out href={`${GITHUB}/blob/${BACKUP.full}`}>{data.official ? "Codes of the backup's full files" : 'Codes of the full files'}</Out>
            <Out href={`${GITHUB}/activity`}>GitHub's times</Out>
          </View>
        </View>
      </Opens>
    </Inside>
  );
}

export default function Record() {
  const wide = useWide(), two = useRoom(1000);
  const { data, failed, retry } = useApi<Saved>('record');
  const [result, setResult] = useState<Result>({ answer: '', checked: {} });
  const title = <T kind={wide ? 'title' : 'phoneTitle'}>{TITLE}</T>;
  const rule = <T style={[styles.line, two ? [styles.half, styles.level] : styles.rule]}>Gridcast is compared with a simple rule: the grid operator's forecast, corrected for its recent misses. <Out inline href={`${GITHUB}/blob/main/forecasts/README.md`}>Read the rules of the test</Out></T>;
  if (!data) return <Screen path="/record" tab={TAB}><Inside style={styles.top}>{title}<Waiting failed={failed} retry={retry}/></Inside></Screen>;
  return (
    <Screen path="/record" tab={TAB}>
      <Views data={data} checked={result.checked} top={(tested) => (
        <Inside style={styles.top}>
          {title}
          <View style={two && styles.two}>
            <View style={[two && styles.half, web && GRID]}>
              <Fades on={tested} style={[styles.words, web && CELL]}>
                <T kind={wide ? 'large' : 'unit'}>{data.past.title}</T>
                <T style={styles.line}>{data.past.note}</T>
              </Fades>
              <Fades on={!tested} style={[styles.words, web && CELL]}>
                <T kind={wide ? 'large' : 'unit'}>{data.test.title}</T>
                <T style={styles.line}>Since December 25, 2026, {data.days === 1 ? '1 forecast was' : `${data.days} forecasts were`} saved in advance, and {data.missed > 1 ? `${data.missed} days were` : data.missed ? '1 day was' : 'no day was'} skipped. {data.test.note}</T>
              </Fades>
            </View>
            {rule}
          </View>
        </Inside>
      )}/>
      <View style={styles.next}><Compare/></View>
      <Unchanged data={data} result={result} setResult={setResult}/>
    </Screen>
  );
}

const styles = StyleSheet.create({
  top: { paddingTop: 4, paddingBottom: 22, gap: 16 },
  rule: { marginTop: 4 },
  two: { flexDirection: 'row', gap: 72 },
  level: { marginTop: size(36 + 6) }, // with the words under the heading beside it
  words: { gap: 6 }, // both texts keep their place, so that the buttons below stay under the reader's finger
  next: { paddingTop: 48 },
  codes: { gap: 10, paddingBottom: 56 },
  line: { maxWidth: 600 },
  text: { gap: 10, maxWidth: 600 },
  check: { gap: 8, alignItems: 'flex-start' },
  wholeWidth: { alignSelf: 'stretch' },
  answer: { minHeight: size(125) }, // as high as the longest of its texts
  wideAnswer: { minHeight: size(50) },
  more: { gap: 14 },
  wideMore: { flexDirection: 'row', gap: 72 },
  half: { flex: 1 },
  links: { marginTop: -10 }, // a link's own room for a finger stands above its words
});
