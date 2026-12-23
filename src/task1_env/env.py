"""Task 1: gridworld with walls, locked doors, keys, energy and fault injection."""
from __future__ import annotations

import json
import random
from dataclasses import dataclass, field

Pos = tuple[int, int]
SIZE = 5
MOVES: dict[str, Pos] = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}
ACTIONS = tuple(f"move {d}" for d in MOVES) + ("pick", "drop")
SENSOR_ERROR = "sensor error: try again"


@dataclass
class World:
    seed: int = 1
    energy: int = 30
    agent: Pos = (0, 0)
    walls: set = field(default_factory=set)
    doors: dict = field(default_factory=dict)
    items: dict = field(default_factory=dict)
    goal_tile: Pos = (4, 4)
    keys: set = field(default_factory=set)
    carrying: str | None = None
    step: int = 0
    # Fault switch: look() fails with probability fault_rate once step > fault_after.
    faults: bool = False
    fault_after: int = 5
    fault_rate: float = 0.3
    fault_seed: int = 0
    goal_change_at: int | None = None
    new_goal: Pos | None = None
    delivered: bool = False
    looks: int = 0
    faults_fired: int = 0
    goal_changed: bool = False

    def look(self) -> str:
        """Observation as JSON. Looking is free; only actions cost energy."""
        self.looks += 1
        # Seeded by call number, so a retry can succeed (seeding by step would repeat the fault).
        if (self.faults and self.step > self.fault_after
                and random.Random(self.fault_seed * 10007 + self.looks).random() < self.fault_rate):
            self.faults_fired += 1
            return SENSOR_ERROR
        return json.dumps({
            "agent": self.agent, "energy": self.energy, "carrying": self.carrying,
            "keys": sorted(self.keys), "walls": sorted(self.walls),
            "doors": [[list(p), c] for p, c in sorted(self.doors.items())],
            "items": [[list(p), i] for p, i in sorted(self.items.items())],
            "goal": self.goal_tile})

    def act(self, action: str, arg: str = "") -> str:
        if self.energy <= 0:
            return "out of energy: run over"
        self.step += 1
        self.energy -= 1
        if self.goal_change_at is not None and self.step >= self.goal_change_at and not self.goal_changed:
            self.goal_tile, self.goal_changed = self.new_goal, True
        if action == "move":
            if arg not in MOVES:
                return "bad direction"
            nxt = (self.agent[0] + MOVES[arg][0], self.agent[1] + MOVES[arg][1])
            if not all(0 <= c < SIZE for c in nxt) or nxt in self.walls:
                return "wall"
            if nxt in self.doors and f"{self.doors[nxt]}_key" not in self.keys:
                return f"locked: needs {self.doors[nxt]}_key"
            self.agent = nxt
            return f"at {nxt}"
        if action == "pick":
            item = self.items.pop(self.agent, None)
            if item is None:
                return "nothing here"
            if item.endswith("_key"):
                self.keys.add(item)
            else:
                self.carrying = item
            return f"picked {item}"
        if action == "drop":
            if self.agent == self.goal_tile and self.carrying:
                self.carrying, self.delivered = None, True
                return "DELIVERED"
            return "cannot drop here"
        return f"unknown action {action}"
