import { Linking, StyleSheet, View } from 'react-native';

import { type Scores, useApi } from '../api';
import { page } from '../page';
import { Go, Inside, Out, Screen, T } from '../parts/basics';
import { LitWindow, Stone, Wall } from '../street/home';
import { COAL, useColors, useWide } from '../theme';

const MAIL = 'mailto:ayush.sarkar@nyu.edu';
const TAB = 'About | Gridcast';
const LEAD = "Can the public forecast of New York City's electricity use be improved, and by how much? This project tests it.";
export const generateMetadata = () => page('/about', TAB, LEAD);

export default function About() {
  const colors = useColors();
  const wide = useWide();
  const { data } = useApi<Scores>('scores');
  const apart = <T style={[styles.apart, { borderColor: colors.rule }]}>NYISO, the grid operator, has no part in Gridcast, hasn't endorsed it and doesn't use it.</T>;
  return (
    <Screen path="/about" tab={TAB}>
      <Wall>
        <Inside style={[styles.house, wide && styles.wideHouse]}>
          <Stone><T kind={wide ? 'title' : 'phoneTitle'} color={COAL}>About Gridcast</T></Stone>
          <LitWindow
            first={<T color={COAL}><T kind={wide ? 'phoneHuge' : 'phoneLarge'} color={COAL}>Hi, I'm Ayush.</T> I've been studying math and CS, but I've been increasingly looking for ways to use my education to help others. I had this random idea for a project while taking a class on inverse problems and data assimilation, and given the increasing threats of climate change, I figured I could mess around and have some fun making something directly applicable to people's lives.</T>}
            second={<T color={COAL}>I've also wanted more exposure to actual logistics and end-to-end software, rather than only numerical algorithms in Python, so I've been trying to learn how to use AWS, AI, and other tools along the way. Claude Code in particular has been instrumental to Gridcast's development, and while I'd encountered much of the modeling and math on my own before this, it felt like a good way to practice what I've been learning alongside an AWS certificate.</T>}
          />
          <Stone wider><T role="link" kind="strong" color={COAL} onPress={() => Linking.openURL(MAIL)} style={styles.mail} {...{ href: MAIL }}>ayush.sarkar@nyu.edu</T></Stone>
        </Inside>
      </Wall>
      <Inside style={[styles.rest, wide && styles.wideRest]}>
        <View style={wide && styles.question}>
          <T kind={wide ? 'large' : 'phoneLarge'}>{LEAD}</T>
          {wide && apart}
        </View>
        <View style={[styles.answer, wide && styles.wideAnswer]}>
          <View style={styles.text}>
            <T kind="heading">Does it work?</T>
            <T>A bit, in a test on January to November 2026. {data?.summary} A public test runs all through 2027.</T>
            <Go href="/scores">Scores and limits</Go>
          </View>
          <View style={styles.text}>
            <T kind="heading">How it works</T>
            <T>Three models are averaged. They build on the grid operator's forecast and its recent misses, weather and rooftop solar forecasts, and the calendar. The models are in Python, the app in React Native on Amazon's cloud.</T>
            <View style={styles.links}>
              <Out href="https://github.com/asarkar17812/gridcast/blob/main/docs/load_model.md">Model notes</Out>
              <Out href="https://github.com/asarkar17812/gridcast">Code on GitHub</Out>
            </View>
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
  mail: { paddingVertical: 10, textDecorationLine: 'underline' },
  rest: { paddingTop: 34, paddingBottom: 48, gap: 30 },
  wideRest: { paddingTop: 56, paddingBottom: 64, flexDirection: 'row', gap: 72 },
  question: { flex: 1, gap: 28 },
  answer: { gap: 30 },
  wideAnswer: { flex: 1.5 },
  text: { gap: 8, maxWidth: 680 },
  links: { flexDirection: 'row', flexWrap: 'wrap', columnGap: 28 },
  apart: { borderTopWidth: 1.5, paddingTop: 16, maxWidth: 680 },
});
