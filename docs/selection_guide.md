# Selection guide

| Task trait | Choose | Why | Watch out for |
|---|---|---|---|
| Fully visible, no dependencies between steps, tight budget | Reactive | No model calls, predictable | Gets stuck on walls, doors and any task that needs a detour |
| Ordered dependencies (key before door), stable world | Goal-based | One call, the plan can be reviewed before acting | One wrong assumption ends the run |
| World changes or tools fail, no person available | Autonomous | Diagnoses and replans with a fixed cap | Cost grows with each revision; a failed step still uses energy |
| Roles need different tools, permissions or audit trails | Multi-agent | Explicit messages; each role is testable | About three calls per action |
| Scarce resource, rules and outcomes can be modelled | Utility | Explicit trade-off, no model calls | Needs an accurate model of the world, which many tasks lack |

**Order of preference:** start with the simplest design that can express the task's dependencies.
Move up only when measurements show failures that the next design addresses.

- Observability: partial observation rules out one-shot planning and favours observe-act loops.
- Fault rate: low favours goal-based; higher favours autonomous or a loop with bounded retries.
- Budget: a strict budget favours reactive or utility; multi-agent needs a reason beyond accuracy.
