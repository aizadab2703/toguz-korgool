import React, { useEffect, useMemo, useRef, useState } from 'react';
import { Pressable, ScrollView, Switch, Text, TextInput, View } from 'react-native';
import { applyMove, initialState, isOver, legalMoves, N, result, State } from './engine/rules';
import { agentMove, AgentSpec, bestHint, LADDER, Lang, winProbP0 } from './engine/ai';
import { STRINGS, Strings } from './i18n';
import { Avatar, Board, Button, C, s, Tunduk } from './ui';
import puzzles from './data/puzzles.json';

export type Profile = { name: string; avatar: number; rating: number; games: number; wins: number; puzzles: number[]; level: 'new' | 'some' | 'yes' };
export type GameConfig = { mode: 'agent' | 'friend' | 'arena'; agent?: string; agentA?: string; agentB?: string; humanSide: 0 | 1; hints: boolean };

export const AVATARS = [
  { skin: '#E9B98C', hat: '#FFFFFF', ring: C.red },
  { skin: '#D9A57A', hat: '#3A2A20', ring: C.gold },
  { skin: '#F2C49B', hat: '#B5392F', ring: C.gold },
  { skin: '#C98F62', hat: '#FFFFFF', ring: '#5E9E6E' },
  { skin: '#B9784C', hat: '#3A2A20', ring: C.red },
  { skin: '#E0B08A', hat: '#FFFFFF', ring: '#1F7FA0' },
];

const Screen = ({ children, scroll = true }: { children: React.ReactNode; scroll?: boolean }) =>
  scroll ? (
    <ScrollView style={{ flex: 1, backgroundColor: C.bg }} contentContainerStyle={{ padding: 18, paddingTop: 56, gap: 14 }}>{children}</ScrollView>
  ) : (
    <View style={{ flex: 1, backgroundColor: C.bg, paddingTop: 48, paddingHorizontal: 8, paddingBottom: 18, gap: 8 }}>{children}</View>
  );

const Back = ({ onPress, title }: { onPress: () => void; title: string }) => (
  <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
    <Pressable accessibilityRole="button" accessibilityLabel="back" onPress={onPress} style={{ width: 44, height: 44, borderRadius: 14, backgroundColor: C.soft, alignItems: 'center', justifyContent: 'center' }}>
      <Text style={{ fontSize: 20, fontWeight: '900', color: C.text }}>‹</Text>
    </Pressable>
    <Text style={s.h2}>{title}</Text>
  </View>
);

// ------------------------------------------------------------------ onboarding: language → experience → name & avatar
export function Onboarding({ onDone }: { onDone: (lang: Lang, p: Profile) => void }) {
  const [step, setStep] = useState(0);
  const [lang, setLang] = useState<Lang>('ky');
  const [level, setLevel] = useState<Profile['level']>('new');
  const [name, setName] = useState('');
  const [avatar, setAvatar] = useState(0);
  const t = STRINGS[lang];
  return (
    <Screen>
      <View style={{ alignItems: 'center', marginTop: 20, gap: 14 }}>
        <View style={{ width: 150, height: 150, borderRadius: 75, backgroundColor: C.gold, alignItems: 'center', justifyContent: 'center' }}>
          <Tunduk size={100} />
        </View>
        <Text style={[s.h1, { fontSize: 34 }]}>{t.appName}</Text>
        <Text style={[s.p, { textAlign: 'center' }]}>{t.tagline}</Text>
      </View>
      <View style={[s.card, { gap: 12 }]}>
        {step === 0 && (
          <>
            <Text style={s.h2}>{t.chooseLang}</Text>
            {(['ky', 'ru', 'en'] as Lang[]).map((l) => (
              <Button key={l} kind={l === lang ? 'primary' : 'soft'} title={{ ky: 'Кыргызча', ru: 'Русский', en: 'English' }[l]} onPress={() => setLang(l)} />
            ))}
          </>
        )}
        {step === 1 && (
          <>
            <Text style={s.h2}>{t.doYouPlay}</Text>
            {([['new', t.playNo], ['some', t.playLittle], ['yes', t.playYes]] as const).map(([k, label]) => (
              <Button key={k} kind={k === level ? 'primary' : 'soft'} title={label} onPress={() => setLevel(k)} />
            ))}
          </>
        )}
        {step === 2 && (
          <>
            <Text style={s.h2}>{t.yourName}</Text>
            <TextInput accessibilityLabel={t.yourName} value={name} onChangeText={setName} placeholder="Айбек" style={{ minHeight: 50, borderRadius: 14, backgroundColor: C.soft, paddingHorizontal: 14, fontSize: 17, color: C.text }} />
            <Text style={s.h2}>{t.chooseAvatar}</Text>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 10 }}>
              {AVATARS.map((a, i) => (
                <Pressable key={i} accessibilityRole="button" onPress={() => setAvatar(i)} style={{ borderRadius: 40, borderWidth: 3, borderColor: i === avatar ? C.red : 'transparent' }}>
                  <Avatar size={60} {...a} />
                </Pressable>
              ))}
            </View>
          </>
        )}
      </View>
      <Button
        title={step < 2 ? t.next : t.start}
        onPress={() =>
          step < 2
            ? setStep(step + 1)
            : onDone(lang, { name: name.trim() || 'Оюнчу', avatar, level, rating: level === 'new' ? 800 : level === 'some' ? 1000 : 1200, games: 0, wins: 0, puzzles: [] })
        }
      />
    </Screen>
  );
}

// ------------------------------------------------------------------ home
export function Home({ t, profile, go }: { t: Strings; profile: Profile; go: (screen: 'new' | 'puzzles' | 'profile') => void }) {
  const a = AVATARS[profile.avatar];
  const tiles: [string, string, () => void, string][] = [
    [t.newGame, t.vsAgentSub, () => go('new'), C.red],
    [t.puzzles, t.puzzlesSub, () => go('puzzles'), C.gold],
    [t.profile, `${t.rating} ${profile.rating}`, () => go('profile'), C.soft],
  ];
  return (
    <Screen>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
        <Avatar size={52} {...a} />
        <View style={{ flex: 1 }}>
          <Text style={s.h2}>{profile.name}</Text>
          <Text style={s.p}>{t.rating}: {profile.rating}</Text>
        </View>
        <Tunduk size={34} />
      </View>
      <Pressable accessibilityRole="button" onPress={() => go('new')} style={{ backgroundColor: C.red, borderRadius: 26, padding: 22, gap: 6 }}>
        <Text style={{ color: '#FFE6A8', fontWeight: '800', letterSpacing: 1 }}>{t.appName.toUpperCase()}</Text>
        <Text style={{ color: '#FFFFFF', fontSize: 32, fontWeight: '900' }}>{t.play}</Text>
        <Text style={{ color: '#FFFFFF' }}>{t.vsAgent} · {t.vsFriend} · {t.arena}</Text>
      </Pressable>
      {tiles.slice(1).map(([title, sub, onPress, bg]) => (
        <Pressable key={title} accessibilityRole="button" onPress={onPress} style={[s.card, { backgroundColor: bg === C.gold ? '#FBEFD9' : C.card }]}>
          <Text style={s.h2}>{title}</Text>
          <Text style={s.p}>{sub}</Text>
        </Pressable>
      ))}
      <View style={s.card}>
        <Text style={s.h2}>{t.culture}</Text>
        <Text style={s.p}>{t.cultureText}</Text>
      </View>
    </Screen>
  );
}

// ------------------------------------------------------------------ choose opponent
export function NewGame({ t, lang, onStart, onBack }: { t: Strings; lang: Lang; onStart: (c: GameConfig) => void; onBack: () => void }) {
  const [mode, setMode] = useState<GameConfig['mode']>('agent');
  const [agent, setAgent] = useState('apa');
  const [agentB, setAgentB] = useState('akyn');
  const [side, setSide] = useState<0 | 1>(0);
  const [hints, setHints] = useState(true);
  const modes: [GameConfig['mode'] | 'online', string, string][] = [
    ['agent', t.vsAgent, t.vsAgentSub],
    ['friend', t.vsFriend, t.vsFriendSub],
    ['arena', t.arena, t.arenaSub],
    ['online', t.online, t.onlineSub],
  ];
  const AgentList = ({ value, set }: { value: string; set: (id: string) => void }) => (
    <View style={{ gap: 8 }}>
      {LADDER.map((a) => (
        <Pressable key={a.id} accessibilityRole="button" onPress={() => set(a.id)} style={[s.card, { flexDirection: 'row', alignItems: 'center', gap: 12, padding: 10, borderColor: value === a.id ? C.red : C.line, borderWidth: value === a.id ? 2 : 1 }]}>
          <Avatar size={46} {...a.look} />
          <View style={{ flex: 1 }}>
            <Text style={{ fontSize: 16, fontWeight: '900', color: C.text }}>{a.name}</Text>
            <Text style={s.p}>{a.blurb[lang]}</Text>
          </View>
          <Text style={{ fontWeight: '900', color: C.red }}>{a.rating}</Text>
        </Pressable>
      ))}
    </View>
  );
  return (
    <Screen>
      <Back onPress={onBack} title={t.chooseOpponent} />
      {modes.map(([m, title, sub]) => (
        <Pressable key={m} accessibilityRole="button" disabled={m === 'online'} onPress={() => m !== 'online' && setMode(m)} style={[s.card, { opacity: m === 'online' ? 0.5 : 1, borderColor: mode === m ? C.red : C.line, borderWidth: mode === m ? 2 : 1 }]}>
          <Text style={{ fontSize: 17, fontWeight: '900', color: C.text }}>{title}</Text>
          <Text style={s.p}>{sub}</Text>
        </Pressable>
      ))}
      {mode === 'agent' && (
        <>
          <AgentList value={agent} set={setAgent} />
          <View style={[s.card, { gap: 10 }]}>
            <Text style={s.h2}>{t.side}</Text>
            <View style={{ flexDirection: 'row', gap: 8 }}>
              <Button style={{ flex: 1 }} kind={side === 0 ? 'primary' : 'soft'} title={t.you} onPress={() => setSide(0)} />
              <Button style={{ flex: 1 }} kind={side === 1 ? 'primary' : 'soft'} title={t.agent} onPress={() => setSide(1)} />
            </View>
            <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
              <Text style={{ fontSize: 16, fontWeight: '700', color: C.text }}>{t.hintsOn}</Text>
              <Switch value={hints} onValueChange={setHints} />
            </View>
          </View>
        </>
      )}
      {mode === 'arena' && (
        <>
          <Text style={s.h2}>A</Text>
          <AgentList value={agent} set={setAgent} />
          <Text style={s.h2}>B</Text>
          <AgentList value={agentB} set={setAgentB} />
        </>
      )}
      <Button title={t.start} onPress={() => onStart({ mode, agent, agentA: agent, agentB, humanSide: side, hints })} />
    </Screen>
  );
}

// ------------------------------------------------------------------ the game
const byId = (id?: string) => LADDER.find((a) => a.id === id) as AgentSpec;

export function Game({ t, lang, config, profile, onExit }: { t: Strings; lang: Lang; config: GameConfig; profile: Profile; onExit: (score: number | null) => void }) {
  const [state, setState] = useState<State>(initialState());
  const [history, setHistory] = useState<State[]>([]);
  const [selected, setSelected] = useState<number | null>(null);
  const [flash, setFlash] = useState<number | null>(null);
  const [hint, setHint] = useState<string | null>(null);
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
  const over = isOver(state) || resigned !== null;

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
        setTimeout(step, 70);
      } else {
        setFlash(null);
        setHistory((hs) => [...hs, before]);
        setState(next);
        setBusy(false);
      }
    };
    step();
  };

  // agents move by themselves
  useEffect(() => {
    if (over || busy || paused) return;
    const a = agentFor(state.toMove);
    if (!a) return;
    const id = setTimeout(() => alive.current && play(agentMove(a, state)), config.mode === 'arena' ? 450 : 250);
    return () => clearTimeout(id);
  }, [state, busy, paused, over]);

  const tap = (h: number) => {
    if (busy || over || agentFor(state.toMove)) return;
    if (selected === h) play(h);
    else setSelected(h);
  };

  const preview = useMemo(() => {
    if (selected === null || !legalMoves(state).includes(selected)) return null;
    const [, mr] = applyMove(state, selected);
    return mr;
  }, [selected, state]);

  const undo = () => {
    if (config.mode !== 'agent' || history.length < 2 || busy) return;
    setState(history[history.length - 2]);
    setHistory(history.slice(0, -2));
  };

  const finalScore = (): number | null => {
    if (resigned !== null) return resigned === 0 ? 0 : 1;
    const r = result(state);
    return r;
  };
  const p0 = winProbP0(state);
  const topSide = (1 - bottom) as 0 | 1;
  const nameOf = (side: number) => {
    const a = agentFor(side);
    if (a) return a.name;
    if (config.mode === 'friend') return side === 0 ? t.player1 : t.player2;
    return profile.name;
  };
  const r = finalScore();
  const meWon = r === null ? null : config.mode === 'agent' ? (r === 0.5 ? 0.5 : (r === 1) === (config.humanSide === 0) ? 1 : 0) : r;

  const Bar = ({ side }: { side: 0 | 1 }) => {
    const a = agentFor(side);
    const look = a ? a.look : AVATARS[profile.avatar];
    return (
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 10, paddingHorizontal: 6 }}>
        <Avatar size={40} {...look} />
        <View style={{ flex: 1 }}>
          <Text style={{ fontWeight: '800', fontSize: 15, color: C.text }}>{nameOf(side)}{a ? ` · ${a.rating}` : ''}</Text>
          <Text style={{ fontSize: 12, color: state.toMove === side ? C.red : C.muted, fontWeight: '700' }}>
            {state.toMove === side && !over ? (a ? t.thinking : selected !== null ? t.tapAgain : t.yourTurn) : `${t.kazan}: ${state.kazan[side]}`}
          </Text>
        </View>
        <Text style={{ fontSize: 18, fontWeight: '900', color: C.text }}>{Math.round((side === 0 ? p0 : 1 - p0) * 100)}%</Text>
      </View>
    );
  };

  return (
    <Screen scroll={false}>
      <Bar side={topSide} />
      <Board state={state} bottom={bottom} selected={selected} flash={flash} onHole={tap} />
      <Bar side={bottom} />
      {preview && !over && (
        <Text style={{ textAlign: 'center', color: C.muted, fontWeight: '700' }}>
          {preview.captured ? `+${preview.captured}` : preview.tuzMade !== -1 ? 'ТУЗ' : ''} → {t.tapAgain}
        </Text>
      )}
      {hint && <View style={[s.card, { padding: 12 }]}><Text style={{ color: C.text, fontSize: 15 }}>{hint}</Text></View>}
      {over ? (
        <View style={[s.card, { alignItems: 'center', gap: 10 }]}>
          <Text style={[s.h1, { color: meWon === 1 ? C.red : C.text }]}>{meWon === 1 ? t.win : meWon === 0 ? t.loss : t.draw}</Text>
          <Text style={s.p}>{state.kazan[0]} : {state.kazan[1]}</Text>
          <View style={{ flexDirection: 'row', gap: 8 }}>
            <Button style={{ flex: 1 }} title={t.again} onPress={() => onExit(config.mode === 'agent' ? meWon : null)} />
          </View>
        </View>
      ) : (
        <View style={{ flexDirection: 'row', gap: 6 }}>
          {config.mode === 'arena' ? (
            <Button style={{ flex: 1 }} kind="gold" title={paused ? t.resume : t.pause} onPress={() => setPaused(!paused)} />
          ) : (
            <>
              {(config.mode !== 'agent' || config.hints) && (
                <Button style={{ flex: 1 }} kind="gold" title={t.hint} disabled={busy || !!agentFor(state.toMove)} onPress={() => setHint(bestHint(state, lang, 4).text)} />
              )}
              {config.mode === 'agent' && <Button style={{ flex: 1 }} kind="soft" title={t.undo} onPress={undo} />}
              <Button style={{ flex: 1 }} kind="soft" title={t.resign} onPress={() => setResigned(config.mode === 'agent' ? config.humanSide : state.toMove)} />
            </>
          )}
          <Button kind="soft" title="✕" onPress={() => onExit(null)} />
        </View>
      )}
    </Screen>
  );
}

// ------------------------------------------------------------------ puzzles
type PuzzleData = { id: number; state: { holes: number[]; kazan: number[]; tuz: number[]; to_move: number; ply: number }; goal: string; solution: number[] };

export function Puzzles({ t, profile, onSolved, onBack }: { t: Strings; profile: Profile; onSolved: (id: number) => void; onBack: () => void }) {
  const list = puzzles as PuzzleData[];
  const [i, setI] = useState(0);
  const p = list[i];
  const start: State = { holes: p.state.holes, kazan: [p.state.kazan[0], p.state.kazan[1]], tuz: [p.state.tuz[0], p.state.tuz[1]], toMove: p.state.to_move, ply: p.state.ply };
  const [selected, setSelected] = useState<number | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const goal = p.goal === 'tuz' ? t.goalTuz : t.goalCapture(Number(p.goal.split(':')[1]));
  const tap = (h: number) => {
    if (selected !== h) return setSelected(h);
    if (h === p.solution[0]) {
      setMsg(t.solved);
      onSolved(p.id);
    } else setMsg(t.wrong);
    setSelected(null);
  };
  return (
    <Screen scroll={false}>
      <View style={{ paddingHorizontal: 10 }}>
        <Back onPress={onBack} title={`${t.puzzles} ${i + 1}/${list.length}`} />
      </View>
      <View style={[s.card, { backgroundColor: C.red, borderColor: C.red }]}>
        <Text style={{ color: '#FFFFFF', fontSize: 18, fontWeight: '900' }}>{goal} · {t.inMoves(p.solution.length)}</Text>
        <Text style={{ color: '#FFE6A8' }}>{profile.puzzles.includes(p.id) ? '✓ ' + t.solved : ''}</Text>
      </View>
      <Board state={start} bottom={start.toMove as 0 | 1} selected={selected} flash={null} onHole={tap} />
      {msg && <Text style={{ textAlign: 'center', fontSize: 17, fontWeight: '800', color: msg === t.solved ? '#3A8A55' : C.red }}>{msg}</Text>}
      <View style={{ flexDirection: 'row', gap: 8 }}>
        <Button style={{ flex: 1 }} kind="soft" title="‹" onPress={() => { setI((i + list.length - 1) % list.length); setMsg(null); }} />
        <Button style={{ flex: 1 }} kind="gold" title={t.hint} onPress={() => setMsg(`${p.solution.map((h) => h + 1).join(' → ')}`)} />
        <Button style={{ flex: 1 }} kind="soft" title="›" onPress={() => { setI((i + 1) % list.length); setMsg(null); }} />
      </View>
    </Screen>
  );
}

// ------------------------------------------------------------------ profile & settings
export function ProfileScreen({ t, lang, profile, setLang, onBack }: { t: Strings; lang: Lang; profile: Profile; setLang: (l: Lang) => void; onBack: () => void }) {
  return (
    <Screen>
      <Back onPress={onBack} title={t.profile} />
      <View style={{ alignItems: 'center', gap: 8 }}>
        <Avatar size={90} {...AVATARS[profile.avatar]} />
        <Text style={s.h1}>{profile.name}</Text>
      </View>
      <View style={{ flexDirection: 'row', gap: 8 }}>
        {[[t.rating, profile.rating], [t.games, profile.games], [t.wins, profile.wins], [t.puzzles, profile.puzzles.length]].map(([k, v]) => (
          <View key={String(k)} style={[s.card, { flex: 1, alignItems: 'center', padding: 10 }]}>
            <Text style={{ fontSize: 20, fontWeight: '900', color: C.text }}>{v}</Text>
            <Text style={{ fontSize: 11, color: C.muted }}>{k}</Text>
          </View>
        ))}
      </View>
      <View style={[s.card, { gap: 8 }]}>
        <Text style={s.h2}>{t.language}</Text>
        <View style={{ flexDirection: 'row', gap: 8 }}>
          {(['ky', 'ru', 'en'] as Lang[]).map((l) => (
            <Button key={l} style={{ flex: 1 }} kind={l === lang ? 'primary' : 'soft'} title={l.toUpperCase()} onPress={() => setLang(l)} />
          ))}
        </View>
      </View>
      <View style={s.card}>
        <Text style={s.h2}>{t.culture}</Text>
        <Text style={s.p}>{t.cultureText}</Text>
      </View>
    </Screen>
  );
}
