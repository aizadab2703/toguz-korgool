import React, { useEffect, useState } from 'react';
import { StatusBar } from 'expo-status-bar';
import { View } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import type { Lang } from './src/engine/ai';
import { LADDER } from './src/engine/ai';
import { STRINGS } from './src/i18n';
import { Game, GameConfig, Home, NewGame, Onboarding, Profile, ProfileScreen, Puzzles } from './src/screens';
import { C } from './src/ui';

type Route = { name: 'onboarding' } | { name: 'home' } | { name: 'new' } | { name: 'game'; config: GameConfig; id: number } | { name: 'puzzles' } | { name: 'profile' };
const KEY = 'toguz.v1';

export default function App() {
  const [loaded, setLoaded] = useState(false);
  const [lang, setLang] = useState<Lang>('ky');
  const [profile, setProfile] = useState<Profile | null>(null);
  const [route, setRoute] = useState<Route>({ name: 'onboarding' });

  useEffect(() => {
    AsyncStorage.getItem(KEY)
      .then((raw) => {
        if (raw) {
          const d = JSON.parse(raw);
          setLang(d.lang);
          setProfile(d.profile);
          setRoute({ name: 'home' });
        }
      })
      .finally(() => setLoaded(true));
  }, []);

  useEffect(() => {
    if (profile) AsyncStorage.setItem(KEY, JSON.stringify({ lang, profile })).catch(() => {});
  }, [lang, profile]);

  if (!loaded) return <View style={{ flex: 1, backgroundColor: C.bg }} />;
  const t = STRINGS[lang];

  const finishGame = (config: GameConfig, score: number | null) => {
    if (profile && score !== null && config.mode === 'agent') {
      const opp = LADDER.find((a) => a.id === config.agent)!.rating;
      const expected = 1 / (1 + Math.pow(10, (opp - profile.rating) / 400));
      setProfile({ ...profile, games: profile.games + 1, wins: profile.wins + (score === 1 ? 1 : 0), rating: Math.round(profile.rating + 32 * (score - expected)) });
    }
    setRoute({ name: 'new' });
  };

  let screen: React.ReactNode = null;
  if (route.name === 'onboarding' || !profile) {
    screen = <Onboarding onDone={(l, p) => { setLang(l); setProfile(p); setRoute({ name: 'home' }); }} />;
  } else if (route.name === 'home') {
    screen = <Home t={t} profile={profile} go={(n) => setRoute({ name: n } as Route)} />;
  } else if (route.name === 'new') {
    screen = <NewGame t={t} lang={lang} onBack={() => setRoute({ name: 'home' })} onStart={(config) => setRoute({ name: 'game', config, id: Date.now() })} />;
  } else if (route.name === 'game') {
    const config = route.config;
    screen = <Game key={route.id} t={t} lang={lang} config={config} profile={profile} onExit={(score) => finishGame(config, score)} />;
  } else if (route.name === 'puzzles') {
    screen = <Puzzles t={t} profile={profile} onBack={() => setRoute({ name: 'home' })} onSolved={(id) => !profile.puzzles.includes(id) && setProfile({ ...profile, puzzles: [...profile.puzzles, id] })} />;
  } else {
    screen = <ProfileScreen t={t} lang={lang} profile={profile} setLang={setLang} onBack={() => setRoute({ name: 'home' })} />;
  }
  return (
    <View style={{ flex: 1, backgroundColor: C.bg }}>
      <StatusBar style="dark" />
      {screen}
    </View>
  );
}
