// Checks the TypeScript engine against games, searches, features and hints produced by the Python engine.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fixture from './fixture.json' with { type: 'json' };
import hintFixture from './hint_fixture.json' with { type: 'json' };
import { initialState, applyMove, isOver, legalMoves } from '../src/engine/rules';
import { Searcher, baseline, features, explain, agentMove, LADDER } from '../src/engine/ai';

test('rules match Python on 60 random games', () => {
  for (const g of fixture as any[]) {
    let s = initialState();
    const checks = new Map((g.checks as any[]).map((c) => [c.ply, c]));
    for (const h of g.moves) {
      const c: any = checks.get(s.ply);
      if (c) {
        assert.equal(new Searcher(baseline).search(s, 3).score, c.best_baseline_d3);
        features(s).forEach((f, i) => assert.ok(Math.abs(f - c.features[i]) < 1e-9));
      }
      s = applyMove(s, h)[0];
    }
    assert.ok(isOver(s));
    assert.deepEqual(s.holes, g.final.holes);
    assert.deepEqual(s.kazan, g.final.kazan);
    assert.deepEqual(s.tuz, g.final.tuz);
    assert.equal(s.toMove, g.final.to_move);
  }
});

test('every agent plays a legal move', () => {
  const s = initialState();
  for (const a of LADDER.slice(0, 5)) assert.ok(legalMoves(s).includes(agentMove(a, s)));
});

import netFixture from './net_fixture.json' with { type: 'json' };
import { netValue } from '../src/engine/net';
test('MLP matches the Python network', () => {
  for (const c of netFixture as any[]) {
    const s = { holes: c.s.holes, kazan: c.s.kazan, tuz: c.s.tuz, toMove: c.s.to_move, ply: c.s.ply } as any;
    assert.ok(Math.abs(netValue(s) - c.v) < 1e-9, `${netValue(s)} vs ${c.v}`);
  }
});

test('true-and-decisive hints match Python word for word (200 positions, ky and ru)', () => {
  for (const c of hintFixture as any[]) {
    const s = { holes: c.s.holes, kazan: c.s.kazan, tuz: c.s.tuz, toMove: c.s.to_move, ply: c.s.ply ?? 0 };
    const scores = new Map(Object.entries(c.scores).map(([k, v]) => [Number(k), v as number]));
    assert.equal(explain(s as any, c.h, 'ky', scores, 4).text, c.ky);
    assert.equal(explain(s as any, c.h, 'ru', scores, 4).text, c.ru);
    assert.ok(explain(s as any, c.h, 'ky', scores, 4).verified);
  }
});
