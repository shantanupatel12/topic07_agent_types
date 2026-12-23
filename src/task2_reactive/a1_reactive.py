"""Task 2: reflex agent. The action depends on the current percept and nothing else."""
from __future__ import annotations

import json

from src.common.base import Result, finish, perform
from src.task1_env.env import SENSOR_ERROR, World


def rule(percept: str) -> str:
    """Pure function: no plan, no memory."""
    if percept == SENSOR_ERROR:
        return "wait"
    s = json.loads(percept)
    here = s["agent"]
    items = {tuple(p): i for p, i in s["items"]}
    if tuple(here) in items:
        return "pick"
    if s["carrying"]:
        if here == s["goal"]:
            return "drop"
        target = s["goal"]
    else:
        target = next((list(p) for p, i in items.items() if i == "parcel"), s["goal"])
    if target[0] != here[0]:
        return "move right" if target[0] > here[0] else "move left"
    return "move down" if target[1] > here[1] else "move up"


def reactive(world: World, limit: int = 40) -> Result:
    log: list = []
    for _ in range(limit):
        percept = world.look()
        action = rule(percept)
        if action == "wait":
            log.append({"event": "sensor_error", "step": world.step})
            continue
        result = perform(world, action)
        log.append({"action": action, "result": result})
        if world.delivered or world.energy <= 0:
            break
    return finish("reactive", world, log=log)
