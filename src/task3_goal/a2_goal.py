"""Task 3: plan once, then execute. Never replans; deviations are recorded."""
from __future__ import annotations

import json

from src.common import llm
from src.common.base import RULES, Result, finish, observe, perform
from src.task1_env.env import World

PLAN_SYSTEM = ("You are a planner.\n" + RULES +
               '\nReply with JSON {"plan": ["move right", "pick", ...]}: ordered, minimal, ending in drop.')
FAILURES = ("locked", "wall", "out of energy", "nothing here", "cannot drop", "rejected")


def make_plan(context: str, meter: llm.Meter, sim_seed: int = 0) -> list[str]:
    raw = llm.ask("planner_full", PLAN_SYSTEM, context, meter, json_mode=True, sim_seed=sim_seed)
    try:
        steps = json.loads(raw)["plan"]
        return [str(s) for s in steps][:60]
    except (ValueError, KeyError, TypeError):
        return []


def execute(world: World, steps: list[str], log: list) -> str | None:
    """Run the plan. Return the first blocking step, or None if nothing blocked."""
    for number, step in enumerate(steps, 1):
        result = perform(world, step)
        log.append({"plan_step": number, "action": step, "result": result})
        if world.delivered:
            return None
        if result.startswith(FAILURES):
            return f"step {number} '{step}': {result}"
    return "plan ended without delivery"


def goal_based(world: World, sim_seed: int = 0) -> Result:
    meter, log = llm.Meter(), []
    percept = observe(world, log)
    plan = make_plan(percept, meter, sim_seed) if percept else []
    log.append({"event": "plan", "plan": plan})
    blocked = execute(world, plan, log) if plan else "no usable plan"
    return finish("goal_based", world, meter, log, plan=plan, blocked_at=blocked,
                  plan_survived=world.delivered)
