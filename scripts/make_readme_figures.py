"""Candidate figures for the README (at most two can be used; Aabheer chooses).

Usage: python scripts/make_readme_figures.py
Needs:  outputs/cache/block_frames.parquet, outputs/cache/receptions.parquet, data/matches/
Output: outputs/figures/readme_rule.png   (the evidence: inside rate by gap between the lines)
        outputs/figures/readme_pitch.png  (one tight and one loose low block, same team and match)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from compact_block import report
from compact_block.config import OUTPUT_DIR
from compact_block.load import load_meta, load_phases
from compact_block.viz import draw_block

FIG = OUTPUT_DIR / "figures"
FIG.mkdir(parents=True, exist_ok=True)
RED, GREY = "#c0392b", "#b0b4b8"

frames = pd.read_parquet(OUTPUT_DIR / "cache" / "block_frames.parquet")
rec = pd.read_parquet(OUTPUT_DIR / "cache" / "receptions.parquet")
info = report.match_info()
c = report.central_balls(rec, info)

# --- Figure 1: the rule -----------------------------------------------------------------------
band = report.low_band_inside(c).loc["attacking_third"].reindex(report.LOW_BAND_NAMES)
med = c[(c.block_type == "medium_block") & (c.third_start == "middle_third")]
med = med.groupby("above_rule").breach.agg(["size", "mean"])

fig, (a, b) = plt.subplots(1, 2, figsize=(9, 3.2), gridspec_kw={"width_ratios": [2, 1]})
a.bar(range(4), band["inside"] * 100, color=[GREY, RED, RED, RED])
a.set_xticks(range(4), report.LOW_BAND_NAMES)
a.set_title("Low block, ball played centrally in the final third", fontsize=10, loc="left")
b.bar([0, 1], med["mean"] * 100, color=[GREY, RED])
b.set_xticks([0, 1], ["11 m or less", "over 11 m"])
b.set_title("Medium block, middle third", fontsize=10, loc="left")
for ax, vals, ns in ((a, band["inside"], band["balls"]), (b, med["mean"], med["size"])):
    for i, (v, n) in enumerate(zip(vals, ns)):
        ax.text(i, v * 100 + 1.5, f"{v:.0%}\n(n={n})", ha="center", fontsize=8)
    ax.set_ylim(0, 85)
    ax.set_xlabel("Gap between the lines, 1–2 s before", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(labelsize=8)
a.set_ylabel("% received inside the block")
fig.tight_layout()
fig.savefig(FIG / "readme_rule.png", dpi=150)
plt.close(fig)
print("wrote", FIG / "readme_rule.png")

# --- Figure 2: what it looks like -------------------------------------------------------------
# Loose: Auckland FC away at Western Sydney, 82:49, ball to Kraev (spot-checked, log Step 14),
# drawn 2 s before the reception. Tight: the same team in any match (in this one all its tight
# low-block moments are inside its own box), low block, gap 2.5-4 m, 9+ of 10 defenders on camera,
# back four, back line outside the box, ball centrally in front of the block.
match_id, team = "1986691", info[info.team == "Auckland FC"].team_id.iloc[0]
r = rec[(rec.match_id == match_id) & rec.player_name.str.contains("Kraev") & rec.time_start.str.startswith("82:49")].iloc[0]
f = frames[(frames.match_id == match_id) & (frames.defending_team_id == team)]
loose = f[f.frame == r.frame_start - 20].iloc[0]
fa = frames[frames.defending_team_id == team]
tight = fa[(fa.block_type == "low_block") & fa.back_mid_gap.between(2.5, 4) & (fa.n_detected >= 9)
           & (fa.back_n == 4) & (fa.mid_n >= 3) & fa.back_x.between(20, 36)     # back line outside the box
           & (fa.ball_x < fa.mid_x - 5) & (fa.ball_y.abs() < 15)].sort_values(["match_id", "frame"])
tight = tight.iloc[len(tight) // 2]

fig, axs = plt.subplots(1, 2, figsize=(13, 4.8))
for ax, row, label in ((axs[0], tight, "Tight"), (axs[1], loose, "Too wide")):
    side = load_phases(row.match_id).set_index("index").loc[row.phase_index, "attacking_side"]
    opp = info[(info.match_id == row.match_id) & (info.team_id == team)].opponent.iloc[0]
    draw_block(ax, row.match_id, int(row.frame), side, team, meta=load_meta(row.match_id),
               title=f"{label}: {row.back_mid_gap:.1f} m between back line and midfield (vs {opp})")
fig.text(0.5, 0.02, "Auckland FC (red) defending in a low block; opponents (blue) attack left to right. "
         "Right: away at Western Sydney, 2 s before a central ball is received between the lines, leading to a shot (82:49).",
         ha="center", fontsize=9)
fig.savefig(FIG / "readme_pitch.png", dpi=130, bbox_inches="tight")
plt.close(fig)
print("wrote", FIG / "readme_pitch.png", "| tight", tight.match_id, int(tight.frame), "| loose", match_id, int(loose.frame))
