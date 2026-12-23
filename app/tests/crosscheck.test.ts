// Checks the TypeScript engine against games, searches, features and hints produced by the Python engine.
import { test } from 'node:test';
import assert from 'node:assert/strict';
import fixture from './fixture.json' with { type: 'json' };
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
        assert.equal(explain(s, c.h, 'ru').text, c.hint_ru);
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
