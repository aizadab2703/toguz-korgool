import React, { useEffect, useRef, useState } from 'react';
import { StatusBar } from 'expo-status-bar';
import { Pressable, Text, View } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import type { Lang } from './src/engine/ai';
import { STRINGS } from './src/i18n';
import { Agents, Arena, byId, Friend, Game, GameConfig, Home, Me, Onboarding, Outcome, Profile, Puzzles, Rating, Result, TabBar } from './src/screens';
import { C } from './src/ui';

type Tab = 'home' | 'puzzles' | 'rating' | 'me';
type Route =
  | { name: 'tab'; tab: Tab }
  | { name: 'agents' }
  | { name: 'friend' }
  | { name: 'arena' }
  | { name: 'game'; config: GameConfig; id: number }
  | { name: 'result'; outcome: Outcome };

const KEY = 'toguz.v2';
const BREAK_MS = 40 * 60 * 1000;

export default function App() {
  const [loaded, setLoaded] = useState(false);
  const [lang, setLang] = useState<Lang>('ky');
  const [profile, setProfile] = useState<Profile | null>(null);
  const [route, setRoute] = useState<Route>({ name: 'tab', tab: 'home' });
  const [showBreak, setShowBreak] = useState(false);
  const started = useRef(Date.now());

  useEffect(() => {
    AsyncStorage.getItem(KEY)
      .then((raw) => {
        if (raw) {
          const d = JSON.parse(raw);
          setLang(d.lang);
          setProfile(d.profile);
        }
      })
      .finally(() => setLoaded(true));
  }, []);
  useEffect(() => {
    if (profile) AsyncStorage.setItem(KEY, JSON.stringify({ lang, profile })).catch(() => {});
  }, [lang, profile]);
  // healthy play: a gentle break reminder after 40 minutes in the app
  useEffect(() => {
    const id = setInterval(() => {
      if (profile?.breaks && Date.now() - started.current > BREAK_MS) setShowBreak(true);
    }, 60000);
    return () => clearInterval(id);
  }, [profile?.breaks]);

  if (!loaded) return <View style={{ flex: 1, backgroundColor: C.bg }} />;
  const t = STRINGS[lang];
  if (!profile) return <Onboarding STR={STRINGS} onDone={(l, p) => { setLang(l); setProfile(p); }} />;

  const start = (config: GameConfig) => setRoute({ name: 'game', config, id: Date.now() });
  const finish = (config: GameConfig, score: number | null, kazan: [number, number]) => {
    let me: number | null = score;
    let delta = 0;
    let unlocked: string | null = null;
    let p = profile;
    if (config.mode === 'agent' && score !== null) {
      me = score === 0.5 ? 0.5 : (score === 1) === (config.humanSide === 0) ? 1 : 0;
      const opp = byId(config.agent).rating;
      const expected = 1 / (1 + Math.pow(10, (opp - profile.rating) / 400));
      delta = Math.round(32 * (me - expected));
      const wins = profile.wins + (me === 1 ? 1 : 0);
      if (me === 1 && wins === 3) unlocked = t.boardShyrdak;
      if (me === 1 && wins === 10) unlocked = t.boardSun;
      p = { ...profile, games: profile.games + 1, wins, rating: profile.rating + delta, history: [...profile.history, profile.rating + delta].slice(-50) };
      setProfile(p);
    } else if (score !== null) {
      setProfile({ ...profile, games: profile.games + 1 });
    }
    setRoute({ name: 'result', outcome: { config, me, kazan, ratingDelta: delta, unlocked } });
  };

  let screen: React.ReactNode;
  let tab: Tab | null = null;
  switch (route.name) {
    case 'tab':
      tab = route.tab;
      screen =
        route.tab === 'home' ? (
          <Home t={t} profile={profile} onQuick={start} go={(to) => (to === 'puzzles' ? setRoute({ name: 'tab', tab: 'puzzles' }) : setRoute({ name: to } as Route))} />
        ) : route.tab === 'puzzles' ? (
          <Puzzles t={t} profile={profile} onSolved={(id) => !profile.puzzles.includes(id) && setProfile({ ...profile, puzzles: [...profile.puzzles, id] })} />
        ) : route.tab === 'rating' ? (
          <Rating t={t} profile={profile} />
        ) : (
          <Me t={t} lang={lang} profile={profile} setLang={setLang} setProfile={setProfile} />
        );
      break;
    case 'agents':
      screen = <Agents t={t} lang={lang} onBack={() => setRoute({ name: 'tab', tab: 'home' })} onStart={start} />;
      break;
    case 'friend':
      screen = <Friend t={t} onBack={() => setRoute({ name: 'tab', tab: 'home' })} onStart={start} />;
      break;
    case 'arena':
      screen = <Arena t={t} lang={lang} onBack={() => setRoute({ name: 'tab', tab: 'home' })} onStart={start} />;
      break;
    case 'game': {
      const config = route.config;
      screen = <Game key={route.id} t={t} lang={lang} config={config} profile={profile} onFinish={(s, k) => finish(config, s, k)} onExit={() => setRoute({ name: 'tab', tab: 'home' })} />;
      break;
    }
    case 'result':
      screen = <Result t={t} o={route.outcome} onAgain={() => start(route.outcome.config)} onHome={() => setRoute({ name: 'tab', tab: 'home' })} />;
      break;
  }

  return (
    <View style={{ flex: 1, backgroundColor: C.bg }}>
      <StatusBar style="dark" />
      <View style={{ flex: 1 }}>{screen}</View>
      {tab && <TabBar t={t} active={tab} go={(x) => setRoute({ name: 'tab', tab: x })} />}
      {showBreak && (
        <Pressable accessibilityRole="button" onPress={() => { setShowBreak(false); started.current = Date.now(); }} style={{ position: 'absolute', left: 16, right: 16, top: 52, backgroundColor: C.goldSoft, borderRadius: 16, padding: 14, borderWidth: 1, borderColor: C.gold }}>
          <Text style={{ color: C.text, fontWeight: '800' }}>{t.breakTime}</Text>
        </Pressable>
      )}
    </View>
  );
}
