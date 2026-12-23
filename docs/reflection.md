Building four agents on one environment made the differences concrete, because each had to meet the same doors, energy limit and faults.

The reactive agent is a pure function of what it sees. It solves the open grid cheaply, but on the door task it keeps pushing toward the parcel into a wall. It has no way to decide that moving away, to fetch a key, is progress. No better rule order fixes the lack of lookahead in general.

The goal-based agent produces its whole plan before acting, which makes its behaviour easy to inspect. The same property makes it brittle: when a step is blocked or the goal moves, it stops and records the deviation instead of quietly replanning.

The autonomous agent adds a critic and a bounded replan loop. Recovery comes with extra calls, and energy already spent cannot be recovered, so a generous replan cap does not help when the budget is nearly gone.

The multi-agent team separates observation, decision and action into different model calls that communicate over a bus. This gives a clear audit trail and lets only one role touch the environment, but it multiplies calls for a task one agent can handle.

Building the environment exposed two problems in the starter code. Seeding the fault by step number made a failed look repeat forever, and the energy check could end a run on the delivering action. Both are fixed and tested.

The model-based results here come from a scripted offline simulator with injected mistakes. They show that the control flow behaves as designed, not how a real model performs. Only the reactive and utility results involve no simulated model. The next step is to run the same benchmark with a real model, then add partial observability and harder maps, so the architectures are separated by more than hand-chosen failure cases.
