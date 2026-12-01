"""Does the camera filter (>= 8 of 10 defenders on camera) favour compact moments?

The broadcast camera follows the ball, so a stretched block may lose players out of shot more
often, and our filter would then drop stretched moments more than compact ones. Compares, for
medium and low blocks separately:
  1. the shape of moments we keep vs moments we drop;
  2. within kept moments, the shape at 8, 9 and 10 defenders on camera;
  3. the same comparison at 7 and 9 as the cut-off.

Caveat: dropped moments are partly measured from SkillCorner's estimated positions.

Usage: python scripts/check_camera_bias.py   (needs outputs/cache/block_frames.parquet)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from compact_block.config import MIN_DETECTED_DEFENDERS, OUTPUT_DIR

MEASURES = ["screen_gap", "back_mid_gap", "depth", "width", "area"]
pd.set_option("display.width", 140)

df = pd.read_parquet(OUTPUT_DIR / "cache" / "block_frames.parquet")

for block in ["medium_block", "low_block"]:
    b = df[df.block_type == block]
    print(f"\n=== {block}: {len(b):,} moments ===")

    rows = {}
    for cut in (7, MIN_DETECTED_DEFENDERS, 9):
        kept = b[b.n_detected >= cut]
        dropped = b[b.n_detected < cut]
        rows[f"kept (>= {cut})"] = kept[MEASURES].median()
        rows[f"dropped (< {cut})"] = dropped[MEASURES].median()
    rows["all moments"] = b[MEASURES].median()
    t = pd.DataFrame(rows).T
    t["share"] = [f"{(b.n_detected >= c).mean():.0%}" if "kept" in k else
                  f"{(b.n_detected < c).mean():.0%}" if "dropped" in k else "100%"
                  for k, c in zip(t.index, [7, 7, 8, 8, 9, 9, 0])]
    print("Median shape (metres; area m²):")
    print(t.round(1).to_string())

    k = b[b.n_detected >= MIN_DETECTED_DEFENDERS]
    by_n = k.groupby("n_detected")[MEASURES].median().round(1)
    by_n["moments"] = k.groupby("n_detected").size()
    print("\nKept moments by number of defenders on camera:")
    print(by_n.to_string())
