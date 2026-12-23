# Topic 7: Agent Types

Four architectures (plus a utility agent) on one gridworld with fault injection.

## Run (no API key needed)
```
pip install -r requirements.txt
python -m pytest -q
python run_all.py
```
`run_all.py` writes `outputs/`, `traces/` and `docs/Topic7_Project_Report.pdf`.
The default is offline: model-based agents are **simulated**. For a real run, set `OPENAI_API_KEY`
and use `python run_all.py --provider openai`.

## Each task
| Task | File | Command |
|---|---|---|
| 1 Environment | `src/task1_env/env.py` | covered by tests |
| 2 Reactive | `src/task2_reactive/a1_reactive.py` | `python -m src.compare` runs tasks 2-5 together |
| 3 Goal-based | `src/task3_goal/a2_goal.py` | same |
| 4 Autonomous | `src/task4_autonomous/a3_autonomous.py` | same |
| 5 Multi-agent | `src/task5_multi/a4_multi.py` | same |
| Stretch | `src/stretch_utility/utility.py` | same |

Selection guide: `docs/selection_guide.md`.

## Demo video order
Environment and seeds, tests, `run_all.py`, `traces/reactive_seed2_clean.json`,
`traces/autonomous_locked_door_replan.json`, `outputs/multi_agent_message_log.json`,
the comparison table in the report, limitations.

## Reflection
Building four agents on one environment made the differences concrete, because each had to meet the same doors, energy limit and faults.

The reactive agent is a pure function of what it sees. It solves the open grid cheaply, but on the door task it keeps pushing toward the parcel into a wall. It has no way to decide that moving away, to fetch a key, is progress. No better rule order fixes the lack of lookahead in general.

The goal-based agent produces its whole plan before acting, which makes its behaviour easy to inspect. The same property makes it brittle: when a step is blocked or the goal moves, it stops and records the deviation instead of quietly replanning.

The autonomous agent adds a critic and a bounded replan loop. Recovery comes with extra calls, and energy already spent cannot be recovered, so a generous replan cap does not help when the budget is nearly gone.

The multi-agent team separates observation, decision and action into different model calls that communicate over a bus. This gives a clear audit trail and lets only one role touch the environment, but it multiplies calls for a task one agent can handle.

Building the environment exposed two problems in the starter code. Seeding the fault by step number made a failed look repeat forever, and the energy check could end a run on the delivering action. Both are fixed and tested.

The model-based results here come from a scripted offline simulator with injected mistakes. They show that the control flow behaves as designed, not how a real model performs. Only the reactive and utility results involve no simulated model. The next step is to run the same benchmark with a real model, then add partial observability and harder maps, so the architectures are separated by more than hand-chosen failure cases.
