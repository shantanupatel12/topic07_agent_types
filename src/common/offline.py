"""Scripted stand-in for the model. Its mistakes are injected on purpose.

Results for model-based agents in offline mode are SIMULATED.
"""
from __future__ import annotations

import json
import random

from src.task1_env.solver import solve


def _state(text: str) -> dict:
    """Last JSON object in the text that looks like a percept."""
    decoder = json.JSONDecoder()
    start = text.rfind('{"agent"')
    if start < 0:
        raise ValueError("no percept in prompt")
    return decoder.raw_decode(text[start:])[0]


def respond(role: str, user: str, sim_seed: int) -> str:
    rng = random.Random(sim_seed)
    if role == "critic":
        return "The last plan was stopped by the environment. Replan from the current state."
    if role == "scout":
        return "REPORT " + json.dumps(_state(user))
    state = _state(user)
    if role == "planner_full":
        # First attempts sometimes forget that doors are locked.
        forget = "failures" not in user and rng.random() < 0.6
        return json.dumps({"plan": solve(state, ignore_doors=forget) or []})
    path = solve(state) or []
    if role == "planner_subgoal":
        return "NEXT: " + (path[0] if path else "none")
    if role == "actor":
        action = user.split("NEXT: ")[1].split("\n")[0].strip()
        if rng.random() < 0.03:  # occasional slip
            return rng.choice(["move up", "move left", "pick"])
        return action
    raise ValueError(f"unknown role {role!r}")
