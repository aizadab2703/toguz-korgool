// Toguz Korgool rules — a line-by-line port of engine/toguz/rules.py (kept in sync by tests/crosscheck).
// Board: 18 holes. 0-8 = player 0 holes 1..9, 9-17 = player 1 holes 1..9. Sowing goes up the indices.

export const N = 9;
export const TOTAL = 162;
export const WIN = 82;

export type State = {
  holes: number[];
  kazan: [number, number];
  tuz: [number, number]; // board index owned by each player, -1 if none
  toMove: number; // 0, 1, or -1 when finished
  ply: number;
};

export type MoveResult = { last: number; captured: number; tuzMade: number; path: number[] };

export const initialState = (): State => ({
  holes: Array(18).fill(9),
  kazan: [0, 0],
  tuz: [-1, -1],
  toMove: 0,
  ply: 0,
});

export const clone = (s: State): State => ({
  holes: s.holes.slice(),
  kazan: [s.kazan[0], s.kazan[1]],
  tuz: [s.tuz[0], s.tuz[1]],
  toMove: s.toMove,
  ply: s.ply,
});

export const sideOf = (i: number) => (i < N ? 0 : 1);

export function tuzOwner(s: State, i: number): number {
  if (s.tuz[0] === i) return 0;
  if (s.tuz[1] === i) return 1;
  return -1;
}

export function isOver(s: State): boolean {
  return (
    s.toMove === -1 ||
    s.kazan[0] >= WIN ||
    s.kazan[1] >= WIN ||
    (s.kazan[0] === 81 && s.kazan[1] === 81)
  );
}

/** Legal moves as hole numbers 0..8 relative to the side to move. */
export function legalMoves(s: State): number[] {
  if (isOver(s)) return [];
  const base = s.toMove * N;
  const out: number[] = [];
  for (let h = 0; h < N; h++) if (s.holes[base + h] > 0 && tuzOwner(s, base + h) === -1) out.push(h);
  return out;
}

export function canMakeTuz(s: State, p: number, i: number): boolean {
  if (s.tuz[p] !== -1) return false;
  if (i % N === N - 1) return false; // never in hole 9
  const o = s.tuz[1 - p];
  if (o !== -1 && o % N === i % N) return false; // not the same number as the opponent's tuz
  return true;
}

export function applyMove(s: State, h: number): [State, MoveResult] {
  const p = s.toMove;
  const start = p * N + h;
  if (h < 0 || h >= N || s.holes[start] === 0 || tuzOwner(s, start) !== -1) throw new Error(`illegal move ${h + 1}`);
  const t = clone(s);
  const n = t.holes[start];
  t.holes[start] = 0;
  const path: number[] = [];
  if (n === 1) path.push((start + 1) % 18);
  else for (let k = 0; k < n; k++) path.push((start + k) % 18);
  for (const i of path) {
    const o = tuzOwner(t, i);
    if (o !== -1) t.kazan[o] += 1;
    else t.holes[i] += 1;
  }
  const last = path[path.length - 1];
  let captured = 0;
  let tuzMade = -1;
  if (sideOf(last) !== p && tuzOwner(t, last) === -1) {
    const c = t.holes[last];
    if (c % 2 === 0) {
      captured = c;
      t.kazan[p] += c;
      t.holes[last] = 0;
    } else if (c === 3 && canMakeTuz(t, p, last)) {
      tuzMade = last;
      t.tuz[p] = last;
      t.kazan[p] += 3;
      t.holes[last] = 0;
    }
  }
  t.toMove = 1 - p;
  t.ply += 1;
  finishIfStuck(t);
  return [t, { last, captured, tuzMade, path }];
}

/** At syroo: if the side to move has no move, the opponent collects their own korgools. */
function finishIfStuck(s: State) {
  if (isOver(s)) return;
  if (legalMoves(s).length === 0) {
    const q = 1 - s.toMove;
    for (let i = q * N; i < q * N + N; i++) {
      if (tuzOwner(s, i) === -1) {
        s.kazan[q] += s.holes[i];
        s.holes[i] = 0;
      }
    }
    s.toMove = -1;
  }
}

/** 1 = player 0 won, 0 = player 1 won, 0.5 draw, null = not over. */
export function result(s: State): number | null {
  if (!isOver(s)) return null;
  if (s.kazan[0] > s.kazan[1]) return 1;
  if (s.kazan[1] > s.kazan[0]) return 0;
  return 0.5;
}
