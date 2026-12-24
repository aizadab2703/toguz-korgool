// Evaluation, alpha-beta search, agents and verified hints — ports of the Python modules.
import { State, N, WIN, applyMove, legalMoves, isOver, result, tuzOwner } from './rules';
import { netValue, SCALE } from './net';

// ---------------------------------------------------------------- features (same order as features.py)
function threats(s: State, p: number): [number, number] {
  let best = 0;
  let tuz = 0;
  for (let h = 0; h < N; h++) {
    const i = p * N + h;
    const n = s.holes[i];
    if (n === 0 || tuzOwner(s, i) !== -1) continue;
    const last = n === 1 ? (i + 1) % 18 : (i + n - 1) % 18;
    if (Math.floor(last / N) === p) continue;
    const laps = n === 1 ? 0 : Math.floor((n - 1) / 18);
    const c = s.holes[last] + 1 + laps;
    if (c % 2 === 0) best = Math.max(best, c);
    else if (c === 3 && s.tuz[p] === -1 && last % N !== N - 1) tuz = 1;
  }
  return [best, tuz];
}

export function features(s: State): number[] {
  const p = s.toMove === 0 || s.toMove === 1 ? s.toMove : 0;
  const q = 1 - p;
  const my = s.holes.slice(p * N, p * N + N);
  const op = s.holes.slice(q * N, q * N + N);
  const sum = (a: number[]) => a.reduce((x, y) => x + y, 0);
  const cnt = (a: number[], f: (x: number) => boolean) => a.filter(f).length;
  const [mc, mt] = threats(s, p);
  const [oc, ot] = threats(s, q);
  return [
    (s.kazan[p] - s.kazan[q]) / 20,
    (WIN - s.kazan[p]) / WIN,
    (WIN - s.kazan[q]) / WIN,
    sum(my) / 81,
    sum(op) / 81,
    cnt(my, (x) => x > 0) / 9,
    cnt(op, (x) => x > 0) / 9,
    s.tuz[p] !== -1 ? 1 : 0,
    s.tuz[q] !== -1 ? 1 : 0,
    s.tuz[p] !== -1 ? (s.tuz[p] % N) / 8 : 0,
    s.tuz[q] !== -1 ? (s.tuz[q] % N) / 8 : 0,
    mc / 20,
    oc / 20,
    mt,
    ot,
    cnt(my, (x) => x >= 12) / 9,
    cnt(op, (x) => x >= 12) / 9,
    cnt(my, (x) => x === 0) / 9,
    cnt(op, (x) => x === 0) / 9,
    cnt(op, (x) => x % 2 === 1) / 9,
    cnt(my, (x) => x % 2 === 1) / 9,
  ];
}

export type Evaluator = (s: State) => number;

export const baseline: Evaluator = (s) => {
  const p = s.toMove === 0 || s.toMove === 1 ? s.toMove : 0;
  return s.kazan[p] - s.kazan[1 - p];
};

/** The proposal's hand-written evaluation: kazan difference + 6 per tuz. */
export const hand: Evaluator = (s) => {
  const p = s.toMove === 0 || s.toMove === 1 ? s.toMove : 0;
  const q = 1 - p;
  return s.kazan[p] - s.kazan[q] + 6 * ((s.tuz[p] !== -1 ? 1 : 0) - (s.tuz[q] !== -1 ? 1 : 0));
};
/** Learned evaluation (Phase A MLP), in kazan units like the hand-written one. */
export const learned: Evaluator = (s) => netValue(s) * SCALE;
/** Chance that the side to move wins, read from the network's predicted margin. */
export const winProb = (s: State) => 1 / (1 + Math.exp(-4 * netValue(s)));
export const winProbP0 = (s: State) => {
  const r = result(s);
  if (r !== null) return r;
  const p = winProb(s);
  return s.toMove === 0 ? p : 1 - p;
};

// ---------------------------------------------------------------- search
const INF = 1e9;
const WIN_SCORE = 100000;

function terminal(s: State, mover: number, ply: number): number {
  const r = result(s);
  if (r === 0.5) return 0;
  const moverWon = (r === 1 && mover === 0) || (r === 0 && mover === 1);
  return moverWon ? WIN_SCORE - ply : -(WIN_SCORE - ply);
}

function order(s: State, moves: number[], first: number | null): number[] {
  const g = moves.map((h) => {
    const [, mr] = applyMove(s, h);
    return [h, mr.captured + (mr.tuzMade !== -1 ? 10 : 0)] as const;
  });
  g.sort((a, b) => b[1] - a[1]);
  const out = g.map((x) => x[0]);
  if (first !== null && out.includes(first)) return [first, ...out.filter((x) => x !== first)];
  return out;
}

const keyOf = (s: State) => s.holes.join(',') + '|' + s.kazan.join(',') + '|' + s.tuz.join(',') + '|' + s.toMove;

export class Searcher {
  nodes = 0;
  private tt = new Map<string, [number, number, number | null, number]>();
  constructor(private evaluate: Evaluator) {}

  private negamax(s: State, depth: number, alpha: number, beta: number, ply: number, mover: number): number {
    this.nodes++;
    if (isOver(s)) return terminal(s, mover, ply);
    if (depth === 0) return this.evaluate(s);
    const key = keyOf(s);
    const alpha0 = alpha;
    let hint: number | null = null;
    const e = this.tt.get(key);
    if (e) {
      const [d, v, m, flag] = e;
      hint = m;
      if (d >= depth && (flag === 0 || (flag === 1 && v >= beta) || (flag === 2 && v <= alpha))) return v;
    }
    let best = -INF;
    let bestM: number | null = null;
    for (const h of order(s, legalMoves(s), hint)) {
      const [t] = applyMove(s, h);
      const v = isOver(t) ? terminal(t, mover, ply + 1) : -this.negamax(t, depth - 1, -beta, -alpha, ply + 1, t.toMove);
      if (v > best) {
        best = v;
        bestM = h;
      }
      alpha = Math.max(alpha, v);
      if (alpha >= beta) break;
    }
    this.tt.set(key, [depth, best, bestM, best <= alpha0 ? 2 : best >= beta ? 1 : 0]);
    return best;
  }

  /** Iterative deepening; returns the best move and the score of every root move. */
  search(s: State, depth: number): { move: number; score: number; scores: Map<number, number> } {
    let move = -1;
    let score = -INF;
    let scores = new Map<number, number>();
    for (let d = 1; d <= depth; d++) {
      scores = new Map();
      let best = -INF;
      let bestM = -1;
      for (const h of order(s, legalMoves(s), move >= 0 ? move : null)) {
        const [t] = applyMove(s, h);
        const v = isOver(t) ? terminal(t, s.toMove, 1) : -this.negamax(t, d - 1, -INF, INF, 1, t.toMove);
        scores.set(h, v);
        if (v > best) {
          best = v;
          bestM = h;
        }
      }
      move = bestM;
      score = best;
    }
    return { move, score, scores };
  }
}

export function softmaxPick(scores: Map<number, number>, temperature: number, rnd: () => number = Math.random): number {
  const entries = [...scores.entries()];
  if (temperature <= 0) return entries.reduce((a, b) => (b[1] > a[1] ? b : a))[0];
  const m = Math.max(...entries.map((e) => e[1]));
  const ws = entries.map(([h, v]) => [h, Math.exp(Math.max(-50, (v - m) / temperature))] as const);
  let r = rnd() * ws.reduce((a, b) => a + b[1], 0);
  for (const [h, w] of ws) {
    r -= w;
    if (r <= 0) return h;
  }
  return ws[ws.length - 1][0];
}

// ---------------------------------------------------------------- agents ladder (same as agents.py)
export type AgentSpec = {
  id: string;
  name: string;
  level: number;
  rating: number;
  depth: number;
  temperature: number;
  evalName: 'reflex' | 'hand' | 'learned';
  tuzBonus?: number;
  blurb: { ky: string; ru: string; en: string };
  look: { skin: string; hat: string; ring: string; kind?: 'm' | 'f' | 'g' };
};

export const LADDER: AgentSpec[] = [
  { id: 'bala', name: 'Бала', level: 1, rating: 400, depth: 0, temperature: 0, evalName: 'reflex', blurb: { ky: 'Жаңы үйрөнүп жатат', ru: 'Только учится', en: 'Just learning' }, look: { skin: '#F2C49B', hat: '#B5392F', ring: '#5E9E6E', kind: 'g' } },
  { id: 'chaban', name: 'Чабан', level: 2, rating: 700, depth: 1, temperature: 4, evalName: 'hand', blurb: { ky: 'Шашпайт', ru: 'Не торопится', en: 'Takes his time' }, look: { skin: '#D9A57A', hat: '#FFFFFF', ring: '#5E9E6E' } },
  { id: 'apa', name: 'Апа', level: 3, rating: 1000, depth: 1, temperature: 2.5, evalName: 'learned', tuzBonus: 3, blurb: { ky: 'Тузду жакшы көрөт', ru: 'Любит туз', en: 'Loves a tuz' }, look: { skin: '#E9B98C', hat: '#B5392F', ring: '#E0A83C', kind: 'f' } },
  { id: 'akyn', name: 'Акын', level: 4, rating: 1300, depth: 2, temperature: 1.5, evalName: 'learned', blurb: { ky: 'Кооз комбинация', ru: 'Красивые комбинации', en: 'Pretty combinations' }, look: { skin: '#C98F62', hat: '#E0A83C', ring: '#E0A83C', kind: 'f' } },
  { id: 'baatyr', name: 'Баатыр', level: 5, rating: 1600, depth: 3, temperature: 0.7, evalName: 'learned', blurb: { ky: 'Чабуулчул', ru: 'Атакует', en: 'Attacker' }, look: { skin: '#B9784C', hat: '#FFFFFF', ring: '#B5392F' } },
  { id: 'manaschy', name: 'Манасчы', level: 6, rating: 1900, depth: 4, temperature: 0.3, evalName: 'learned', blurb: { ky: 'Терең ойлойт', ru: 'Думает глубоко', en: 'Thinks deep' }, look: { skin: '#A86A42', hat: '#3A2A20', ring: '#B5392F' } },
  { id: 'ustat', name: 'Устат', level: 7, rating: 2200, depth: 5, temperature: 0, evalName: 'learned', blurb: { ky: 'Чемпион деңгээли', ru: 'Уровень чемпиона', en: 'Champion level' }, look: { skin: '#9C6240', hat: '#3A2A20', ring: '#8A2B22' } },
];

function reflexMove(s: State, rnd: () => number): number {
  let best: number[] = [];
  let bestGain = 0;
  for (const h of legalMoves(s)) {
    const [, mr] = applyMove(s, h);
    const g = mr.captured + (mr.tuzMade !== -1 ? 3 : 0);
    if (g > bestGain) {
      best = [h];
      bestGain = g;
    } else if (g === bestGain) best.push(h);
  }
  return best[Math.floor(rnd() * best.length)];
}

export function agentMove(spec: AgentSpec, s: State, rnd: () => number = Math.random): number {
  if (spec.evalName === 'reflex') return reflexMove(s, rnd);
  let ev: Evaluator = spec.evalName === 'hand' ? hand : learned;
  if (spec.tuzBonus) {
    const base = ev;
    const bonus = spec.tuzBonus;
    ev = (x) =>
      x.toMove === 0 || x.toMove === 1
        ? base(x) + bonus * ((x.tuz[x.toMove] !== -1 ? 1 : 0) - (x.tuz[1 - x.toMove] !== -1 ? 1 : 0))
        : base(x);
  }
  const res = new Searcher(ev).search(s, spec.depth);
  return softmaxPick(res.scores, spec.temperature, rnd);
}

// ---------------------------------------------------------------- true and decisive hints (as hints.py)
export type Lang = 'ky' | 'ru' | 'en';
type Concept = ['capture', number] | ['tuz', number] | ['block', number, number];
const TUZ_VALUE = 6;

/** Knowledge base: the sowing and capture rules written again, independently of applyMove. */
function kbMove(s: State, h: number) {
  const p = s.toMove;
  const start = p * N + h;
  const n = s.holes[start];
  const path = n === 1 ? [(start + 1) % 18] : Array.from({ length: n }, (_, k) => (start + k) % 18);
  const last = path[path.length - 1];
  const drops = path.filter((i) => i === last).length;
  const tuzSquare = tuzOwner(s, last) !== -1;
  const after = (last === start ? 0 : s.holes[last]) + drops;
  const opponentSide = Math.floor(last / N) !== p;
  const capture = opponentSide && !tuzSquare && after % 2 === 0 && after > 0 ? after : 0;
  const o = s.tuz[1 - p];
  const tuz =
    opponentSide && !tuzSquare && after === 3 && s.tuz[p] === -1 && last % N !== N - 1 && !(o !== -1 && o % N === last % N) ? last : -1;
  return { last, capture, tuz };
}
const asSide = (s: State, side: number): State => ({ ...s, holes: s.holes.slice(), kazan: [s.kazan[0], s.kazan[1]], tuz: [s.tuz[0], s.tuz[1]], toMove: side });
function kbBestCapture(s: State, side: number) {
  const v = asSide(s, side);
  let best = 0;
  for (let h = 0; h < N; h++) if (v.holes[side * N + h] > 0 && tuzOwner(v, side * N + h) === -1) best = Math.max(best, kbMove(v, h).capture);
  return best;
}
function engineBestCapture(s: State, side: number) {
  const v = asSide(s, side);
  let best = 0;
  for (const h of legalMoves(v)) best = Math.max(best, applyMove(v, h)[1].captured);
  return best;
}
function propose(s: State, h: number): Concept[] {
  const [t, mr] = applyMove(s, h);
  const out: Concept[] = [];
  if (mr.captured) out.push(['capture', mr.captured]);
  if (mr.tuzMade !== -1) out.push(['tuz', mr.tuzMade]);
  const q = 1 - s.toMove;
  const c0 = engineBestCapture(s, q);
  const c1 = isOver(t) ? 0 : engineBestCapture(t, q);
  if (c0 >= 4 && c1 < c0) out.push(['block', c0, c1]);
  return out;
}
function prove(s: State, h: number, c: Concept): boolean {
  if (c[0] === 'capture') return kbMove(s, h).capture === c[1];
  if (c[0] === 'tuz') return kbMove(s, h).tuz === c[1];
  const [t] = applyMove(s, h);
  const q = 1 - s.toMove;
  return kbBestCapture(s, q) === c[1] && (isOver(t) ? 0 : kbBestCapture(t, q)) === c[2];
}
const value = (c: Concept) => (c[0] === 'capture' ? c[1] : c[0] === 'tuz' ? TUZ_VALUE : c[1] - c[2]);
function decisive(c: Concept, h: number, scores: Map<number, number>) {
  const others = [...scores.entries()].filter(([m]) => m !== h).map(([, v]) => v);
  return others.length > 0 && (scores.get(h) ?? 0) - value(c) < Math.max(...others);
}

const T = {
  ky: {
    move: (h: number) => `${h}-уядан жүр.`,
    capture: (h: number, n: number) => `Акыркы коргоол каршылаштын ${h}-уясына түшүп, ${n} болот: ${n} коргоол утасың.`,
    tuz: (h: number) => `Акыркы коргоол каршылаштын ${h}-уясында 3 кылат: туз жасайсың!`,
    block: (c: number, c2: number) => `Азыр каршылаш ${c} коргоол ала алат; бул жүрүштөн кийин ${c2} гана ала алат.`,
    block0: (c: number) => `Азыр каршылаш ${c} коргоол ала алат; бул жүрүштөн кийин эч нерсе ала албайт.`,
    win: 'Бул жүрүш менен жеңиш сенин колуңда.',
    search: (d: number) => `Алдыга ${d} жүрүш эсептегенде, бул эң жакшы жүрүш.`,
  },
  ru: {
    move: (h: number) => `Ходите с ${h}-й уя.`,
    capture: (h: number, n: number) => `Последний коргоол падает в ${h}-ю уя соперника, там становится ${n}: вы берёте ${n}.`,
    tuz: (h: number) => `Последний коргоол делает 3 в ${h}-й уя соперника: вы получаете туз!`,
    block: (c: number, c2: number) => `Сейчас соперник может взять ${c}; после этого хода — только ${c2}.`,
    block0: (c: number) => `Сейчас соперник может взять ${c}; после этого хода он ничего не возьмёт.`,
    win: 'С этим ходом победа за вами.',
    search: (d: number) => `При расчёте на ${d} хода вперёд это лучший ход.`,
  },
  en: {
    move: (h: number) => `Play from hole ${h}.`,
    capture: (h: number, n: number) => `The last korgool lands in the opponent's hole ${h}, making ${n}: you capture ${n}.`,
    tuz: (h: number) => `The last korgool makes 3 in the opponent's hole ${h}: you get a tuz!`,
    block: (c: number, c2: number) => `Right now the opponent could capture ${c}; after this move, only ${c2}.`,
    block0: (c: number) => `Right now the opponent could capture ${c}; after this move, nothing.`,
    win: 'With this move the win is yours.',
    search: (d: number) => `Looking ${d} moves ahead, this is the best move.`,
  },
};

export type Hint = { move: number; text: string; verified: boolean; shown: Concept[] };

/** Concepts are shown only if the knowledge base proves them (true) and they change the preferred move (decisive). */
export function explain(s: State, h: number, lang: Lang, scores?: Map<number, number>, depth = 4): Hint {
  const t = T[lang];
  const trueC = propose(s, h).filter((c) => prove(s, h, c));
  const shown = (scores ? trueC.filter((c) => decisive(c, h, scores)) : []).sort((a, b) => value(b) - value(a)).slice(0, 2);
  const parts = [t.move(h + 1)];
  if (scores && (scores.get(h) ?? 0) >= WIN_SCORE / 2) parts.push(t.win);
  for (const c of shown) {
    if (c[0] === 'capture') parts.push(t.capture((kbMove(s, h).last % N) + 1, c[1]));
    else if (c[0] === 'tuz') parts.push(t.tuz((c[1] % N) + 1));
    else parts.push(c[2] === 0 ? t.block0(c[1]) : t.block(c[1], c[2]));
  }
  if (parts.length === 1) parts.push(t.search(depth));
  return { move: h, text: parts.join(' '), verified: shown.every((c) => prove(s, h, c)), shown };
}

export function bestHint(s: State, lang: Lang, depth = 4): Hint {
  const res = new Searcher(learned).search(s, depth);
  return explain(s, res.move, lang, res.scores, depth);
}
