"""Find every pass reception against a medium/low block, flag breaches, add the gaps 1-2 s before.

Usage: python scripts/build_receptions.py   (needs outputs/cache/block_frames.parquet)
Output: outputs/cache/receptions.parquet (one row per reception)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

from compact_block.breaches import gaps_before, receptions
from compact_block.config import OUTPUT_DIR
from compact_block.load import match_ids

frames = pd.read_parquet(OUTPUT_DIR / "cache" / "block_frames.parquet")
rec = pd.concat([receptions(m) for m in match_ids()], ignore_index=True)
rec = gaps_before(rec, frames)
out = OUTPUT_DIR / "cache" / "receptions.parquet"
rec.to_parquet(out)

usable = rec.screen_gap.notna()
print(f"{len(rec):,} pass receptions against a medium/low block; {rec.breach.sum():,} breaches ({rec.breach.mean():.1%})")
print(f"{usable.sum():,} ({usable.mean():.0%}) have a well-observed block 1-2 s before")
print(rec[usable].groupby("block_type").agg(receptions=("breach", "size"), breaches=("breach", "sum"),
                                            breach_rate=("breach", "mean")).round(3))
print(f"saved {out}")
