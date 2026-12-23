import React from 'react';
import { Pressable, StyleSheet, Text, View, ViewStyle } from 'react-native';
import { N, State } from './engine/rules';

export const C = {
  bg: '#F7F1E8',
  card: '#FFFFFF',
  soft: '#EFE5D6',
  line: '#E3D5C1',
  text: '#2E2420',
  muted: '#7C6C60',
  red: '#B5392F',
  gold: '#E0A83C',
  dark: '#8A2B22',
  wood: '#A86C36',
  woodDark: '#7E4A22',
  hole: '#3D2311',
  holeDeep: '#2A160A',
  stone: '#EEE6D8',
};

export function Button({ title, onPress, kind = 'primary', style, disabled }: { title: string; onPress: () => void; kind?: 'primary' | 'gold' | 'soft'; style?: ViewStyle; disabled?: boolean }) {
  const bg = kind === 'primary' ? C.red : kind === 'gold' ? C.gold : C.soft;
  const fg = kind === 'soft' ? C.text : kind === 'gold' ? '#2E2420' : '#FFFFFF';
  return (
    <Pressable accessibilityRole="button" disabled={disabled} onPress={onPress} style={({ pressed }) => [s.btn, { backgroundColor: bg, opacity: disabled ? 0.4 : pressed ? 0.8 : 1 }, style]}>
      <Text style={[s.btnText, { color: fg }]}>{title}</Text>
    </Pressable>
  );
}

/** Tunduk (yurt crown) drawn with plain views: a ring with crossing bars. */
export function Tunduk({ size = 64, color = C.red }: { size?: number; color?: string }) {
  const bar = (rot: string, off: number) => (
    <View style={{ position: 'absolute', left: size / 2 - size * 0.04 + off, top: size * 0.08, width: size * 0.08, height: size * 0.84, backgroundColor: color, borderRadius: 4, transform: [{ rotate: rot }] }} />
  );
  return (
    <View style={{ width: size, height: size, borderRadius: size / 2, borderWidth: size * 0.08, borderColor: color, overflow: 'hidden' }}>
      {bar('0deg', -size * 0.18)}
      {bar('0deg', size * 0.1)}
      {bar('90deg', -size * 0.04)}
      {bar('90deg', size * 0.24 - size * 0.08)}
    </View>
  );
}

/** Simple avatar: face with an ak kalpak (white felt hat). */
export function Avatar({ size = 44, skin = '#E9B98C', hat = '#FFFFFF', ring = C.gold }: { size?: number; skin?: string; hat?: string; ring?: string }) {
  return (
    <View style={{ width: size, height: size, borderRadius: size / 2, borderWidth: 3, borderColor: ring, backgroundColor: C.soft, alignItems: 'center', justifyContent: 'flex-end', overflow: 'hidden' }}>
      <View style={{ position: 'absolute', top: size * 0.08, width: size * 0.42, height: size * 0.36, backgroundColor: hat, borderTopLeftRadius: size * 0.2, borderTopRightRadius: size * 0.2, borderWidth: hat === '#FFFFFF' ? 1 : 0, borderColor: C.line }} />
      <View style={{ position: 'absolute', top: size * 0.4, width: size * 0.5, height: size * 0.06, backgroundColor: '#2E2420', borderRadius: 3 }} />
      <View style={{ width: size * 0.4, height: size * 0.4, borderRadius: size * 0.2, backgroundColor: skin, marginBottom: size * 0.12 }} />
    </View>
  );
}

function Stone({ d }: { d: number }) {
  return (
    <View style={{ width: d, height: d, borderRadius: d / 2, backgroundColor: C.stone, borderWidth: 0.5, borderColor: '#A99A84', margin: 1, shadowColor: '#000', shadowOpacity: 0.45, shadowRadius: 1, shadowOffset: { width: 0, height: 1 }, elevation: 1 }}>
      <View style={{ position: 'absolute', left: d * 0.2, top: d * 0.15, width: d * 0.35, height: d * 0.3, borderRadius: d, backgroundColor: '#FFFFFF' }} />
    </View>
  );
}

function Hole({ count, isTuz, selected, flash, top, number, onPress, dot }: { count: number; isTuz: boolean; selected: boolean; flash: boolean; top: boolean; number: number; onPress?: () => void; dot: number }) {
  const shown = Math.min(count, 24);
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`${number}: ${count}`}
      onPress={onPress}
      disabled={!onPress}
      style={[s.hole, { flexDirection: top ? 'column-reverse' : 'column', borderColor: selected ? C.gold : isTuz ? C.red : 'transparent', backgroundColor: flash ? '#6B4220' : C.hole }]}
    >
      <Text style={[s.count, { color: selected ? '#FFD27A' : isTuz ? '#FFB2A8' : '#E8D6BC' }]}>{isTuz ? 'ТУЗ' : count}</Text>
      <View style={s.stones}>
        {Array.from({ length: shown }, (_, i) => (
          <Stone key={i} d={dot} />
        ))}
      </View>
      <Text style={s.num}>{number}</Text>
    </Pressable>
  );
}

/**
 * Full-width board. `bottom` is the player shown at the bottom (holes 1..9 left to right);
 * the top row shows the other player's holes 9..1 so sowing runs counter-clockwise on screen.
 */
export function Board({ state, bottom, selected, flash, onHole, dot = 11 }: { state: State; bottom: 0 | 1; selected: number | null; flash: number | null; onHole?: (h: number) => void; dot?: number }) {
  const top = (1 - bottom) as 0 | 1;
  const topIdx = Array.from({ length: N }, (_, k) => top * N + (N - 1 - k));
  const botIdx = Array.from({ length: N }, (_, k) => bottom * N + k);
  const isTuz = (i: number) => state.tuz[0] === i || state.tuz[1] === i;
  const canTap = (i: number) => onHole && state.toMove === bottom && state.holes[i] > 0 && !isTuz(i);
  return (
    <View style={s.board}>
      <View style={s.row}>
        {topIdx.map((i) => (
          <Hole key={i} count={state.holes[i]} isTuz={isTuz(i)} selected={false} flash={flash === i} top number={(i % N) + 1} dot={dot} />
        ))}
      </View>
      <View style={s.kazans}>
        <Kazan label={top} value={state.kazan[top]} />
        <Kazan label={bottom} value={state.kazan[bottom]} mine />
      </View>
      <View style={s.row}>
        {botIdx.map((i) => (
          <Hole key={i} count={state.holes[i]} isTuz={isTuz(i)} selected={selected === i % N && state.toMove === bottom} flash={flash === i} top={false} number={(i % N) + 1} dot={dot} onPress={canTap(i) ? () => onHole!(i % N) : undefined} />
        ))}
      </View>
    </View>
  );
}

function Kazan({ value, mine }: { label: number; value: number; mine?: boolean }) {
  return (
    <View style={s.kazan}>
      <View style={[s.stones, { flex: 1, maxHeight: 40, overflow: 'hidden', justifyContent: 'flex-start' }]}>
        {Array.from({ length: Math.min(value, 60) }, (_, i) => (
          <Stone key={i} d={7} />
        ))}
      </View>
      <Text style={[s.kazanVal, { color: mine ? '#FFD27A' : '#F3E6D2' }]}>{value}</Text>
    </View>
  );
}

export const s = StyleSheet.create({
  btn: { minHeight: 52, borderRadius: 16, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 18 },
  btnText: { fontSize: 16, fontWeight: '800' },
  board: { flex: 1, backgroundColor: C.wood, borderRadius: 26, padding: 9, gap: 8, borderTopWidth: 3, borderTopColor: '#C99158', borderBottomWidth: 4, borderBottomColor: C.woodDark, shadowColor: '#5A3214', shadowOpacity: 0.3, shadowRadius: 14, shadowOffset: { width: 0, height: 10 }, elevation: 8 },
  row: { flex: 1, flexDirection: 'row', gap: 4 },
  hole: { flex: 1, borderRadius: 999, borderWidth: 3, alignItems: 'center', justifyContent: 'space-between', paddingVertical: 8 },
  stones: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'center', alignContent: 'center', flex: 1, paddingVertical: 4 },
  count: { fontSize: 13, fontWeight: '800' },
  num: { fontSize: 10, fontWeight: '700', color: '#B9946C' },
  kazans: { flexDirection: 'row', gap: 8, height: 54 },
  kazan: { flex: 1, borderRadius: 27, backgroundColor: C.holeDeep, flexDirection: 'row', alignItems: 'center', paddingHorizontal: 14, gap: 8 },
  kazanVal: { fontSize: 22, fontWeight: '900' },
  h1: { fontSize: 28, fontWeight: '900', color: C.text },
  h2: { fontSize: 20, fontWeight: '800', color: C.text },
  p: { fontSize: 15, color: C.muted, lineHeight: 21 },
  card: { backgroundColor: C.card, borderRadius: 20, padding: 16, borderWidth: 1, borderColor: C.line },
});
