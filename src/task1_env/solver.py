"""Breadth-first search over (position, keys, items, carrying). Used for optimal counts."""
from __future__ import annotations

from collections import deque

from src.task1_env.env import MOVES, SIZE


def solve(state: dict, ignore_doors: bool = False, change_at: int | None = None,
          new_goal: tuple | None = None) -> list[str] | None:
    """Shortest action list to delivery from a percept dict, or None if unreachable."""
    walls = {tuple(p) for p in state["walls"]}
    doors = {tuple(p): c for p, c in state["doors"]}
    items = {tuple(p): i for p, i in state["items"]}
    start = (tuple(state["agent"]), frozenset(state["keys"]), frozenset(items), state["carrying"])
    queue = deque([(start, [])])
    seen = {(start, 0)}
    while queue:
        (pos, keys, left, carrying), path = queue.popleft()
        number = len(path) + 1
        goal = tuple(new_goal if change_at and number >= change_at else state["goal"])
        options = []
        for name, (dx, dy) in MOVES.items():
            nxt = (pos[0] + dx, pos[1] + dy)
            if not (0 <= nxt[0] < SIZE and 0 <= nxt[1] < SIZE) or nxt in walls:
                continue
            if not ignore_doors and nxt in doors and f"{doors[nxt]}_key" not in keys:
                continue
            options.append((f"move {name}", (nxt, keys, left, carrying)))
        if pos in left:
            item = items[pos]
            new_keys = keys | {item} if item.endswith("_key") else keys
            new_carry = carrying if item.endswith("_key") else item
            options.append(("pick", (pos, new_keys, left - {pos}, new_carry)))
        if carrying and pos == goal:
            return path + ["drop"]
        for action, nxt_state in options:
            key = (nxt_state, min(number, change_at) if change_at else 0)
            if key not in seen:
                seen.add(key)
                queue.append((nxt_state, path + [action]))
    return None
