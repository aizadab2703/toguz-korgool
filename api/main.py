"""FastAPI server: games vs agents or friends, hints, agent-vs-agent arena, puzzles, skill, schedules.
Run: uvicorn api.main:app --reload  (from the engine/ folder)"""
from __future__ import annotations
import os, sys, uuid, random
from typing import Dict, List, Optional
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "engine"))
from toguz.rules import State, legal_moves, apply_move, is_over, result
from toguz.agents import LADDER, BY_ID, Agent
from toguz.evaluation import Learned
from toguz.hints import hint as make_hint
from toguz.search import Searcher
from toguz.puzzles import generate as gen_puzzles
from toguz.extras import SkillTracker, AdaptiveDifficulty, schedule_round_robin, move_quality

app = FastAPI(title="Toguz Korgool API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

LEARNED = Learned.load()
GAMES: Dict[str, dict] = {}
TRACKERS: Dict[str, SkillTracker] = {}
MDP = AdaptiveDifficulty().solve()
PUZZLES: List = []


class NewGame(BaseModel):
    mode: str = "agent"              # agent | friend | arena
    agent: Optional[str] = "apa"     # for mode=agent
    agent_a: Optional[str] = None    # for mode=arena
    agent_b: Optional[str] = None
    human_side: int = 0
    player: str = "guest"


class Move(BaseModel):
    hole: int                        # 1..9


def view(g: dict) -> dict:
    s: State = g["state"]
    return {"id": g["id"], "mode": g["mode"], "state": s.to_dict(), "legal": [h + 1 for h in legal_moves(s)] if not is_over(s) else [],
            "over": is_over(s), "result": result(s), "history": g["history"], "win_prob_p0": win_prob_p0(s)}


def win_prob_p0(s: State) -> float:
    if is_over(s):
        r = result(s)
        return float(r)
    p = LEARNED.prob(s)
    return p if s.to_move == 0 else 1 - p


def agent_move(g: dict, agent_id: str) -> dict:
    a = g["agents"].setdefault(agent_id, Agent(BY_ID[agent_id], LEARNED, seed=random.randrange(1 << 30)))
    h = a.choose(g["state"])
    return do_move(g, h, by=agent_id)


def do_move(g: dict, h: int, by: str) -> dict:
    s = g["state"]
    if h not in legal_moves(s):
        raise HTTPException(400, f"illegal move {h + 1}")
    t, mr = apply_move(s, h)
    g["state"] = t
    rec = {"by": by, "side": s.to_move, "hole": h + 1, "captured": mr.captured, "tuz": mr.tuz_made, "last": mr.last}
    g["history"].append(rec)
    return rec


@app.get("/agents")
def agents():
    return [{"id": a.id, "name_ky": a.name_ky, "name_en": a.name_en, "level": a.level, "blurb_ky": a.blurb_ky} for a in LADDER]


@app.post("/game/new")
def new_game(req: NewGame):
    gid = uuid.uuid4().hex[:10]
    g = {"id": gid, "mode": req.mode, "state": State(), "history": [], "agents": {}, "req": req.model_dump()}
    GAMES[gid] = g
    if req.mode == "agent" and req.human_side == 1:
        agent_move(g, req.agent)
    return view(g)


@app.get("/game/{gid}")
def get_game(gid: str):
    return view(GAMES[gid])


@app.post("/game/{gid}/move")
def move(gid: str, m: Move):
    g = GAMES.get(gid)
    if g is None:
        raise HTTPException(404, "no such game")
    s = g["state"]
    req = g["req"]
    # skill tracking: compare with engine's best move
    res = Searcher(LEARNED).search(s, 2)
    q = move_quality(res.score, res.scores.get(m.hole - 1, -1e9))
    TRACKERS.setdefault(req["player"], SkillTracker()).update("general", q)
    rec = do_move(g, m.hole - 1, by="human")
    reply = None
    if g["mode"] == "agent" and not is_over(g["state"]):
        reply = agent_move(g, req["agent"])
    return {"you": rec, "quality": q, "reply": reply, **view(g)}


@app.post("/game/{gid}/step")
def arena_step(gid: str):
    """Agent vs agent: play one move."""
    g = GAMES[gid]
    if is_over(g["state"]):
        return view(g)
    req = g["req"]
    aid = req["agent_a"] if g["state"].to_move == 0 else req["agent_b"]
    rec = agent_move(g, aid)
    return {"move": rec, **view(g)}


@app.get("/game/{gid}/hint")
def get_hint(gid: str, lang: str = "ky", depth: int = 4):
    return make_hint(GAMES[gid]["state"], depth, lang, LEARNED)


@app.get("/puzzles")
def puzzles(n: int = 5):
    global PUZZLES
    if len(PUZZLES) < n:
        PUZZLES = gen_puzzles(max(n, 10), seed=len(PUZZLES))
    return [{"state": p.state.to_dict(), "goal": p.goal, "solution": [h + 1 for h in p.solution]} for p in PUZZLES[:n]]


@app.get("/skill/{player}")
def skill(player: str):
    return TRACKERS.setdefault(player, SkillTracker()).summary("general")


@app.get("/difficulty/next")
def next_level(level: int, form: int):
    return {"level": MDP.next_level(level, form)}


@app.post("/class/schedule")
def class_schedule(players: List[str]):
    return schedule_round_robin(players)


# Serve the exported web app (Docker / Hugging Face Spaces) when present.
import os as _os
_web = _os.environ.get("WEB_DIR")
if _web and _os.path.isdir(_web):
    from fastapi.staticfiles import StaticFiles
    app.mount("/", StaticFiles(directory=_web, html=True), name="web")
