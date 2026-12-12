"""Run the whole project from scratch, in order.

Usage: python scripts/run_all.py
Steps: download the SkillCorner open data (skipped if data/matches/ already has it), measure the
block, find the receptions, test the spacing rule, write the coach reports, draw the README figures.
Takes roughly 15-30 minutes plus the download (~1.9 GB).
"""
import subprocess
import sys
import time
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
STEPS = [
    ("Download the data", "download_data.py"),
    ("Measure the block, 5 times a second", "build_block_frames.py"),
    ("Find pass receptions and the gaps before them", "build_receptions.py"),
    ("Test the spacing rule", "test_spacing_rule.py"),
    ("Write the coach reports", "build_team_reports.py"),
    ("Draw the README figures", "make_readme_figures.py"),
]

for i, (what, script) in enumerate(STEPS, 1):
    print(f"\n=== {i}/{len(STEPS)} {what} ({script}) ===", flush=True)
    t = time.time()
    subprocess.run([sys.executable, str(SCRIPTS / script)], check=True)
    print(f"--- done in {time.time() - t:.0f} s", flush=True)
print("\nAll steps finished. Coach reports: reports/README.md")
