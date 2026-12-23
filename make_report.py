"""Build docs/Topic7_Project_Report.pdf from outputs/comparison.json."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.shapes import Drawing, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (PageBreak, Paragraph, Preformatted, SimpleDocTemplate, Spacer,
                                Table, TableStyle)

ROOT = Path(__file__).resolve().parent
ST = getSampleStyleSheet()
NAVY = colors.HexColor("#1F3A5F")
for style in ("Title", "Heading1", "Heading2"):
    ST[style].textColor = NAVY
S: list = []


def h(text, level=1):
    S.append(Paragraph(text, ST[f"Heading{level}"]))


def p(text):
    S.append(Paragraph(text, ST["BodyText"]))


def table(rows, widths):
    data = [[Paragraph(escape(str(c)), ST["BodyText"]) for c in row] for row in rows]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE6F2")),
                           ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    t.spaceBefore, t.spaceAfter = 6, 8
    S.append(t)


def pct(value):
    return "n/a" if value is None else f"{value:.0%}"


def chart(overall):
    drawing = Drawing(450, 190)
    bars = VerticalBarChart()
    bars.x, bars.y, bars.width, bars.height = 40, 30, 390, 140
    bars.data = [[v["success_clean"] * 100 for v in overall.values()],
                 [v["success_fault"] * 100 for v in overall.values()]]
    bars.categoryAxis.categoryNames = list(overall)
    bars.valueAxis.valueMin, bars.valueAxis.valueMax, bars.valueAxis.valueStep = 0, 100, 25
    bars.bars[0].fillColor, bars.bars[1].fillColor = NAVY, colors.HexColor("#E08A2E")
    drawing.add(bars)
    drawing.add(String(40, 180, "Success %: navy = clean, orange = fault injection", fontSize=8))
    S.append(drawing)


def results():
    h("5. Results")
    path = ROOT / "outputs" / "comparison.json"
    if not path.exists():
        p("No results yet. Run python run_all.py.")
        return
    d = json.loads(path.read_text(encoding="utf-8"))
    if d["provider"] == "offline":
        p("<font color='red'><b>Offline run. Goal-based, autonomous and multi-agent behaviour, calls "
          "and cost are SIMULATED by a script with injected mistakes; they are not model "
          "measurements. Reactive and utility agents use no model.</b></font>")
    else:
        p(f"Model: {escape(d['model'])}. Costs use reported token usage.")
    o = d["overall"]
    table([["Agent", "Success", "Clean", "Fault", "Mean steps", "Calls", "USD/task", "Recovery"]] +
          [[n, pct(v["success_rate"]), pct(v["success_clean"]), pct(v["success_fault"]),
            v["mean_steps_success"], v["mean_calls"], f"{v['usd_per_task']:.6f}", pct(v["recovery_rate"])]
           for n, v in o.items()], [2.6, 1.8, 1.6, 1.6, 1.8, 1.6, 2.4, 2])
    p("Mean steps counts successful runs only, so agents that solve only easy tasks look shorter. "
      "Recovery is success among runs where a sensor fault fired or the goal moved.")
    chart(o)
    h("Success by task", 2)
    table([["Agent", "Seed", "Faults", "Success", "Recovery"]] +
          [[c["agent"], c["seed"], "on" if c["faults"] else "off", pct(c["success_rate"]),
            pct(c["recovery_rate"])] for c in d["cells"]], [4, 2, 2, 3, 3])
    h("Replan count distribution (autonomous)", 2)
    table([["Task", "Replans: runs"]] +
          [[k, ", ".join(f"{a}: {b}" for a, b in v.items())] for k, v in d["replan_distribution"].items()],
          [5, 9])
    h("Stretch: scarce energy (optimal + 1)", 2)
    table([["Seed", "Energy", "Agent", "Success"]] +
          [[r["seed"], r["energy"], r["agent"], pct(r["success_rate"])] for r in d["scarce_energy"]],
          [2, 2, 4, 3])
    p("The utility agent evaluates the true rules of the world with a shortest-path estimate, so its "
      "advantage reflects that model, not general superiority.")


def footer(canvas, doc):
    canvas.setFont("Helvetica", 8)
    canvas.drawString(2 * cm, 1.2 * cm, "Topic 7: Agent Types")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Page {doc.page}")


def build():
    S.clear()
    S.extend([Spacer(1, 5 * cm), Paragraph("Agent Types", ST["Title"]),
              Paragraph("Reactive, goal-based, autonomous and multi-agent designs compared",
                        ST["Heading2"]), Spacer(1, cm)])
    p(f"Detailed project report. Topic 7 hands-on assessment. Generated {date.today():%d %B %Y}.")
    S.append(PageBreak())
    h("1. Overview")
    p("Four architectures and one utility-based extension solve the same delivery task in a 5x5 "
      "gridworld: collect a parcel and drop it at the goal, with walls, locked doors, limited energy "
      "and injected faults.")
    h("2. Environment")
    table([["Seed", "Difficulty", "Energy", "Optimal clean", "Optimal with faults"]] + optimal_rows(),
          [1.5, 6, 2, 3, 3.5])
    p("Optimal counts are computed by breadth-first search and checked by replaying the route. With a "
      "moving goal the optimum assumes the change is known in advance. Faults: after step 5 the look "
      "tool fails 30% of the time; on seed 3 the goal also moves at step 10. Looking is free.")
    h("3. Architectures")
    S.append(Preformatted("reactive    : percept -> rule -> action\n"
                          "goal-based  : percept -> plan -> execute (stop on block)\n"
                          "autonomous  : plan -> execute -> critique -> replan (max 3)\n"
                          "multi-agent : Scout -> Planner -> Actor, over a message bus\n"
                          "utility     : score every action -> take the best", ST["Code"]))
    table([["Type", "Memory / state", "Termination", "Deliberately absent"],
           ["Reactive", "None", "Delivery, 40 turns or no energy", "Plan and history"],
           ["Goal-based", "The plan", "Delivery or first blocked step", "Replanning"],
           ["Autonomous", "Failure history and diagnoses", "Delivery or 3 replans", "Human approval"],
           ["Multi-agent", "Message bus", "Delivery, 40 rounds or no energy", "Shared globals between roles"],
           ["Utility", "None between turns", "Delivery, unreachable or limit", "Model calls"]], [3, 4, 5, 4])
    h("Guardrails", 2)
    p("Only six whitelisted actions reach the world, sensor retries are bounded, plans are length "
      "limited and unparseable plans are recorded as failures, and replans and rounds are capped.")
    h("4. Project structure")
    table([["Path", "Contents"], ["src/task1_env", "env.py, tasks.py, solver.py"],
           ["src/task2_reactive", "a1_reactive.py"], ["src/task3_goal", "a2_goal.py"],
           ["src/task4_autonomous", "a3_autonomous.py"], ["src/task5_multi", "a4_multi.py"],
           ["src/stretch_utility", "utility.py"], ["src/compare.py", "Shared benchmark and tables"],
           ["traces/, outputs/", "JSON traces, message log, comparison table"]], [5, 11])
    results()
    h("6. Reactive agent: structural limitation")
    p("It chooses from the current percept alone and always steps toward its target. When a wall or "
      "locked door lies on that line it repeats the same blocked move, because it cannot remember the "
      "block or plan a detour to a key.")
    h("7. Selection guide")
    table([["Task trait", "Choose", "Reason"],
           ["No step dependencies, tight budget", "Reactive", "No model calls, predictable"],
           ["Ordered dependencies, stable world", "Goal-based", "One reviewable plan"],
           ["Changing world or failing tools", "Autonomous", "Bounded self-correction"],
           ["Separate permissions or audit needed", "Multi-agent", "Explicit roles; about 3 calls per action"],
           ["Scarce resource, modelled world", "Utility", "Explicit trade-off"]], [6, 3, 7])
    p("This is design guidance. Confirm it with a real-model run before treating it as evidence.")
    h("8. Limitations")
    p("One small map family and ten runs per cell. The offline simulator's mistake rates are chosen "
      "by hand. The world is fully observable. The autonomous agent only notices a moved goal when "
      "an action fails.")
    h("9. Reflection")
    for para in (ROOT / "docs" / "reflection.md").read_text(encoding="utf-8").split("\n\n"):
        p(escape(para))
    out = ROOT / "docs" / "Topic7_Project_Report.pdf"
    SimpleDocTemplate(str(out), pagesize=A4, title="Topic 7 Project Report", leftMargin=2 * cm,
                      rightMargin=2 * cm).build(S, onFirstPage=footer, onLaterPages=footer)
    print(out)


def optimal_rows():
    from src.compare import optimal
    from src.task1_env.tasks import LAYOUTS, NAMES

    return [[s, NAMES[s], LAYOUTS[s]["energy"], len(optimal(s, False)), len(optimal(s, True))]
            for s in LAYOUTS]


if __name__ == "__main__":
    build()
