// The Phase A network (39 -> 128 -> 64 -> 1), same encoding as engine/toguz/net.py and csrc/tk.c.
import { N, State } from './rules';
import W from './mlp.json';

const net = W as { scale: number; W1: number[][]; B1: number[]; W2: number[][]; B2: number[]; W3: number[]; B3: number };
export const SCALE = net.scale;

export function encode(s: State): number[] {
  const p = s.toMove === 0 || s.toMove === 1 ? s.toMove : 0;
  const q = 1 - p;
  const x = new Array(39).fill(0);
  for (let i = 0; i < N; i++) {
    x[i] = s.holes[p * N + i] / 20;
    x[9 + i] = s.holes[q * N + i] / 20;
  }
  x[18] = s.kazan[p] / 82;
  x[19] = s.kazan[q] / 82;
  if (s.tuz[p] !== -1) x[20 + (s.tuz[p] % N)] = 1;
  if (s.tuz[q] !== -1) x[29 + (s.tuz[q] % N)] = 1;
  x[38] = p;
  return x;
}

/** Predicted final margin for the side to move, in [-1, 1]. */
export function netValue(s: State): number {
  const x = encode(s);
  const a = net.B1.map((b, j) => {
    let z = b;
    const w = net.W1[j];
    for (let i = 0; i < 39; i++) z += w[i] * x[i];
    return z > 0 ? z : 0;
  });
  let out = net.B3;
  for (let j = 0; j < net.B2.length; j++) {
    let z = net.B2[j];
    const w = net.W2[j];
    for (let i = 0; i < a.length; i++) z += w[i] * a[i];
    if (z > 0) out += net.W3[j] * z;
  }
  return Math.tanh(out);
}
