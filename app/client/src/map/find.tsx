// A field that finds a district by its name, or by a neighborhood in it.
import { useRef, useState } from 'react';
import { Platform, Pressable, StyleSheet, TextInput, View, type ViewInstance } from 'react-native';

import { T } from '../parts/basics';
import { face } from '../fonts';
import { COAL, PAPER, size } from '../theme';
import { find } from './areas';

export function Find({ onChoose, onOpen }: { onChoose: (id: string) => void; onOpen?: (view: ViewInstance | null) => void }) {
  const [text, setText] = useState(''), [at, setAt] = useState(0), [open, setOpen] = useState(false), field = useRef<{ blur: () => void }>(null), box = useRef<ViewInstance>(null);
  const found = find(text), shown = open && text.trim().length > 1;
  const take = (id: string) => { setText(''); setOpen(false); field.current?.blur(); onChoose(id); };
  const web = Platform.OS === 'web' ? {
    role: 'combobox', 'aria-expanded': shown, 'aria-controls': 'found', 'aria-autocomplete': 'list', 'aria-activedescendant': shown && found.length ? `found${at}` : undefined,
    onBlur: () => setOpen(false), onFocus: () => { setOpen(true); onOpen?.(box.current); },
    onKeyPress: (event: { nativeEvent: { key: string }; preventDefault: () => void }) => {
      const { key } = event.nativeEvent, step = { ArrowDown: 1, ArrowUp: -1 }[key];
      if (step && found.length) { event.preventDefault(); setAt((at + step + found.length) % found.length); }
      if (key === 'Escape') { setText(''); setOpen(false); }
    },
  } as object : {};
  return (
    <View ref={box}>
      <TextInput ref={field as never} aria-label="Find a neighborhood" placeholder="Find a neighborhood" placeholderTextColor="#3d4a49" value={text} autoCorrect={false} autoComplete="off" spellCheck={false} returnKeyType="go"
        onChangeText={(next) => { setText(next); setAt(0); setOpen(true); }} onSubmitEditing={() => { if (found[at]) take(found[at].area.id); }} style={[styles.field, face('text')]} {...web}/>
      {shown && (
        <View id="found" {...{ role: 'listbox' } as object} aria-label="Districts" style={styles.list}>
          {found.map(({ area, name }, i) => (
            <Pressable key={area.id} id={`found${i}`} role="option" aria-selected={i === at} onPress={() => take(area.id)} style={[styles.one, i === at && styles.chosen]}
              {...(Platform.OS === 'web' ? { tabIndex: -1, onMouseDown: (event: Event) => event.preventDefault() } as object : {})}>
              <T kind="small" color={COAL}>{name ?? area.name}</T>
              {name && <T kind="tinyText" color="#3d4a49">{`in ${area.name}`}</T>}
            </Pressable>
          ))}
          {!found.length && <View style={styles.one}><T kind="small" color={COAL}>No neighborhood with that name.</T></View>}
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  field: { height: 44, backgroundColor: PAPER, borderWidth: 1.5, borderColor: COAL, color: COAL, paddingHorizontal: 12, paddingTop: 2, fontSize: size(16) },
  list: { position: 'absolute', top: 46, left: 0, width: 300, backgroundColor: PAPER, borderWidth: 1.5, borderColor: COAL, zIndex: 5 },
  one: { minHeight: 44, paddingHorizontal: 12, paddingVertical: 5, justifyContent: 'center' },
  chosen: { backgroundColor: '#d9d5c0' },
});
