"""Run the benchmark and build the report. Usage: python run_all.py [--provider offline|openai]"""
import argparse
import os
import shutil

parser = argparse.ArgumentParser()
parser.add_argument("--provider", choices=["offline", "openai"], default="offline")
os.environ["LLM_PROVIDER"] = parser.parse_args().provider

from src import compare  # noqa: E402

for folder in (compare.OUT, compare.TRACES):  # never mix runs
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()
for name, row in compare.run().items():
    print(f"{name:12s} success={row['success_rate']:.0%} usd/task={row['usd_per_task']:.6f}")

import make_report  # noqa: E402

make_report.build()
