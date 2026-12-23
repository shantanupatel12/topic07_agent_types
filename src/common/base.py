"""Result record shared by every architecture."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from src.common.llm import Meter
from src.task1_env.env import ACTIONS, SENSOR_ERROR, World

RULES = """5x5 grid, x grows right, y grows down, both 0-4. Actions: move up|down|left|right, pick, drop.
Walls block. A door needs the matching <colour>_key: stand on the key and pick first.
Pick up the parcel, go to the goal tile, then drop. Every action costs 1 energy."""


@dataclass
class Result:
    agent: str
    ok: bool
    steps: int
    calls: int = 0
    usd: float = 0.0
    faults_fired: int = 0
    goal_changed: bool = False
    log: list = field(default_factory=list)
    extra: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


def finish(agent: str, world: World, meter: Meter | None = None, log: list | None = None,
           **extra) -> Result:
    meter = meter or Meter()
    return Result(agent, world.delivered, world.step, meter.calls, meter.usd,
                  world.faults_fired, world.goal_changed, log or [], extra)


def observe(world: World, log: list, retries: int = 5) -> str | None:
    """Retry a broken sensor a bounded number of times, recording each failure."""
    for attempt in range(1, retries + 1):
        percept = world.look()
        if percept != SENSOR_ERROR:
            return percept
        log.append({"event": "sensor_error", "attempt": attempt, "step": world.step})
    return None


def perform(world: World, action: str) -> str:
    """Guardrail: only whitelisted actions reach the environment."""
    action = action.strip().lower()
    if action not in ACTIONS:
        return f"rejected: invalid action {action[:30]!r}"
    verb, _, arg = action.partition(" ")
    return world.act(verb, arg)
