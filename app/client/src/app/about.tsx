import { StyleSheet, View } from 'react-native';

import { type Scores, useApi } from '../api';
import { page } from '../page';
import { Go, Note, Out, Screen, T } from '../parts/basics';

const TAB = 'About | Gridcast';
const LEAD = "Can the public forecast of New York City's electricity use be improved, and by how much? This project tests it.";
export const generateMetadata = () => page('/about', TAB, LEAD);

export default function About() {
  const { data } = useApi<Scores>('scores');
  return (
    <Screen tab={TAB} title="About Gridcast" lead={LEAD}>
      <View style={styles.notes}>
        <Note title="Who made it">
          <T>Hi, I'm Ayush. I've been studying math and CS, but I've been increasingly looking for ways to use my education to help others. I had this random idea for a project while taking a class on inverse problems and data assimilation, and given the increasing threats of climate change, I figured I could mess around and have some fun making something directly applicable to people's lives.</T>
          <T>I've also wanted more exposure to actual logistics and end-to-end software, rather than only numerical algorithms in Python, so I've been trying to learn how to use AWS, AI, and other tools along the way. Claude Code in particular has been instrumental to Gridcast's development, and while I'd encountered much of the modeling and math on my own before this, it felt like a good way to practice what I've been learning alongside an AWS certificate.</T>
          <Out href="mailto:ayush.sarkar@nyu.edu">ayush.sarkar@nyu.edu</Out>
        </Note>
        <Note title="The result for 2026">
          <T>{data?.summary}</T>
          <Go href="/scores">See the results and their limits</Go>
        </Note>
        <Note title="How it works">
          <T>Three models each correct the grid operator's forecast in their own way. Gridcast is their average. They use the operator's recent misses, weather and rooftop solar forecasts, and the calendar.</T>
          <Out href="https://github.com/asarkar17812/gridcast/blob/main/docs/load_model.md">Notes on the model</Out>
        </Note>
        <Note title="How it is tested">
          <T>A public test runs over 2027. Its rules are fixed, and each forecast is saved before its day begins.</T>
          <Out href="https://github.com/asarkar17812/gridcast/blob/main/forecasts/README.md">Rules of the 2027 test</Out>
        </Note>
        <Note title="What it is made with">
          <T>The models are written in Python. This app is written in React Native and runs on Amazon's cloud.</T>
          <Out href="https://github.com/asarkar17812/gridcast">Code on GitHub</Out>
        </Note>
        <Note title="Independent of the grid operator">
          <T>NYISO, the grid operator, takes no part in Gridcast, has not endorsed it and does not use it.</T>
        </Note>
      </View>
    </Screen>
  );
}

const styles = StyleSheet.create({ notes: { gap: 28, marginTop: 8 } });
