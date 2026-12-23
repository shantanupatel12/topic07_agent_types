"""Task 5: Scout, Planner and Actor. Each is a separate model call that reads only its inbox."""
from __future__ import annotations

from dataclasses import dataclass, field

from src.common import llm
from src.common.base import RULES, Result, finish, observe, perform
from src.task1_env.env import World

SCOUT = "You are the Scout. Report the observation faithfully; keep the JSON unchanged after 'REPORT '."
PLANNER = ("You are the Planner.\n" + RULES +
           "\nDecide the single next action. Reply exactly 'NEXT: <action>'.")
ACTOR = "You are the Actor. Reply with only the action named after 'NEXT:'."


@dataclass
class Bus:
    messages: list = field(default_factory=list)

    def send(self, sender: str, to: str, content: str) -> None:
        self.messages.append({"from": sender, "to": to, "content": content})

    def inbox(self, who: str, last: int = 1) -> str:
        return "\n".join([m["content"] for m in self.messages if m["to"] == who][-last:])


def scout(world: World, bus: Bus, meter: llm.Meter, log: list) -> bool:
    """The only role that may observe."""
    percept = observe(world, log)
    if percept is None:
        bus.send("scout", "planner", "sensor unavailable")
        return False
    bus.send("scout", "planner", llm.ask("scout", SCOUT, percept, meter))
    return True


def planner(bus: Bus, meter: llm.Meter, sim_seed: int) -> None:
    # Latest scout report plus the latest actor feedback.
    reports = [m for m in bus.messages if m["to"] == "planner" and m["from"] == "scout"]
    feedback = [m for m in bus.messages if m["to"] == "planner" and m["from"] == "actor"]
    prompt = (feedback[-1]["content"] + "\n" if feedback else "") + reports[-1]["content"]
    bus.send("planner", "actor", llm.ask("planner_subgoal", PLANNER, prompt, meter, sim_seed=sim_seed)
             + "\n" + reports[-1]["content"])


def actor(world: World, bus: Bus, meter: llm.Meter, sim_seed: int) -> str:
    """The only role that may act."""
    action = llm.ask("actor", ACTOR, bus.inbox("actor"), meter, sim_seed=sim_seed)
    result = perform(world, action)
    bus.send("actor", "planner", f"result of '{action.strip()}': {result}")
    return result


def team_run(world: World, sim_seed: int = 0, rounds: int = 40) -> Result:
    bus, meter, log = Bus(), llm.Meter(), []
    for number in range(rounds):
        if world.energy <= 0 or not scout(world, bus, meter, log):
            break
        planner(bus, meter, sim_seed + number)
        result = actor(world, bus, meter, sim_seed * 101 + number)
        log.append({"round": number + 1, "result": result})
        if world.delivered:
            break
    return finish("multi_agent", world, meter, log, messages=bus.messages)
