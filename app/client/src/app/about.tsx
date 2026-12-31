import { StyleSheet, View } from 'react-native';

import { type Scores, useApi } from '../api';
import { page } from '../page';
import { Go, Inside, leads, Out, Screen, Section, T } from '../parts/basics';
import { LitWindow, Stone, Wall } from '../street/home';
import { COAL, useColors, useWide } from '../theme';

const MAIL = 'mailto:ayush.sarkar@nyu.edu';
const TAB = 'About Gridcast: who makes it, and why';
const LEAD = "Gridcast tests whether the grid operator's public forecast of New York City's electricity use can be improved, and by how much.";
export const generateMetadata = () => page('/about', TAB, `${LEAD} The grid operator has no part in it.`,
  'preview-about.png', "A lit window in a brick wall at night. Inside are a desk lamp, a laptop, a coffee, books, and a drawing of the forecast on the wall.");

export default function About() {
  const colors = useColors();
  const wide = useWide(), { data: scores } = useApi<Scores>('scores');
  const apart = <T style={[styles.apart, { borderColor: colors.rule }]}>NYISO, the grid operator, has no part in Gridcast, hasn't endorsed it and doesn't use it.</T>;
  return (
    <Screen path="/about" tab={TAB}>
      <Wall>
        <Inside style={[styles.house, wide && styles.wideHouse]}>
          <Stone><T kind={wide ? 'title' : 'phoneTitle'} color={COAL}>About Gridcast</T></Stone>
          <LitWindow
            first={<T color={COAL}><T kind={wide ? 'phoneHuge' : 'phoneLarge'} color={COAL}>Hi!</T> I've been studying math and CS, but I've been increasingly looking for ways to use my education to help others. I had this random idea for a project while taking a class on inverse problems and data assimilation, and given the increasing threats of climate change, I figured I could mess around and have some fun making something directly applicable to people's lives.</T>}
            second={<T color={COAL}>I've also wanted more exposure to actual logistics and end-to-end software, rather than only numerical algorithms in Python, so I've been trying to learn how to use AWS, AI, and other tools along the way. Claude Code in particular has been instrumental to Gridcast's development, and while I'd encountered much of the modeling and math on my own before this, it felt like a good way to practice what I've been learning alongside an AWS certificate.</T>}
          />
          <Stone wider><T color={COAL} style={styles.contact}>Contact: <T role="link" kind="strong" color={COAL} style={styles.mail} {...leads(MAIL)}>ayush.sarkar@nyu.edu</T></T></Stone>
        </Inside>
      </Wall>
      <Inside style={[styles.rest, wide && styles.wideRest]}>
        <View style={wide && styles.question}>
          <T kind={wide ? 'large' : 'phoneLarge'}>{LEAD}</T>
          {wide && apart}
        </View>
        <View style={[styles.answer, wide && styles.wideAnswer]}>
          <View style={styles.text}>
            <Section>Does it work?</Section>
            <T>{scores?.official
              ? `It's too early to say. Its forecasts for January to November 2026 were made afterward. On average they missed by ${scores.simple_rule.verdict.replace('smaller', 'less')} than a simple rule: the operator's forecast, corrected for its recent misses. In the busiest hours there was no clear difference. The same days helped to choose how Gridcast works, so expect it to do less well on new days.`
              : "A bit, but not clearly in summer or in the busiest hours. That's from a test covering January to November 2026."} A public test covers all of 2027. Its result comes once, on or after March{'\u00a0'}1, 2028.</T>
            <View style={styles.links}>
              <Go href="/how-it-works">How it works</Go>
              <Go href="/#accuracy">How far off is Gridcast?</Go>
            </View>
          </View>
          <View style={styles.text}>
            <Section>What it's made with</Section>
            <T>The models are in Python, the app in React Native. The daily forecasts and the website run on Amazon's cloud.</T>
            <Out href="https://github.com/asarkar17812/gridcast">Code on GitHub</Out>
          </View>
          {!wide && apart}
        </View>
      </Inside>
    </Screen>
  );
}

const styles = StyleSheet.create({
  house: { paddingVertical: 24 },
  wideHouse: { paddingVertical: 40, paddingHorizontal: 90 },
  contact: { paddingVertical: 10 },
  mail: { paddingVertical: 10, textDecorationLine: 'underline' },
  rest: { paddingTop: 34, paddingBottom: 48, gap: 30 },
  wideRest: { paddingTop: 56, paddingBottom: 64, flexDirection: 'row', gap: 72 },
  question: { flex: 1, gap: 28 },
  answer: { gap: 30 },
  wideAnswer: { flex: 1.5 },
  text: { gap: 10, maxWidth: 600 },
  links: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 28 },
  apart: { borderTopWidth: 1.5, paddingTop: 16, maxWidth: 600 },
});
