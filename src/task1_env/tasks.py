"""Three seeded tasks of increasing difficulty, with a hand-written optimal route for each."""
from __future__ import annotations

from src.task1_env.env import World

LAYOUTS: dict[int, dict] = {
    1: {"energy": 20, "items": {(2, 0): "parcel"}},
    2: {"energy": 30, "walls": {(2, 0), (2, 1), (2, 3), (2, 4)}, "doors": {(2, 2): "red"},
        "items": {(0, 4): "red_key", (4, 0): "parcel"}},
    3: {"energy": 32, "walls": {(1, 0), (1, 1), (1, 2), (1, 3), (3, 1), (3, 2), (3, 3), (3, 4)},
        "doors": {(1, 4): "red", (3, 0): "blue"},
        "items": {(0, 2): "red_key", (2, 4): "blue_key", (4, 2): "parcel"},
        "goal_change_at": 10, "new_goal": (4, 0)},
}
NAMES = {1: "easy: open grid", 2: "medium: one locked door", 3: "hard: two doors and a moving goal"}


def make_world(seed: int, faults: bool = False, run: int = 0, energy: int | None = None) -> World:
    """`faults` switches on both the broken tool and (seed 3) the changed goal."""
    spec = {k: (v.copy() if isinstance(v, (set, dict)) else v) for k, v in LAYOUTS[seed].items()}
    if not faults:
        spec.pop("goal_change_at", None)
        spec.pop("new_goal", None)
    if energy is not None:
        spec["energy"] = energy
    return World(seed=seed, faults=faults, fault_seed=seed * 100 + run, **spec)
