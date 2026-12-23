"""Run every architecture on the same tasks, seeds and fault settings, then tabulate."""
from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path

from src.common import llm
from src.common.base import Result
from src.stretch_utility.utility import utility_agent
from src.task1_env.env import World
from src.task1_env.solver import solve
from src.task1_env.tasks import LAYOUTS, make_world
from src.task2_reactive.a1_reactive import reactive
from src.task3_goal.a2_goal import goal_based
from src.task4_autonomous.a3_autonomous import autonomous
from src.task5_multi.a4_multi import team_run

ROOT = Path(__file__).resolve().parents[1]
OUT, TRACES = ROOT / "outputs", ROOT / "traces"
SECRET = re.compile(r"sk-[A-Za-z0-9_\-]{8,}")
AGENTS = {
    "reactive": lambda w, s: reactive(w),
    "goal_based": goal_based,
    "autonomous": autonomous,
    "multi_agent": team_run,
    "utility": lambda w, s: utility_agent(w),
}


def write(path: Path, data: object) -> None:
    path.parent.mkdir(exist_ok=True)
    path.write_text(SECRET.sub("[REDACTED]", json.dumps(data, indent=2)), encoding="utf-8")


def optimal(seed: int, faults: bool) -> list[str]:
    """Shortest route; with a goal change it assumes the change is known in advance."""
    state = json.loads(make_world(seed).look())
    spec = LAYOUTS[seed]
    path = solve(state, change_at=spec.get("goal_change_at") if faults else None,
                 new_goal=spec.get("new_goal"))
    if path is None:
        raise RuntimeError(f"seed {seed} is unsolvable")
    return path


def summarise(results: list[Result]) -> dict:
    wins = [r for r in results if r.ok]
    disturbed = [r for r in results if r.faults_fired or r.goal_changed]
    return {"runs": len(results), "success_rate": len(wins) / len(results),
            "mean_steps_success": round(sum(r.steps for r in wins) / len(wins), 2) if wins else None,
            "mean_calls": round(sum(r.calls for r in results) / len(results), 2),
            "usd_per_task": sum(r.usd for r in results) / len(results),
            "disturbed_runs": len(disturbed),
            "recovery_rate": sum(r.ok for r in disturbed) / len(disturbed) if disturbed else None}


def scarce_energy(runs: int) -> list[dict]:
    """Stretch: goal-based against utility with energy barely above optimal."""
    rows = []
    for seed in LAYOUTS:
        energy = len(optimal(seed, False)) + 1
        for name in ("goal_based", "utility"):
            results = [AGENTS[name](make_world(seed, energy=energy), seed * 100 + i) for i in range(runs)]
            rows.append({"seed": seed, "energy": energy, "agent": name,
                         "success_rate": sum(r.ok for r in results) / runs})
    return rows


def run(runs: int = 10) -> dict:
    cells, overall, replans = [], {}, {}
    saved_log = saved_revision = False
    for name, agent in AGENTS.items():
        everything: dict[bool, list[Result]] = {False: [], True: []}
        for seed in LAYOUTS:
            for faults in (False, True):
                results = [agent(make_world(seed, faults, i), seed * 100 + i) for i in range(runs)]
                everything[faults] += results
                cells.append({"agent": name, "seed": seed, "faults": faults, **summarise(results)})
                write(TRACES / f"{name}_seed{seed}_{'fault' if faults else 'clean'}.json",
                      {"provider": llm.provider(), "model": llm.model_name(), **results[0].to_dict()})
                if name == "autonomous":
                    replans[f"seed{seed}_{'fault' if faults else 'clean'}"] = dict(
                        sorted(Counter(str(r.extra["replans"]) for r in results).items()))
                    for r in results:
                        if not saved_revision and r.ok and "locked" in json.dumps(r.log):
                            write(TRACES / "autonomous_locked_door_replan.json", r.to_dict())
                            saved_revision = True
                if name == "multi_agent" and not saved_log:
                    for r in results:
                        if r.ok:
                            write(OUT / "multi_agent_message_log.json", r.to_dict())
                            saved_log = True
                            break
        both = everything[False] + everything[True]
        overall[name] = {**summarise(both), "success_clean": summarise(everything[False])["success_rate"],
                         "success_fault": summarise(everything[True])["success_rate"]}
    data = {"provider": llm.provider(), "model": llm.model_name(), "runs_per_cell": runs,
            "overall": overall, "cells": cells, "replan_distribution": replans,
            "scarce_energy": scarce_energy(runs),
            "optimal": {str(s): {"clean": optimal(s, False), "fault": optimal(s, True)} for s in LAYOUTS}}
    write(OUT / "comparison.json", data)
    with (OUT / "comparison.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, list(cells[0]))
        writer.writeheader()
        writer.writerows(cells)
    return overall


if __name__ == "__main__":
    for agent_name, row in run().items():
        print(f"{agent_name:12s} success={row['success_rate']:.0%} clean={row['success_clean']:.0%} "
              f"fault={row['success_fault']:.0%} steps={row['mean_steps_success']} "
              f"usd={row['usd_per_task']:.6f}")
