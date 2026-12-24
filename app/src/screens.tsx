import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Pressable, ScrollView, Switch, Text, TextInput, View } from 'react-native';
import { applyMove, initialState, isOver, legalMoves, result, State } from './engine/rules';
import { agentMove, AgentSpec, bestHint, LADDER, Lang, winProbP0 } from './engine/ai';
import { STORIES, Strings } from './i18n';
import { Avatar, Board, Button, C, Chip, Icon, IconButton, Sun, T, Tunduk } from './ui';
import puzzles from './data/puzzles.json';

export type Profile = { name: string; avatar: number; rating: number; games: number; wins: number; puzzles: number[]; level: 'new' | 'some' | 'yes'; sound: boolean; breaks: boolean; history: number[] };
export type GameConfig = { mode: 'agent' | 'friend' | 'arena'; agent?: string; agentA?: string; agentB?: string; humanSide: 0 | 1; hints: boolean; speed?: number };
export type Outcome = { config: GameConfig; me: number | null; kazan: [number, number]; ratingDelta: number; unlocked: string | null };

export const AVATARS: { skin: string; hat: string; ring: string; kind: 'm' | 'f' | 'g' }[] = [
  { skin: '#E9B98C', hat: '#B5392F', ring: C.red, kind: 'f' },
  { skin: '#E9B98C', hat: '#FFFFFF', ring: C.red, kind: 'm' },
  { skin: '#F2C49B', hat: '#B5392F', ring: C.gold, kind: 'g' },
  { skin: '#D9A57A', hat: '#3A2A20', ring: C.gold, kind: 'm' },
  { skin: '#C98F62', hat: '#E0A83C', ring: '#5E9E6E', kind: 'f' },
  { skin: '#B9784C', hat: '#3A2A20', ring: '#5E9E6E', kind: 'm' },
  { skin: '#E0B08A', hat: '#1F7FA0', ring: '#1F7FA0', kind: 'g' },
  { skin: '#F0C8A0', hat: '#FFFFFF', ring: '#1F7FA0', kind: 'm' },
];
export const byId = (id?: string) => LADDER.find((a) => a.id === id) as AgentSpec;

// ------------------------------------------------------------------ layout helpers
export const Page = ({ children, scroll = true, pad = 18 }: { children: React.ReactNode; scroll?: boolean; pad?: number }) =>
  scroll ? (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={{ padding: pad, paddingTop: 54, gap: 14, paddingBottom: 30 }}>{children}</ScrollView>
  ) : (
    <View style={{ flex: 1, backgroundColor: C.bg, paddingTop: 46, paddingHorizontal: 8, paddingBottom: 14, gap: 8 }}>{children}</View>
  );

export const Header = ({ title, onBack, right }: { title: string; onBack?: () => void; right?: React.ReactNode }) => (
  <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
    {onBack && (
      <Pressable accessibilityRole="button" accessibilityLabel="back" onPress={onBack} style={{ width: 44, height: 44, borderRadius: 14, backgroundColor: C.soft, alignItems: 'center', justifyContent: 'center' }}>
        <Icon name="back" />
      </Pressable>
    )}
    <Text style={[T.h1, { fontSize: 24, flex: 1 }]}>{title}</Text>
    {right}
  </View>
);

export function TabBar({ t, active, go }: { t: Strings; active: string; go: (tab: 'home' | 'puzzles' | 'rating' | 'me') => void }) {
  const items: ['home' | 'puzzles' | 'rating' | 'me', string, string][] = [
    ['home', t.tabPlay, 'play'],
    ['puzzles', t.tabPuzzles, 'star'],
    ['rating', t.tabRating, 'chart'],
    ['me', t.tabMe, 'user'],
  ];
  return (
    <View style={{ flexDirection: 'row', backgroundColor: C.card, borderTopWidth: 1, borderTopColor: C.line, paddingBottom: 22, paddingTop: 8 }}>
      {items.map(([id, label, icon]) => (
        <Pressable key={id} accessibilityRole="tab" accessibilityState={{ selected: active === id }} onPress={() => go(id)} style={{ flex: 1, alignItems: 'center', gap: 3, paddingVertical: 4 }}>
          <Icon name={icon} color={active === id ? C.red : C.muted} />
          <Text style={{ fontSize: 11, fontWeight: active === id ? '900' : '700', color: active === id ? C.red : C.muted }}>{label}</Text>
        </Pressable>
      ))}
    </View>
  );
}

// ------------------------------------------------------------------ onboarding
export function Onboarding({ STR, onDone }: { STR: Record<Lang, Strings>; onDone: (lang: Lang, p: Profile) => void }) {
  const [step, setStep] = useState(0);
  const [lang, setLang] = useState<Lang>('ky');
  const [level, setLevel] = useState<Profile['level']>('new');
  const [name, setName] = useState('');
  const [avatar, setAvatar] = useState(0);
  const t = STR[lang];
  const finish = () =>
    onDone(lang, { name: name.trim() || (lang === 'en' ? 'Player' : 'Оюнчу'), avatar, level, rating: level === 'new' ? 800 : level === 'some' ? 1000 : 1200, games: 0, wins: 0, puzzles: [], sound: true, breaks: true, history: [] });
  return (
    <Page>
      <View style={{ alignItems: 'center', marginTop: 10, gap: 12 }}>
        <View style={{ width: 230, height: 230, alignItems: 'center', justifyContent: 'center' }}>
          <View style={{ position: 'absolute' }}><Sun size={230} /></View>
          <View style={{ width: 132, height: 132, borderRadius: 66, backgroundColor: C.gold, alignItems: 'center', justifyContent: 'center' }}>
            <Tunduk size={92} />
          </View>
        </View>
        <Text style={[T.h1, { fontSize: 34 }]}>{t.appName}</Text>
        <Text style={[T.p, { textAlign: 'center', maxWidth: 300 }]}>{t.tagline}</Text>
        <View style={{ flexDirection: 'row', gap: 6 }}>
          {[0, 1, 2].map((i) => <View key={i} style={{ width: i === step ? 22 : 8, height: 8, borderRadius: 4, backgroundColor: i === step ? C.red : C.line }} />)}
        </View>
      </View>
      <View style={[T.card, { gap: 10 }]}>
        {step === 0 && (
          <>
            <Text style={T.h2}>{t.chooseLang}</Text>
            {(['ky', 'ru', 'en'] as Lang[]).map((l) => <Button key={l} kind={l === lang ? 'primary' : 'soft'} title={{ ky: 'Кыргызча', ru: 'Русский', en: 'English' }[l]} onPress={() => setLang(l)} />)}
          </>
        )}
        {step === 1 && (
          <>
            <Text style={T.h2}>{t.doYouPlay}</Text>
            {([['new', t.playNo], ['some', t.playLittle], ['yes', t.playYes]] as const).map(([k, label]) => <Button key={k} kind={k === level ? 'primary' : 'soft'} title={label} onPress={() => setLevel(k)} />)}
          </>
        )}
        {step === 2 && (
          <>
            <Text style={T.h2}>{t.yourName}</Text>
            <TextInput accessibilityLabel={t.yourName} value={name} onChangeText={setName} placeholder={lang === 'en' ? 'Name' : 'Айбек'} placeholderTextColor={C.muted} style={{ minHeight: 50, borderRadius: 14, backgroundColor: C.soft, paddingHorizontal: 14, fontSize: 17, color: C.text }} />
            <Text style={T.h2}>{t.chooseAvatar}</Text>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 10 }}>
              {AVATARS.map((a, i) => (
                <Pressable key={i} accessibilityRole="button" accessibilityLabel={`avatar ${i + 1}`} onPress={() => setAvatar(i)} style={{ borderRadius: 40, borderWidth: 3, borderColor: i === avatar ? C.red : 'transparent' }}>
                  <Avatar size={58} {...a} />
                </Pressable>
              ))}
            </View>
          </>
        )}
      </View>
      <Button title={step < 2 ? t.next : t.start} onPress={() => (step < 2 ? setStep(step + 1) : finish())} />
    </Page>
  );
}

// ------------------------------------------------------------------ home (Play tab)
/** Level control (proposal Tier 1): the agent the player is expected to beat about 60% of the time,
 *  i.e. rated about 70 points below the player's rating (Elo gap for p = 0.6). */
export function levelFor(rating: number) {
  const want = rating - 70;
  return LADDER.reduce((best, a) => (Math.abs(a.rating - want) < Math.abs(best.rating - want) ? a : best), LADDER[0]);
}
export function Home({ t, profile, go, onQuick }: { t: Strings; profile: Profile; go: (to: 'agents' | 'friend' | 'arena' | 'puzzles') => void; onQuick?: (c: GameConfig) => void }) {
  const a = AVATARS[profile.avatar];
  const Tile = ({ title, sub, onPress, visual, tone = 'card' }: { title: string; sub: string; onPress: () => void; visual: React.ReactNode; tone?: 'card' | 'gold' }) => (
    <Pressable accessibilityRole="button" onPress={onPress} style={[T.card, { flex: 1, gap: 10, backgroundColor: tone === 'gold' ? C.goldSoft : C.card, borderColor: tone === 'gold' ? C.gold : C.line }]}>
      {visual}
      <View>
        <Text style={T.h3}>{title}</Text>
        <Text style={T.small}>{sub}</Text>
      </View>
    </Pressable>
  );
  return (
    <Page>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
        <Avatar size={50} {...a} />
        <View style={{ flex: 1 }}>
          <Text style={T.small}>{t.greeting}</Text>
          <Text style={T.h2}>{profile.name}</Text>
        </View>
        <View style={{ backgroundColor: C.soft, borderRadius: 14, paddingHorizontal: 12, paddingVertical: 8, alignItems: 'flex-end' }}>
          <Text style={{ fontSize: 10, fontWeight: '800', color: C.muted }}>{t.rating.toUpperCase()}</Text>
          <Text style={{ fontSize: 18, fontWeight: '900', color: C.red }}>{profile.rating}</Text>
        </View>
      </View>

      <Pressable accessibilityRole="button" accessibilityLabel={t.playNow} onPress={() => (onQuick ? onQuick({ mode: 'agent', agent: levelFor(profile.rating).id, humanSide: 0, hints: true }) : go('agents'))} style={{ backgroundColor: C.red, borderRadius: 26, padding: 20, overflow: 'hidden', minHeight: 160, justifyContent: 'flex-end' }}>
        <View style={{ position: 'absolute', right: -70, top: -70 }}><Sun size={260} color="rgba(255,214,120,0.35)" /></View>
        <View style={{ position: 'absolute', right: 18, top: 18, width: 88, height: 88, borderRadius: 44, backgroundColor: C.gold, alignItems: 'center', justifyContent: 'center' }}>
          <Tunduk size={60} />
        </View>
        <Text style={{ color: '#FFE6A8', fontWeight: '800', letterSpacing: 1.5, fontSize: 12 }}>{t.appName.toUpperCase()}</Text>
        <Text style={{ color: '#FFFFFF', fontSize: 32, fontWeight: '900' }}>{t.playNow}</Text>
        <Text style={{ color: '#FFFFFF', fontWeight: '700' }}>{t.playNowSub}</Text>
      </Pressable>

      <View style={{ flexDirection: 'row', gap: 12 }}>
        <Tile title={t.vsAgent} sub={t.vsAgentSub} onPress={() => go('agents')} visual={<View style={{ flexDirection: 'row' }}><Avatar size={38} {...LADDER[2].look} /><View style={{ marginLeft: -12 }}><Avatar size={38} {...LADDER[4].look} /></View></View>} />
        <Tile title={t.friendTitle} sub={t.samePhoneSub} onPress={() => go('friend')} visual={<View style={{ width: 38, height: 38, borderRadius: 12, backgroundColor: C.gold, alignItems: 'center', justifyContent: 'center' }}><Icon name="friends" /></View>} />
      </View>
      <View style={{ flexDirection: 'row', gap: 12 }}>
        <Tile title={t.arenaTitle} sub={t.arenaSub} onPress={() => go('arena')} visual={<View style={{ flexDirection: 'row', alignItems: 'center', gap: 4 }}><Avatar size={32} {...LADDER[3].look} /><Text style={{ fontWeight: '900', color: C.red, fontSize: 12 }}>VS</Text><Avatar size={32} {...LADDER[5].look} /></View>} />
        <Tile tone="gold" title={t.dailyPuzzle} sub={t.goalTuz} onPress={() => go('puzzles')} visual={<Text style={{ fontSize: 26, fontWeight: '900', color: C.text }}>2 <Text style={{ fontSize: 14 }}>{t.moves}</Text></Text>} />
      </View>
      <View style={[T.card, { flexDirection: 'row', alignItems: 'center', gap: 12, opacity: 0.7 }]}>
        <Icon name="globe" color={C.muted} />
        <View style={{ flex: 1 }}><Text style={T.h3}>{t.online}</Text><Text style={T.small}>{t.onlineSub}</Text></View>
        <Icon name="lock" color={C.muted} size={18} />
      </View>
    </Page>
  );
}

// ------------------------------------------------------------------ choose an agent
export function Agents({ t, lang, onBack, onStart }: { t: Strings; lang: Lang; onBack: () => void; onStart: (c: GameConfig) => void }) {
  const [id, setId] = useState('apa');
  const [side, setSide] = useState<0 | 1>(0);
  const [hints, setHints] = useState(true);
  const a = byId(id);
  return (
    <Page>
      <Header title={t.agentsTitle} onBack={onBack} />
      <View style={{ backgroundColor: C.red, borderRadius: 22, padding: 14, flexDirection: 'row', alignItems: 'center', gap: 14 }}>
        <Avatar size={66} {...a.look} />
        <View style={{ flex: 1 }}>
          <Text style={{ color: '#FFFFFF', fontSize: 20, fontWeight: '900' }}>{a.name} · {a.rating}</Text>
          <Text style={{ color: '#FFE6A8' }}>{a.blurb[lang]}</Text>
        </View>
      </View>
      {LADDER.map((x) => (
        <Pressable key={x.id} accessibilityRole="button" onPress={() => setId(x.id)} style={[T.card, { flexDirection: 'row', alignItems: 'center', gap: 12, padding: 10, borderColor: id === x.id ? C.gold : C.line, borderWidth: id === x.id ? 2 : 1, backgroundColor: id === x.id ? C.goldSoft : C.card }]}>
          <Avatar size={48} {...x.look} />
          <View style={{ flex: 1 }}>
            <Text style={T.h3}>{x.name}</Text>
            <Text style={T.small}>{x.blurb[lang]}</Text>
          </View>
          <Text style={{ fontWeight: '900', color: C.red }}>{x.rating}</Text>
        </Pressable>
      ))}
      <View style={[T.card, { gap: 10 }]}>
        <Text style={T.h3}>{t.side}</Text>
        <View style={{ flexDirection: 'row', gap: 8 }}>
          <Button style={{ flex: 1 }} kind={side === 0 ? 'primary' : 'soft'} title={t.you} onPress={() => setSide(0)} />
          <Button style={{ flex: 1 }} kind={side === 1 ? 'primary' : 'soft'} title={a.name} onPress={() => setSide(1)} />
        </View>
        <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
          <Text style={T.h3}>{t.hintsOn}</Text>
          <Switch value={hints} onValueChange={setHints} trackColor={{ true: C.red, false: C.line }} />
        </View>
      </View>
      <Button title={t.playWith(a.name)} onPress={() => onStart({ mode: 'agent', agent: id, humanSide: side, hints })} />
    </Page>
  );
}

// ------------------------------------------------------------------ friend setup
export function Friend({ t, onBack, onStart }: { t: Strings; onBack: () => void; onStart: (c: GameConfig) => void }) {
  return (
    <Page>
      <Header title={t.friendTitle} onBack={onBack} />
      <Pressable accessibilityRole="button" onPress={() => onStart({ mode: 'friend', humanSide: 0, hints: true })} style={[T.card, { flexDirection: 'row', alignItems: 'center', gap: 14 }]}>
        <View style={{ width: 52, height: 52, borderRadius: 16, backgroundColor: C.gold, alignItems: 'center', justifyContent: 'center' }}><Icon name="friends" size={26} /></View>
        <View style={{ flex: 1 }}><Text style={T.h3}>{t.samePhone}</Text><Text style={T.small}>{t.samePhoneSub}</Text></View>
        <Icon name="play" color={C.red} />
      </Pressable>
      <View style={[T.card, { flexDirection: 'row', alignItems: 'center', gap: 14, opacity: 0.65 }]}>
        <View style={{ width: 52, height: 52, borderRadius: 16, backgroundColor: C.soft, alignItems: 'center', justifyContent: 'center' }}><Icon name="globe" size={26} color={C.muted} /></View>
        <View style={{ flex: 1 }}><Text style={T.h3}>{t.friendOnline}</Text><Text style={T.small}>{t.friendOnlineSub}</Text></View>
        <Icon name="lock" color={C.muted} />
      </View>
    </Page>
  );
}

// ------------------------------------------------------------------ arena setup
export function Arena({ t, lang, onBack, onStart }: { t: Strings; lang: Lang; onBack: () => void; onStart: (c: GameConfig) => void }) {
  const [a, setA] = useState('akyn');
  const [b, setB] = useState('baatyr');
  const [speed, setSpeed] = useState(1);
  const Pick = ({ value, set, label }: { value: string; set: (s: string) => void; label: string }) => (
    <View style={{ gap: 8 }}>
      <Text style={T.h3}>{label}</Text>
      <ScrollView horizontal showsHorizontalScrollIndicator={false} contentContainerStyle={{ gap: 10 }}>
        {LADDER.map((x) => (
          <Pressable key={x.id} accessibilityRole="button" onPress={() => set(x.id)} style={{ alignItems: 'center', gap: 4, padding: 8, borderRadius: 16, backgroundColor: value === x.id ? C.goldSoft : C.card, borderWidth: value === x.id ? 2 : 1, borderColor: value === x.id ? C.gold : C.line }}>
            <Avatar size={46} {...x.look} />
            <Text style={{ fontWeight: '800', color: C.text, fontSize: 12 }}>{x.name}</Text>
            <Text style={{ fontSize: 11, color: C.red, fontWeight: '800' }}>{x.rating}</Text>
          </Pressable>
        ))}
      </ScrollView>
    </View>
  );
  return (
    <Page>
      <Header title={t.arenaTitle} onBack={onBack} />
      <Pick value={a} set={setA} label="1" />
      <Text style={{ textAlign: 'center', fontWeight: '900', color: C.red, fontSize: 18 }}>VS</Text>
      <Pick value={b} set={setB} label="2" />
      <View style={[T.card, { gap: 8 }]}>
        <Text style={T.h3}>{t.speed}</Text>
        <View style={{ flexDirection: 'row', gap: 8 }}>
          {[0.5, 1, 2, 4].map((s) => <Chip key={s} label={`${s}×`} active={speed === s} onPress={() => setSpeed(s)} />)}
        </View>
      </View>
      <Button title={t.start} onPress={() => onStart({ mode: 'arena', agentA: a, agentB: b, humanSide: 0, hints: false, speed })} />
      <Text style={T.small}>{byId(a).blurb[lang]} · {byId(b).blurb[lang]}</Text>
    </Page>
  );
}

// ------------------------------------------------------------------ the game
export function Game({ t, lang, config, profile, onFinish, onExit }: { t: Strings; lang: Lang; config: GameConfig; profile: Profile; onFinish: (score: number | null, kazan: [number, number]) => void; onExit: () => void }) {
  const [state, setState] = useState<State>(initialState());
  const [history, setHistory] = useState<State[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [flash, setFlash] = useState<number | null>(null);
  const [hint, setHint] = useState<{ text: string; move: number; verified: boolean } | null>(null);
  const [busy, setBusy] = useState(false);
  const [paused, setPaused] = useState(false);
  const [resigned, setResigned] = useState<number | null>(null);
  const alive = useRef(true);
  useEffect(() => () => void (alive.current = false), []);

  const agentFor = (side: number): AgentSpec | null => {
    if (config.mode === 'agent') return side === config.humanSide ? null : byId(config.agent);
    if (config.mode === 'arena') return byId(side === 0 ? config.agentA : config.agentB);
    return null;
  };
  const bottom: 0 | 1 = config.mode === 'agent' ? config.humanSide : config.mode === 'friend' ? (state.toMove === 1 ? 1 : 0) : 0;
  const top = (1 - bottom) as 0 | 1;
  const over = isOver(state) || resigned !== null;
  const stepMs = config.mode === 'arena' ? 70 / (config.speed ?? 1) : 70;

  const play = (h: number) => {
    const before = state;
    const [next, mr] = applyMove(before, h);
    setBusy(true);
    setSelected(null);
    setHint(null);
    let k = 0;
    const step = () => {
      if (!alive.current) return;
      if (k < mr.path.length) {
        setFlash(mr.path[k++]);
        setTimeout(step, stepMs);
      } else {
        setFlash(null);
        setHistory((hs) => [...hs, before]);
        setState(next);
        setBusy(false);
      }
    };
    step();
  };

  useEffect(() => {
    if (over || busy || paused) return;
    const a = agentFor(state.toMove);
    if (!a) return;
    const id = setTimeout(() => alive.current && play(agentMove(a, state)), config.mode === 'arena' ? 500 / (config.speed ?? 1) : 250);
    return () => clearTimeout(id);
  }, [state, busy, paused, over]);

  useEffect(() => {
    if (!over) return;
    const r = resigned !== null ? (resigned === 0 ? 0 : 1) : result(state);
    const id = setTimeout(() => onFinish(r, [state.kazan[0], state.kazan[1]]), 900);
    return () => clearTimeout(id);
  }, [over]);

  const tap = (h: number) => {
    if (busy || over || agentFor(state.toMove)) return;
    if (selected === h) play(h);
    else setSelected(h);
  };
  const preview = useMemo(() => (selected === null || !legalMoves(state).includes(selected) ? null : applyMove(state, selected)[1]), [selected, state]);
  const undo = () => {
    if (config.mode !== 'agent' || history.length < 2 || busy) return;
    setState(history[history.length - 2]);
    setHistory(history.slice(0, -2));
    setHint(null);
  };
  const p0 = winProbP0(state);
  const nameOf = (side: number) => {
    const a = agentFor(side);
    if (a) return `${a.name} · ${a.rating}`;
    if (config.mode === 'friend') return side === 0 ? t.player1 : t.player2;
    return profile.name;
  };

  const Bar = ({ side }: { side: 0 | 1 }) => {
    const a = agentFor(side);
    const look = a ? a.look : config.mode === 'friend' && side === 1 ? AVATARS[(profile.avatar + 3) % AVATARS.length] : AVATARS[profile.avatar];
    const active = state.toMove === side && !over;
    return (
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 6 }}>
        <Avatar size={40} {...look} />
        <View style={{ flex: 1 }}>
          <Text style={{ fontWeight: '800', fontSize: 15, color: C.text }}>{nameOf(side)}</Text>
          <Text style={{ fontSize: 12, color: active ? C.red : C.muted, fontWeight: '700' }}>
            {active ? (a ? t.thinking : selected !== null ? t.tapAgain : t.yourTurn) : `${t.kazan}: ${state.kazan[side]}`}
          </Text>
        </View>
        <View style={{ backgroundColor: active ? C.text : C.soft, borderRadius: 12, paddingHorizontal: 12, paddingVertical: 7 }}>
          <Text style={{ fontSize: 16, fontWeight: '900', color: active ? '#FFFFFF' : C.muted }}>{Math.round((side === 0 ? p0 : 1 - p0) * 100)}%</Text>
        </View>
      </View>
    );
  };

  return (
    <Page scroll={false}>
      <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between', paddingHorizontal: 6 }}>
        <Pressable accessibilityRole="button" accessibilityLabel="close" onPress={onExit} style={{ width: 40, height: 40, borderRadius: 12, backgroundColor: C.soft, alignItems: 'center', justifyContent: 'center' }}>
          <Icon name="close" size={18} />
        </Pressable>
        <Text style={{ fontWeight: '800', color: C.muted }}>{config.mode === 'arena' ? t.arenaTitle : config.mode === 'friend' ? t.samePhone : t.vsAgent}</Text>
        <View style={{ width: 40 }} />
      </View>
      <Bar side={top} />
      <Board state={state} bottom={bottom} selected={selected} flash={flash} hintHole={hint?.move ?? null} onHole={tap} kazanLabels={[t.kazan.toUpperCase(), t.kazan.toUpperCase()]} />
      <Bar side={bottom} />
      {preview && !over && (
        <Text style={{ textAlign: 'center', color: C.red, fontWeight: '800' }}>
          {preview.captured ? `+${preview.captured} · ` : preview.tuzMade !== -1 ? 'ТУЗ · ' : ''}{t.tapAgain}
        </Text>
      )}
      {hint && (
        <View style={[T.card, { flexDirection: 'row', gap: 10, padding: 12 }]}>
          <View style={{ width: 32, height: 32, borderRadius: 16, backgroundColor: C.goldSoft, alignItems: 'center', justifyContent: 'center' }}><Icon name="bulb" size={18} color={C.red} /></View>
          <View style={{ flex: 1 }}>
            <Text style={{ color: C.text, fontSize: 14, lineHeight: 19 }}>{hint.text}</Text>
            {hint.verified && <Text style={{ color: C.green, fontWeight: '800', fontSize: 11, marginTop: 2 }}>✓ {t.verified}</Text>}
          </View>
        </View>
      )}
      <View style={{ flexDirection: 'row', gap: 6 }}>
        {config.mode === 'arena' ? (
          <>
            <IconButton icon={paused ? 'play' : 'pause'} label={paused ? t.resume : t.pause} onPress={() => setPaused(!paused)} />
            <IconButton icon="close" label={t.home} onPress={onExit} />
          </>
        ) : (
          <>
            {(config.mode !== 'agent' || config.hints) && <IconButton icon="bulb" label={t.hint} disabled={busy || over || !!agentFor(state.toMove)} onPress={() => setHint(bestHint(state, lang, 4))} />}
            {config.mode === 'agent' && <IconButton icon="undo" label={t.undo} disabled={history.length < 2 || busy} onPress={undo} />}
            <IconButton icon="flag" label={t.resign} disabled={over} onPress={() => setResigned(config.mode === 'agent' ? config.humanSide : state.toMove)} />
          </>
        )}
      </View>
    </Page>
  );
}

// ------------------------------------------------------------------ result
export function Result({ t, o, onAgain, onHome }: { t: Strings; o: Outcome; onAgain: () => void; onHome: () => void }) {
  const title = o.me === 1 ? t.win : o.me === 0 ? t.loss : o.me === 0.5 ? t.draw : t.draw;
  return (
    <Page>
      <View style={{ alignItems: 'center', gap: 10, marginTop: 10 }}>
        <View style={{ width: 280, height: 280, alignItems: 'center', justifyContent: 'center' }}>
          <View style={{ position: 'absolute' }}><Sun size={280} color={o.me === 1 ? 'rgba(224,168,60,0.35)' : 'rgba(124,108,96,0.18)'} /></View>
          <View style={{ width: 140, height: 140, borderRadius: 70, backgroundColor: o.me === 1 ? C.gold : C.soft, alignItems: 'center', justifyContent: 'center' }}>
            <Tunduk size={96} color={o.me === 1 ? C.red : C.muted} />
          </View>
        </View>
        <Text style={[T.h1, { fontSize: 40, color: o.me === 1 ? C.red : C.text }]}>{title}</Text>
        <Text style={[T.p, { fontSize: 18 }]}>{o.kazan[0]} : {o.kazan[1]}</Text>
      </View>
      {o.config.mode === 'agent' && (
        <View style={{ flexDirection: 'row', gap: 10 }}>
          <View style={[T.card, { flex: 1, alignItems: 'center' }]}>
            <Text style={{ fontSize: 24, fontWeight: '900', color: o.ratingDelta >= 0 ? C.green : C.red }}>{o.ratingDelta >= 0 ? '+' : ''}{o.ratingDelta}</Text>
            <Text style={T.small}>{t.ratingChange}</Text>
          </View>
          <View style={[T.card, { flex: 1, alignItems: 'center' }]}>
            <Text style={{ fontSize: 24, fontWeight: '900', color: C.text }}>{byId(o.config.agent).name}</Text>
            <Text style={T.small}>{byId(o.config.agent).rating}</Text>
          </View>
        </View>
      )}
      {o.unlocked && (
        <View style={[T.card, { backgroundColor: C.goldSoft, borderColor: C.gold, flexDirection: 'row', gap: 12, alignItems: 'center' }]}>
          <Tunduk size={40} />
          <View style={{ flex: 1 }}><Text style={T.h3}>{t.newBoard}</Text><Text style={T.small}>{o.unlocked}</Text></View>
        </View>
      )}
      <Button title={t.again} onPress={onAgain} />
      <Button kind="soft" title={t.home} onPress={onHome} />
    </Page>
  );
}

// ------------------------------------------------------------------ puzzles tab
type PuzzleData = { id: number; state: { holes: number[]; kazan: number[]; tuz: number[]; to_move: number; ply: number }; goal: string; solution: number[] };

export function Puzzles({ t, profile, onSolved }: { t: Strings; profile: Profile; onSolved: (id: number) => void }) {
  const all = puzzles as PuzzleData[];
  const [topic, setTopic] = useState<'all' | 'tuz' | 'capture'>('all');
  const list = all.filter((p) => topic === 'all' || p.goal.startsWith(topic));
  const [i, setI] = useState(0);
  const p = list[i % list.length];
  const start: State = { holes: p.state.holes, kazan: [p.state.kazan[0], p.state.kazan[1]], tuz: [p.state.tuz[0], p.state.tuz[1]], toMove: p.state.to_move, ply: p.state.ply };
  const [selected, setSelected] = useState<number | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const goal = p.goal === 'tuz' ? t.goalTuz : t.goalCapture(Number(p.goal.split(':')[1]));
  const go = (d: number) => { setI((i + d + list.length) % list.length); setMsg(null); setSelected(null); };
  const tap = (h: number) => {
    if (selected !== h) return setSelected(h);
    if (h === p.solution[0]) { setMsg(t.solved); onSolved(p.id); } else setMsg(t.wrong);
    setSelected(null);
  };
  return (
    <Page scroll={false}>
      <View style={{ paddingHorizontal: 10, gap: 10 }}>
        <Header title={t.puzzles} right={<Text style={{ fontWeight: '900', color: C.red }}>{profile.puzzles.length}/{all.length}</Text>} />
        <View style={{ flexDirection: 'row', gap: 8 }}>
          <Chip label={t.topicAll} active={topic === 'all'} onPress={() => { setTopic('all'); setI(0); setMsg(null); }} />
          <Chip label="Туз" active={topic === 'tuz'} onPress={() => { setTopic('tuz'); setI(0); setMsg(null); }} />
          <Chip label="16+" active={topic === 'capture'} onPress={() => { setTopic('capture'); setI(0); setMsg(null); }} />
        </View>
        <View style={{ backgroundColor: C.red, borderRadius: 18, padding: 12 }}>
          <Text style={{ color: '#FFFFFF', fontSize: 17, fontWeight: '900' }}>{goal} · {t.inMoves(p.solution.length)}</Text>
          <Text style={{ color: '#FFE6A8', fontSize: 12 }}>#{p.id}{profile.puzzles.includes(p.id) ? ` · ✓ ${t.solved}` : ''}</Text>
        </View>
      </View>
      <Board state={start} bottom={start.toMove as 0 | 1} selected={selected} flash={null} onHole={tap} kazanLabels={[t.kazan.toUpperCase(), t.kazan.toUpperCase()]} />
      <Text style={{ textAlign: 'center', fontSize: 16, fontWeight: '800', minHeight: 22, color: msg === t.solved ? C.green : C.red }}>{msg ?? (selected !== null ? t.tapAgain : '')}</Text>
      <View style={{ flexDirection: 'row', gap: 6 }}>
        <IconButton icon="back" label="" onPress={() => go(-1)} />
        <IconButton icon="bulb" label={t.showSolution} onPress={() => setMsg(p.solution.map((h) => h + 1).join(' → '))} />
        <IconButton icon="next" label={t.nextPuzzle} onPress={() => go(1)} />
      </View>
    </Page>
  );
}

// ------------------------------------------------------------------ rating tab (honest: you + agents)
export function Rating({ t, profile }: { t: Strings; profile: Profile }) {
  const rows = [...LADDER.map((a) => ({ name: a.name, rating: a.rating, look: a.look, me: false })), { name: profile.name, rating: profile.rating, look: AVATARS[profile.avatar], me: true }].sort((a, b) => b.rating - a.rating);
  const hist = profile.history.slice(-20);
  const max = Math.max(...hist, profile.rating, 1), min = Math.min(...hist, profile.rating, max - 1);
  return (
    <Page>
      <Header title={t.leaderboard} />
      <Text style={T.p}>{t.leaderboardSub}</Text>
      {hist.length > 1 && (
        <View style={[T.card, { flexDirection: 'row', alignItems: 'flex-end', gap: 4, height: 90 }]}>
          {hist.map((r, i) => <View key={i} style={{ flex: 1, height: 10 + ((r - min) / (max - min || 1)) * 60, backgroundColor: i === hist.length - 1 ? C.red : C.line, borderRadius: 4 }} />)}
        </View>
      )}
      {rows.map((r, i) => (
        <View key={r.name + i} style={[T.card, { flexDirection: 'row', alignItems: 'center', gap: 12, padding: 10, borderColor: r.me ? C.gold : C.line, borderWidth: r.me ? 2 : 1, backgroundColor: r.me ? C.goldSoft : C.card }]}>
          <Text style={{ width: 22, fontWeight: '900', color: i === 0 ? C.gold : C.muted }}>{i + 1}</Text>
          <Avatar size={38} {...r.look} />
          <Text style={[T.h3, { flex: 1 }]}>{r.name}</Text>
          <Text style={{ fontWeight: '900', color: C.text }}>{r.rating}</Text>
        </View>
      ))}
    </Page>
  );
}

// ------------------------------------------------------------------ me tab
export function Me({ t, lang, profile, setLang, setProfile }: { t: Strings; lang: Lang; profile: Profile; setLang: (l: Lang) => void; setProfile: (p: Profile) => void }) {
  const boards = [
    { name: t.boardWood, need: 0, view: <View style={{ flex: 1, backgroundColor: C.wood, borderRadius: 10 }} /> },
    { name: t.boardShyrdak, need: 3, view: <View style={{ flex: 1, backgroundColor: C.redDark, borderRadius: 10, alignItems: 'center', justifyContent: 'center' }}><Tunduk size={34} color={C.gold} /></View> },
    { name: t.boardSun, need: 10, view: <View style={{ flex: 1, backgroundColor: C.gold, borderRadius: 10, alignItems: 'center', justifyContent: 'center', overflow: 'hidden' }}><Sun size={90} color="rgba(181,57,47,0.5)" /></View> },
  ];
  const storiesOpen = Math.min(STORIES[lang].length, 1 + Math.floor(profile.games / 2));
  return (
    <Page>
      <View style={{ backgroundColor: C.red, borderRadius: 24, padding: 18, flexDirection: 'row', alignItems: 'center', gap: 14, overflow: 'hidden' }}>
        <View style={{ position: 'absolute', right: -60, top: -60 }}><Sun size={200} color="rgba(255,214,120,0.35)" /></View>
        <Avatar size={72} {...AVATARS[profile.avatar]} />
        <View><Text style={{ color: '#FFFFFF', fontSize: 22, fontWeight: '900' }}>{profile.name}</Text><Text style={{ color: '#FFE6A8', fontWeight: '700' }}>{t.rating}: {profile.rating}</Text></View>
      </View>
      <View style={{ flexDirection: 'row', gap: 8 }}>
        {[[t.games, profile.games], [t.wins, profile.wins], [t.puzzles, profile.puzzles.length]].map(([k, v]) => (
          <View key={String(k)} style={[T.card, { flex: 1, alignItems: 'center', padding: 12 }]}>
            <Text style={{ fontSize: 22, fontWeight: '900', color: C.text }}>{v}</Text>
            <Text style={T.small}>{k}</Text>
          </View>
        ))}
      </View>
      <Text style={T.h2}>{t.boards}</Text>
      <View style={{ flexDirection: 'row', gap: 10 }}>
        {boards.map((b) => {
          const open = profile.wins >= b.need;
          return (
            <View key={b.name} style={{ flex: 1, gap: 6 }}>
              <View style={{ height: 84, opacity: open ? 1 : 0.35 }}>{b.view}</View>
              <Text style={{ fontSize: 12, fontWeight: '800', color: C.text }}>{b.name}</Text>
              {!open && <Text style={T.small}>{t.unlockAfter(b.need)}</Text>}
            </View>
          );
        })}
      </View>
      <Text style={T.h2}>{t.stories} · {storiesOpen}/{STORIES[lang].length}</Text>
      {STORIES[lang].map((s, i) => (
        <View key={s.title} style={[T.card, { opacity: i < storiesOpen ? 1 : 0.45, flexDirection: 'row', gap: 12 }]}>
          <Icon name={i < storiesOpen ? 'book' : 'lock'} color={C.red} />
          <View style={{ flex: 1 }}><Text style={T.h3}>{s.title}</Text>{i < storiesOpen && <Text style={T.p}>{s.text}</Text>}</View>
        </View>
      ))}
      <Text style={T.h2}>{t.settings}</Text>
      <View style={[T.card, { gap: 12 }]}>
        <View style={{ flexDirection: 'row', gap: 8 }}>
          {(['ky', 'ru', 'en'] as Lang[]).map((l) => <Button key={l} style={{ flex: 1 }} kind={l === lang ? 'primary' : 'soft'} title={l.toUpperCase()} onPress={() => setLang(l)} />)}
        </View>
        <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
          <Text style={T.h3}>{t.breakReminder}</Text>
          <Switch value={profile.breaks} onValueChange={(v) => setProfile({ ...profile, breaks: v })} trackColor={{ true: C.red, false: C.line }} />
        </View>
      </View>
      <View style={[T.card, { flexDirection: 'row', gap: 12, alignItems: 'center', opacity: 0.7 }]}>
        <Icon name="book" color={C.muted} />
        <View style={{ flex: 1 }}><Text style={T.h3}>{t.teacher}</Text><Text style={T.small}>{t.teacherSub}</Text></View>
      </View>
    </Page>
  );
}
