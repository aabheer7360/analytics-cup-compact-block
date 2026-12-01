"""Which defenders make up SkillCorner's 'defensive shape'? And where are channel/third boundaries?

Rebuilds the convex hull around the defending team at the start of each player possession in a
block phase (with and without the goalkeeper) and compares it with SkillCorner's
inside_defensive_shape_start flag. Uses the first 8 matches. See PROJECT_LOG Step 7.

Usage: python exploration/check_defensive_shape.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import pandas as pd
from matplotlib.path import Path as MPath
from scipy.spatial import ConvexHull

from compact_block.block import orient
from compact_block.config import BLOCK_PHASES
from compact_block.load import iter_tracking, load_events, load_meta, load_phases, match_ids, player_table


def inside(px, py, xs, ys):
    pts = np.c_[xs, ys]
    h = ConvexHull(pts)
    return MPath(pts[h.vertices]).contains_point((px, py), radius=1e-6)


rows, chan = [], []
for m in match_ids()[:8]:
    meta = load_meta(m)
    pl = player_table(meta)
    team_of = dict(zip(pl.player_id, pl.team_id))
    gks = set(pl.player_id[pl.is_gk])
    e = load_events(m)
    po = e[e.event_type.eq("player_possession")].copy()
    chan.append(po[["y_start", "channel_start", "x_start", "third_start"]])
    ph = load_phases(m)
    ph = ph[ph.team_out_of_possession_phase_type.isin(BLOCK_PHASES)].set_index("index")
    po = po[po.phase_index.isin(ph.index) & po.inside_defensive_shape_start.notna()]
    by_frame = {int(r.frame_start): r for r in po.itertuples()}
    for fr in iter_tracking(m, set(by_frame)):
        r = by_frame[fr["frame"]]
        side = ph.loc[r.phase_index, "attacking_side"]
        team = r.team_id
        dp = [p for p in fr["player_data"] if team_of.get(p["player_id"]) not in (None, team)]
        carrier = [p for p in fr["player_data"] if p["player_id"] == r.player_id]
        if len(dp) < 10 or not carrier:
            continue
        x, y = orient(np.array([p["x"] for p in dp]), np.array([p["y"] for p in dp]), side)
        cx, cy = orient(np.array([carrier[0]["x"]]), np.array([carrier[0]["y"]]), side)
        out = np.array([p["player_id"] not in gks for p in dp])
        rows.append(dict(
            flag=bool(r.inside_defensive_shape_start.__eq__(True) or str(r.inside_defensive_shape_start) == "True"),
            with_gk=inside(cx[0], cy[0], x, y),
            no_gk=inside(cx[0], cy[0], x[out], y[out]),
            behind_last=cx[0] > x[out].max(),   # deeper than every outfield defender
        ))
    print(m, len(rows), flush=True)

d = pd.DataFrame(rows)
print(f"\n{len(d)} player possessions in block phases checked")
print(f"agreement with SkillCorner flag: WITH goalkeeper {(d.flag == d.with_gk).mean():.1%}, "
      f"WITHOUT goalkeeper {(d.flag == d.no_gk).mean():.1%}")
print(f"flagged inside: {d.flag.mean():.1%}; of those, behind every outfield defender: "
      f"{d[d.flag].behind_last.mean():.1%}")

c = pd.concat(chan)
print("\nchannel y ranges (event y, attack left to right):")
print(c.groupby("channel_start").y_start.agg(["min", "max", "count"]).round(1))
print("\nthird x ranges:")
print(c.groupby("third_start").x_start.agg(["min", "max", "count"]).round(1))
