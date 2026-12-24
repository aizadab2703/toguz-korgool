// Design system from the canvas: warm felt background, flag red, ochre gold, wooden board.
import React from 'react';
import { Pressable, StyleSheet, Text, View, ViewStyle, TextStyle } from 'react-native';
import Svg, { Circle, Path, Line, G, Defs, RadialGradient, Stop } from 'react-native-svg';
import { N, State } from './engine/rules';

export const C = {
  bg: '#F7F1E8',
  card: '#FFFFFF',
  soft: '#EFE5D6',
  line: '#E3D5C1',
  text: '#2E2420',
  muted: '#7C6C60',
  red: '#B5392F',
  redDark: '#8A2B22',
  gold: '#E0A83C',
  goldSoft: '#FBEFD9',
  green: '#3A8A55',
  wood: '#A86C36',
  woodLight: '#C99158',
  woodDark: '#7E4A22',
  hole: '#3D2311',
  holeDeep: '#2A160A',
};

export const T = StyleSheet.create({
  h1: { fontSize: 28, fontWeight: '900', color: C.text },
  h2: { fontSize: 19, fontWeight: '800', color: C.text },
  h3: { fontSize: 16, fontWeight: '800', color: C.text },
  p: { fontSize: 15, color: C.muted, lineHeight: 21 },
  small: { fontSize: 12, color: C.muted },
  card: { backgroundColor: C.card, borderRadius: 20, padding: 16, borderWidth: 1, borderColor: C.line },
});

// ------------------------------------------------------------------ icons (stroke SVG)
const P: Record<string, string> = {
  play: 'M10 8l6 4-6 4z M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18',
  star: 'M12 2l3 6 6 1-4.5 4.5 1 6.5L12 17l-5.5 3 1-6.5L3 9l6-1z',
  chart: 'M6 20V10M12 20V4M18 20v-7',
  user: 'M12 4a4 4 0 1 0 0 8a4 4 0 1 0 0-8M4 21a8 8 0 0 1 16 0',
  bulb: 'M9 18h6M10 21h4M12 3a6 6 0 0 0-4 10.5c.8.8 1 1.5 1 2.5h6c0-1 .2-1.7 1-2.5A6 6 0 0 0 12 3z',
  undo: 'M9 14L4 9l5-5M4 9h11a5 5 0 0 1 0 10h-3',
  flag: 'M5 21V4h10l-1 4h6v8H10l1-4H5',
  back: 'M15 5l-7 7 7 7',
  friends: 'M9 4.5a3.5 3.5 0 1 0 0 7a3.5 3.5 0 1 0 0-7M2 20a7 7 0 0 1 14 0M17 6.5a2.5 2.5 0 1 0 0 5M15 20a5 5 0 0 1 7-4.5',
  robot: 'M8 8h8a3 3 0 0 1 3 3v6H5v-6a3 3 0 0 1 3-3zM12 4v4M9 13h.01M15 13h.01',
  pause: 'M8 5v14M16 5v14',
  next: 'M6 6v12l9-6zM17 6v12',
  globe: 'M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18M3 12h18M12 3c3 3.5 3 14.5 0 18M12 3c-3 3.5-3 14.5 0 18',
  close: 'M6 6l12 12M18 6L6 18',
  lock: 'M7 11h10v9H7zM9 11V8a3 3 0 0 1 6 0v3',
  check: 'M5 12l5 5 9-10',
  book: 'M4 5a2 2 0 0 1 2-2h14v16H6a2 2 0 0 0-2 2zM4 19V5',
};
export function Icon({ name, size = 22, color = C.text, width = 2 }: { name: keyof typeof P | string; size?: number; color?: string; width?: number }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke={color} strokeWidth={width} strokeLinecap="round" strokeLinejoin="round">
      <Path d={P[name]} />
    </Svg>
  );
}

// ------------------------------------------------------------------ cultural marks
export function Tunduk({ size = 64, color = C.red }: { size?: number; color?: string }) {
  return (
    <Svg width={size} height={size} viewBox="0 0 120 120">
      <Circle cx={60} cy={60} r={52} fill="none" stroke={color} strokeWidth={9} />
      <Path d="M30 20 Q60 60 30 100 M45 10 Q60 60 45 110 M90 20 Q60 60 90 100 M75 10 Q60 60 75 110" fill="none" stroke={color} strokeWidth={7} />
    </Svg>
  );
}
export function Horn({ w = 44, color = C.woodDark }: { w?: number; color?: string }) {
  return (
    <Svg width={w} height={w * 0.6} viewBox="0 0 150 90">
      <Path d="M75 85 V50 C75 30 55 15 40 25 C28 33 32 52 46 50 C55 49 55 38 48 37 M75 50 C75 30 95 15 110 25 C122 33 118 52 104 50 C95 49 95 38 102 37" fill="none" stroke={color} strokeWidth={9} strokeLinecap="round" />
    </Svg>
  );
}
/** The flag's sun: 40 rays (the 40 tribes) around a disc, used as a calm backdrop. */
export function Sun({ size = 300, color = 'rgba(224,168,60,0.16)', disc }: { size?: number; color?: string; disc?: string }) {
  const r = size / 2;
  return (
    <Svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
      <G>
        {Array.from({ length: 40 }, (_, i) => {
          const a = (i / 40) * Math.PI * 2;
          return <Line key={i} x1={r + Math.cos(a) * r * 0.3} y1={r + Math.sin(a) * r * 0.3} x2={r + Math.cos(a) * r} y2={r + Math.sin(a) * r} stroke={color} strokeWidth={size / 60} />;
        })}
      </G>
      {disc ? <Circle cx={r} cy={r} r={r * 0.3} fill={disc} /> : null}
    </Svg>
  );
}

// ------------------------------------------------------------------ avatar: face + ak kalpak
export type Look = { skin: string; hat: string; ring: string; kind?: 'm' | 'f' | 'g' };
export function Avatar({ size = 44, skin = '#E9B98C', hat = '#FFFFFF', ring = C.gold, kind = 'm' }: { size?: number } & Partial<Look>) {
  const eyes = (
    <>
      <Circle cx={43} cy={62} r={2.5} fill="#1A0E0B" />
      <Circle cx={57} cy={62} r={2.5} fill="#1A0E0B" />
      <Path d="M44 71 Q50 75 56 71" fill="none" stroke="#1A0E0B" strokeWidth={2.5} />
    </>
  );
  return (
    <View style={{ width: size, height: size, borderRadius: size / 2, borderWidth: 3, borderColor: ring, backgroundColor: C.soft, overflow: 'hidden' }}>
      <Svg width="100%" height="100%" viewBox="0 0 100 100">
        {kind === 'f' ? (
          <>
            {/* элечек: white wrapped headdress framing the face, chin cloth */}
            <Path d="M14 100 Q50 66 86 100 Z" fill={ring} />
            <Path d="M24 78 Q22 46 30 34 L70 34 Q78 46 76 78 Q50 96 24 78 Z" fill="#FFFFFF" stroke={C.line} strokeWidth={2} />
            <Circle cx={50} cy={62} r={18} fill={skin} />
            <Path d="M26 40 Q24 14 50 10 Q76 14 74 40 Q50 32 26 40 Z" fill="#FFFFFF" stroke={C.line} strokeWidth={2} />
            <Path d="M28 30 Q50 22 72 30" fill="none" stroke={C.line} strokeWidth={2} />
            <Path d="M30 39 Q50 33 70 39" fill="none" stroke={hat} strokeWidth={3} />
            {eyes}
          </>
        ) : kind === 'g' ? (
          <>
            {/* girl: dark hair, two braids, round тебетей-style cap with an owl feather */}
            <Path d="M20 100 Q50 72 80 100 Z" fill={ring} />
            <Path d="M30 60 Q26 84 34 98 L40 98 Q34 82 36 62 Z" fill="#2A1A12" />
            <Path d="M70 60 Q74 84 66 98 L60 98 Q66 82 64 62 Z" fill="#2A1A12" />
            <Circle cx={50} cy={58} r={22} fill="#2A1A12" />
            <Circle cx={50} cy={63} r={18} fill={skin} />
            <Path d="M32 52 Q50 40 68 52 Q50 46 32 52 Z" fill="#2A1A12" />
            <Path d="M30 44 Q30 24 50 22 Q70 24 70 44 Q50 38 30 44 Z" fill={hat} />
            <Path d="M30 44 Q50 38 70 44" fill="none" stroke={C.gold} strokeWidth={3} />
            <Path d="M58 24 Q66 8 74 6 Q68 16 62 26 Z" fill="#F4EDE2" stroke={C.line} strokeWidth={1.5} />
            {eyes}
          </>
        ) : (
          <>
            <Path d="M20 100 Q50 72 80 100 Z" fill={ring} />
            <Circle cx={50} cy={62} r={20} fill={skin} />
            <Path d="M28 50 L36 14 Q50 4 64 14 L72 50 Z" fill={hat} stroke={hat === '#FFFFFF' ? C.line : 'none'} strokeWidth={2} />
            <Path d="M26 50 Q50 58 74 50 L74 46 Q50 54 26 46 Z" fill="#1A0E0B" />
            <Path d="M40 22 L50 40 L60 22" fill="none" stroke="#1A0E0B" strokeWidth={3} />
            {eyes}
          </>
        )}
      </Svg>
    </View>
  );
}

// ------------------------------------------------------------------ buttons
export function Button({ title, onPress, kind = 'primary', style, disabled, icon, textStyle }: { title: string; onPress: () => void; kind?: 'primary' | 'gold' | 'soft' | 'ghost'; style?: ViewStyle; disabled?: boolean; icon?: string; textStyle?: TextStyle }) {
  const bg = { primary: C.red, gold: C.gold, soft: C.soft, ghost: 'transparent' }[kind];
  const fg = kind === 'primary' ? '#FFFFFF' : C.text;
  return (
    <Pressable accessibilityRole="button" accessibilityLabel={title} disabled={disabled} onPress={onPress} style={({ pressed }) => [S.btn, { backgroundColor: bg, borderWidth: kind === 'ghost' ? 1 : 0, borderColor: C.line, opacity: disabled ? 0.4 : pressed ? 0.85 : 1 }, style]}>
      {icon ? <Icon name={icon} size={20} color={fg} /> : null}
      <Text style={[S.btnText, { color: fg }, textStyle]}>{title}</Text>
    </Pressable>
  );
}
export function IconButton({ icon, label, onPress, disabled }: { icon: string; label: string; onPress: () => void; disabled?: boolean }) {
  return (
    <Pressable accessibilityRole="button" accessibilityLabel={label} disabled={disabled} onPress={onPress} style={({ pressed }) => [S.iconBtn, { opacity: disabled ? 0.35 : pressed ? 0.8 : 1 }]}>
      <Icon name={icon} size={20} />
      <Text style={{ fontSize: 11, fontWeight: '800', color: C.text }}>{label}</Text>
    </Pressable>
  );
}
export function Chip({ label, active, onPress }: { label: string; active?: boolean; onPress?: () => void }) {
  return (
    <Pressable accessibilityRole="button" onPress={onPress} style={{ paddingHorizontal: 14, paddingVertical: 9, borderRadius: 999, backgroundColor: active ? C.red : C.soft }}>
      <Text style={{ fontWeight: '800', fontSize: 13, color: active ? '#FFFFFF' : C.text }}>{label}</Text>
    </Pressable>
  );
}

// ------------------------------------------------------------------ the board
function Stone({ d, tone }: { d: number; tone: number }) {
  const shades = [['#FFFFFF', '#EEE6D8', '#A99A84'], ['#FBF6EE', '#DDD0BC', '#968670'], ['#FFFDF8', '#E6DCCB', '#9F8F78']][tone % 3];
  const id = `g${tone % 3}`;
  return (
    <Svg width={d} height={d} viewBox="0 0 20 20" style={{ margin: 1 }}>
      <Defs>
        <RadialGradient id={id} cx="35%" cy="30%" r="70%">
          <Stop offset="0" stopColor={shades[0]} />
          <Stop offset="0.45" stopColor={shades[1]} />
          <Stop offset="1" stopColor={shades[2]} />
        </RadialGradient>
      </Defs>
      <Circle cx={10} cy={11} r={9} fill="rgba(0,0,0,0.35)" />
      <Circle cx={10} cy={10} r={9} fill={`url(#${id})`} />
    </Svg>
  );
}

function Hole({ count, isTuz, selected, flash, top, number, onPress, dot, hint }: { count: number; isTuz: boolean; selected: boolean; flash: boolean; top: boolean; number: number; onPress?: () => void; dot: number; hint: boolean }) {
  const shown = Math.min(count, 28);
  const ring = selected ? C.gold : hint ? '#F2C76A' : isTuz ? '#D2453B' : 'transparent';
  return (
    <Pressable accessibilityRole="button" accessibilityLabel={`${number}: ${count}`} onPress={onPress} disabled={!onPress} style={[S.hole, { flexDirection: top ? 'column-reverse' : 'column', borderColor: ring, backgroundColor: flash ? '#6B4220' : C.hole }]}>
      <Text style={[S.count, { color: selected ? '#FFD27A' : isTuz ? '#FFB2A8' : '#E8D6BC' }]}>{isTuz ? 'ТУЗ' : count}</Text>
      <View style={S.stones}>
        {isTuz ? <Horn w={dot * 2.6} color="#D2453B" /> : Array.from({ length: shown }, (_, i) => <Stone key={i} d={dot} tone={i * 7 + count} />)}
      </View>
      <Text style={S.num}>{number}</Text>
    </Pressable>
  );
}

function Kazan({ value, mine, label }: { value: number; mine?: boolean; label: string }) {
  return (
    <View style={S.kazan}>
      <View style={[S.stones, { flex: 1, maxHeight: 40, overflow: 'hidden', justifyContent: 'flex-start' }]}>
        {Array.from({ length: Math.min(value, 54) }, (_, i) => <Stone key={i} d={8} tone={i} />)}
      </View>
      <View style={{ alignItems: 'flex-end' }}>
        <Text style={{ fontSize: 9, fontWeight: '800', letterSpacing: 1, color: '#D2B48E' }}>{label}</Text>
        <Text style={[S.kazanVal, { color: mine ? '#FFD27A' : '#F3E6D2' }]}>{value}</Text>
      </View>
    </View>
  );
}

/**
 * Full-screen board. `bottom` is the player at the bottom (holes 1..9 left to right); the top row
 * shows the other player's holes 9..1, so sowing runs counter-clockwise on screen.
 */
export function Board({ state, bottom, selected, flash, hintHole, onHole, dot = 11, kazanLabels }: { state: State; bottom: 0 | 1; selected: number | null; flash: number | null; hintHole?: number | null; onHole?: (h: number) => void; dot?: number; kazanLabels: [string, string] }) {
  const top = (1 - bottom) as 0 | 1;
  const topIdx = Array.from({ length: N }, (_, k) => top * N + (N - 1 - k));
  const botIdx = Array.from({ length: N }, (_, k) => bottom * N + k);
  const isTuz = (i: number) => state.tuz[0] === i || state.tuz[1] === i;
  const canTap = (i: number) => !!onHole && state.toMove === bottom && state.holes[i] > 0 && !isTuz(i);
  return (
    <View style={S.board}>
      <View style={S.row}>
        {topIdx.map((i) => <Hole key={i} count={state.holes[i]} isTuz={isTuz(i)} selected={false} hint={false} flash={flash === i} top number={(i % N) + 1} dot={dot} />)}
      </View>
      <View style={S.kazans}>
        <Kazan label={kazanLabels[0]} value={state.kazan[top]} />
        <Horn w={34} />
        <Kazan label={kazanLabels[1]} value={state.kazan[bottom]} mine />
      </View>
      <View style={S.row}>
        {botIdx.map((i) => (
          <Hole key={i} count={state.holes[i]} isTuz={isTuz(i)} selected={selected === i % N && state.toMove === bottom} hint={hintHole === i % N && state.toMove === bottom} flash={flash === i} top={false} number={(i % N) + 1} dot={dot} onPress={canTap(i) ? () => onHole!(i % N) : undefined} />
        ))}
      </View>
    </View>
  );
}

export const S = StyleSheet.create({
  btn: { minHeight: 52, borderRadius: 16, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 18, flexDirection: 'row', gap: 8 },
  btnText: { fontSize: 16, fontWeight: '800' },
  iconBtn: { flex: 1, minHeight: 54, borderRadius: 16, backgroundColor: C.card, alignItems: 'center', justifyContent: 'center', gap: 2, borderBottomWidth: 1, borderBottomColor: C.line },
  board: { flex: 1, backgroundColor: C.wood, borderRadius: 28, padding: 9, gap: 9, borderTopWidth: 3, borderTopColor: C.woodLight, borderBottomWidth: 4, borderBottomColor: C.woodDark, shadowColor: '#5A3214', shadowOpacity: 0.3, shadowRadius: 16, shadowOffset: { width: 0, height: 12 }, elevation: 8 },
  row: { flex: 1, flexDirection: 'row', gap: 4 },
  hole: { flex: 1, borderRadius: 999, borderWidth: 3, alignItems: 'center', justifyContent: 'space-between', paddingVertical: 8 },
  stones: { flexDirection: 'row', flexWrap: 'wrap', justifyContent: 'center', alignContent: 'center', flex: 1, paddingVertical: 4 },
  count: { fontSize: 12, fontWeight: '800' },
  num: { fontSize: 10, fontWeight: '700', color: '#B9946C' },
  kazans: { flexDirection: 'row', gap: 8, height: 52, alignItems: 'center' },
  kazan: { flex: 1, height: 52, borderRadius: 26, backgroundColor: C.holeDeep, flexDirection: 'row', alignItems: 'center', paddingHorizontal: 14, gap: 8 },
  kazanVal: { fontSize: 22, fontWeight: '900' },
});
