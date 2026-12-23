"""Task 4: plan, execute, critique the failure, replan. No human in the loop."""
from __future__ import annotations

from src.common import llm
from src.common.base import RULES, Result, finish, observe
from src.task1_env.env import World
from src.task3_goal.a2_goal import execute, make_plan

CRITIC_SYSTEM = ("You are a critic.\n" + RULES +
                 "\nGiven a failed plan, state the cause and what the next plan must do differently, "
                 "in two sentences.")


def autonomous(world: World, sim_seed: int = 0, max_replans: int = 3) -> Result:
    meter, log, history = llm.Meter(), [], []
    for revision in range(max_replans + 1):
        percept = observe(world, log)
        if percept is None or world.energy <= 0:
            break
        context = percept
        if history:
            recent = "; ".join(f"{h['blocked_at']} | diagnosis: {h['diagnosis']}" for h in history[-2:])
            context = f"failures so far: {recent}\ncurrent state:\n{percept}"
        plan = make_plan(context, meter, sim_seed + revision)
        log.append({"event": "plan", "revision": revision, "plan": plan})
        blocked = execute(world, plan, log) if plan else "no usable plan"
        if world.delivered:
            history.append({"revision": revision, "ok": True})
            break
        diagnosis = llm.ask("critic", CRITIC_SYSTEM, f"Plan: {plan}\nFailure: {blocked}", meter,
                            sim_seed=sim_seed)
        history.append({"revision": revision, "ok": False, "blocked_at": blocked,
                        "diagnosis": diagnosis})
        log.append({"event": "critique", "revision": revision, "blocked_at": blocked,
                    "diagnosis": diagnosis})
    replans = sum(1 for e in log if e.get("event") == "plan") - 1
    return finish("autonomous", world, meter, log, replans=max(replans, 0), history=history)
