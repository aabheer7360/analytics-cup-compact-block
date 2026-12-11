"""Test the spacing rule: does a bigger gap before a central reception mean it lands inside the block?

Central receptions only (centre/half-spaces, middle or attacking third), low and medium blocks
separately, for screen_gap and back_mid_gap. For a threshold T the effect is the share received
inside the block when the gap was above T minus the share when it was at or below T, compared
within 5 m bands of pitch position (x) so that "closer to goal" can't explain it.

1. Choose T on 14 training matches; check it on the 6 held-out matches.
2. Uncertainty: resample whole matches (2,000 times) on all 20 matches.
3. Camera cut-off: repeat at 7 and 9 defenders on camera.

Usage: python scripts/test_spacing_rule.py   (needs outputs/cache/receptions.parquet and block_frames.parquet)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.stdout.reconfigure(encoding="utf-8")

import numpy as np
import pandas as pd

from compact_block.breaches import BREACH_CHANNELS, BREACH_THIRDS, GAPS, gaps_before
from compact_block.config import OUTPUT_DIR

CANDIDATES = {"low_block": [3, 4, 5, 6, 7, 8], "medium_block": [8, 9, 10, 11, 12, 13, 14]}
MIN_SIDE = 0.15          # each side of T must hold at least 15% of receptions
N_TEST, SEED, N_BOOT = 6, 0, 2000


def central(r):
    return r[r.channel_start.isin(BREACH_CHANNELS) & r.third_start.isin(BREACH_THIRDS) & r.screen_gap.notna()]


def effect(d, gap, t):
    """Inside-rate above T minus at/below T, averaged over 5 m x-bands (weighted, Mantel-Haenszel style)."""
    d = d.assign(band=(d.x_start // 5), above=d[gap] > t)
    num = den = 0.0
    for _, b in d.groupby("band"):
        a, n = b[b.above], b[~b.above]
        if len(a) == 0 or len(n) == 0:
            continue
        w = len(a) * len(n) / len(b)
        num += w * (a.breach.mean() - n.breach.mean())
        den += w
    return num / den if den else np.nan


def rates(d, gap, t):
    a, n = d[d[gap] > t], d[d[gap] <= t]
    return f"{n.breach.mean():.0%} (n={len(n)}) at or below → {a.breach.mean():.0%} (n={len(a)}) above"


def choose(d, gap, cands):
    best = (np.nan, -np.inf)
    for t in cands:
        share = (d[gap] > t).mean()
        if MIN_SIDE <= share <= 1 - MIN_SIDE:
            e = effect(d, gap, t)
            if e > best[1]:
                best = (t, e)
    return best[0]


rec = pd.read_parquet(OUTPUT_DIR / "cache" / "receptions.parquet")
frames = pd.read_parquet(OUTPUT_DIR / "cache" / "block_frames.parquet")
c = central(rec)
matches = np.array(sorted(c.match_id.unique()))
rng = np.random.default_rng(SEED)
test = {str(m) for m in rng.choice(matches, N_TEST, replace=False)}
print(f"held-out matches: {sorted(test)}\n")

# Camera cut-offs 7 and 9: rebuild the gaps before each reception.
base = rec.drop(columns=GAPS + ["n_frames_before"])
alt = {k: central(gaps_before(base, frames, min_detected=k)) for k in (7, 9)}

for bt, cands in CANDIDATES.items():
    d = c[c.block_type == bt]
    print(f"=================== {bt}: {len(d):,} central receptions, {d.breach.mean():.1%} inside ===")
    for gap in ["screen_gap", "back_mid_gap"]:
        tr, te = d[~d.match_id.isin(test)], d[d.match_id.isin(test)]
        t = choose(tr, gap, cands)
        print(f"\n-- {gap}: threshold chosen on training matches = {t} m")
        print(f"   training ({tr.match_id.nunique()} matches): effect {effect(tr, gap, t):+.1%}; {rates(tr, gap, t)}")
        print(f"   HELD-OUT ({te.match_id.nunique()} matches): effect {effect(te, gap, t):+.1%}; {rates(te, gap, t)}")
        for third in BREACH_THIRDS:
            s = d[d.third_start == third]
            if len(s) >= 50:
                print(f"   all matches, {third}: {rates(s, gap, t)}")
        # Uncertainty: resample matches.
        groups = {m: g for m, g in d.groupby("match_id")}
        boot = []
        for _ in range(N_BOOT):
            pick = rng.choice(matches, len(matches), replace=True)
            boot.append(effect(pd.concat([groups[m] for m in pick if m in groups]), gap, t))
        lo, hi = np.nanpercentile(boot, [2.5, 97.5])
        print(f"   all 20 matches: effect {effect(d, gap, t):+.1%}, 95% range {lo:+.1%} to {hi:+.1%} (matches resampled)")
        for k, a in alt.items():
            ak = a[a.block_type == bt]
            print(f"   camera cut-off {k} of 10: effect {effect(ak, gap, t):+.1%} ({len(ak)} receptions)")
    print()
