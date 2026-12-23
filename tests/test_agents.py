import json
import os

os.environ["LLM_PROVIDER"] = "offline"

from src import compare  # noqa: E402
from src.common.base import perform  # noqa: E402
from src.stretch_utility.utility import utility_agent  # noqa: E402
from src.task1_env.env import SENSOR_ERROR  # noqa: E402
from src.task1_env.tasks import make_world  # noqa: E402
from src.task2_reactive.a1_reactive import reactive, rule  # noqa: E402
from src.task3_goal.a2_goal import goal_based  # noqa: E402
from src.task4_autonomous.a3_autonomous import autonomous  # noqa: E402
from src.task5_multi.a4_multi import team_run  # noqa: E402


def test_optimal_routes_really_deliver():
    for seed in (1, 2, 3):
        for faults in (False, True):
            world = make_world(seed, faults)
            for action in compare.optimal(seed, faults):
                perform(world, action)
            assert world.delivered


def test_last_unit_of_energy_can_deliver():
    world = make_world(1, energy=10)
    for action in compare.optimal(1, False):
        perform(world, action)
    assert world.delivered and world.energy == 0


def test_sensor_fault_is_not_permanent():
    world = make_world(1, faults=True)
    world.step = 6
    seen = [world.look() for _ in range(50)]
    assert SENSOR_ERROR in seen and any(s != SENSOR_ERROR for s in seen)


def test_reactive_is_stateless_and_fails_on_the_door():
    percept = make_world(2).look()
    assert rule(percept) == rule(percept)
    assert reactive(make_world(1)).ok
    assert not reactive(make_world(2)).ok


def test_goal_based_plans_exactly_once():
    for run in range(5):
        result = goal_based(make_world(2, run=run), sim_seed=200 + run)
        assert sum(e.get("event") == "plan" for e in result.log) == 1


def test_autonomous_respects_replan_cap():
    for run in range(10):
        assert autonomous(make_world(3, True, run), sim_seed=run).extra["replans"] <= 3


def test_team_communicates_by_messages():
    result = team_run(make_world(2), sim_seed=1)
    assert {m["from"] for m in result.extra["messages"]} == {"scout", "planner", "actor"}


def test_utility_succeeds_with_scarce_energy():
    assert utility_agent(make_world(2, energy=len(compare.optimal(2, False)) + 1)).ok


def test_invalid_action_never_reaches_the_world():
    world = make_world(1)
    assert perform(world, "teleport").startswith("rejected") and world.step == 0
    assert json.loads(world.look())["agent"] == [0, 0]
