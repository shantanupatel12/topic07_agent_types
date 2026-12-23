"""Stretch: utility agent. Scores each candidate action on progress, energy cost and risk."""
from __future__ import annotations

import json

from src.common.base import Result, finish, observe, perform
from src.task1_env.env import ACTIONS, MOVES, World
from src.task1_env.solver import solve

W_PROGRESS, W_ENERGY, W_RISK = 10.0, 1.0, 50.0


def simulate(s: dict, action: str) -> tuple[dict, bool]:
    """Predict the next state from the percept. Returns (state, would_fail)."""
    nxt = {**s, "agent": list(s["agent"]), "keys": list(s["keys"]), "items": list(s["items"])}
    here = tuple(s["agent"])
    items = {tuple(p): i for p, i in s["items"]}
    if action.startswith("move"):
        dx, dy = MOVES[action.split()[1]]
        to = (here[0] + dx, here[1] + dy)
        doors = {tuple(p): c for p, c in s["doors"]}
        walls = {tuple(p) for p in s["walls"]}
        if (not all(0 <= c < 5 for c in to) or to in walls
                or (to in doors and f"{doors[to]}_key" not in s["keys"])):
            return nxt, True
        nxt["agent"] = list(to)
    elif action == "pick":
        if here not in items:
            return nxt, True
        nxt["items"] = [[p, i] for p, i in s["items"] if tuple(p) != here]
        if items[here].endswith("_key"):
            nxt["keys"].append(items[here])
        else:
            nxt["carrying"] = items[here]
    elif action == "drop":
        return nxt, not (s["carrying"] and list(here) == list(s["goal"]))
    return nxt, False


def utility(s: dict, action: str, distance: int) -> float:
    after, fails = simulate(s, action)
    if fails:
        return -W_RISK
    if action == "drop":
        return 1000.0
    remaining = solve(after)
    progress = distance - len(remaining) if remaining else -distance
    return W_PROGRESS * progress - W_ENERGY


def utility_agent(world: World, limit: int = 60) -> Result:
    log: list = []
    for _ in range(limit):
        percept = observe(world, log)
        if percept is None or world.energy <= 0:
            break
        s = json.loads(percept)
        path = solve(s)
        if path is None:
            log.append({"event": "unreachable"})
            break
        scores = {a: utility(s, a, len(path)) for a in ACTIONS}
        best = max(scores, key=scores.get)
        log.append({"action": best, "utility": scores[best], "result": perform(world, best)})
        if world.delivered:
            break
    return finish("utility", world, log=log)
