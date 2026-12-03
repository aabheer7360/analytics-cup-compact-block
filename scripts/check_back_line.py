"""Check SkillCorner's one-position-per-match back line against where players actually stand.

SkillCorner gives each player one position for the whole match, so a tactical switch without
a substitution (full-back pushed into midfield, midfielder dropping into a back five) is missed.
This script ranks the 10 outfield defenders by depth in every well-observed block moment
(1 = deepest) and flags player-halves whose usual rank doesn't fit their label:

- a back-line player who usually stands in front of the back line, or
- a non-back-line player who is usually among the 3 deepest.

Usage: python scripts/check_back_line.py
Output: outputs/back_line_check.csv (one row per player-half) and a printed list of flagged cases.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import numpy as np
import pandas as pd

from compact_block.block import orient
from compact_block.config import BLOCK_PHASES, FRAME_STEP, MIN_DETECTED_DEFENDERS, OUTPUT_DIR
from compact_block.load import (BACK_LINE_POSITIONS, iter_tracking, load_meta, load_phases, match_ids,
                                player_positions, player_table)

MIN_MOMENTS = 100      # 20 seconds of block defending in that half


def depth_ranks(match_id: str) -> pd.DataFrame:
    """One row per defending outfield player per well-observed block moment, with depth rank."""
    meta = load_meta(match_id)
    players = player_table(meta)
    team_of = dict(zip(players.player_id, players.team_id))
    gks = set(players.player_id[players.is_gk])
    team_ids = {meta["home_team"]["id"], meta["away_team"]["id"]}
    phases = load_phases(match_id)
    phases = phases[phases.team_out_of_possession_phase_type.isin(BLOCK_PHASES)]
    lookup = {}
    for ph in phases.itertuples():
        defending = (team_ids - {ph.team_in_possession_id}).pop()
        for f in range(int(ph.frame_start), int(ph.frame_end) + 1, FRAME_STEP):
            lookup[f] = (ph.attacking_side, defending, ph.period)

    rows = []
    for fr in iter_tracking(match_id, set(lookup)):
        side, defending, period = lookup[fr["frame"]]
        if fr["period"] != period:          # phase runs across half-time (log Step 9)
            continue
        d = [p for p in fr["player_data"]
             if team_of.get(p["player_id"]) == defending and p["player_id"] not in gks]
        if len(d) < 9 or sum(bool(p["is_detected"]) for p in d) < MIN_DETECTED_DEFENDERS:
            continue
        x, _ = orient(np.array([p["x"] for p in d]), np.array([p["y"] for p in d]), side)
        rank = (-x).argsort().argsort() + 1          # 1 = deepest (largest x)
        for p, r in zip(d, rank):
            rows.append((match_id, defending, fr["period"], fr["frame"], p["player_id"], int(r)))
    return pd.DataFrame(rows, columns=["match_id", "team_id", "period", "frame", "player_id", "depth_rank"])


parts = []
for m in match_ids():
    meta = load_meta(m)
    r = depth_ranks(m)
    pos = player_positions(m)
    names = dict(zip(player_table(meta).player_id, player_table(meta).name))
    teams = {meta["home_team"]["id"]: meta["home_team"]["short_name"],
             meta["away_team"]["id"]: meta["away_team"]["short_name"]}
    g = r.groupby(["match_id", "team_id", "period", "player_id"]).depth_rank.agg(
        moments="size", median_rank="median").reset_index()
    g["name"] = g.player_id.map(names)
    g["team"] = g.team_id.map(teams)
    g["position"] = g.player_id.map(pos)
    g["back_line"] = g.position.isin(BACK_LINE_POSITIONS)
    # How many labelled back-liners that team usually fields in that half (median per moment).
    nback = (r.assign(back=r.player_id.map(lambda p: pos.get(p) in BACK_LINE_POSITIONS))
             .groupby(["team_id", "period", "frame"]).back.sum()
             .groupby(["team_id", "period"]).median().rename("back_n").reset_index())
    parts.append(g.merge(nback, on=["team_id", "period"]))
    print(f"{m}: {r.frame.nunique():,} well-observed moments", flush=True)

df = pd.concat(parts, ignore_index=True)
df = df[df.moments >= MIN_MOMENTS]
df["flag"] = np.select(
    [df.back_line & (df.median_rank > df.back_n), ~df.back_line & (df.median_rank <= 3)],
    ["back-liner usually ahead of the back line", "non-back-liner usually among 3 deepest"], "")
out = OUTPUT_DIR / "back_line_check.csv"
df.to_csv(out, index=False)

flagged = df[df.flag != ""].sort_values(["match_id", "team", "period"])
print(f"\n{len(df):,} player-halves checked; {len(flagged)} flagged "
      f"({flagged[['match_id', 'team_id', 'period']].drop_duplicates().shape[0]} team-halves)\n")
print(flagged[["match_id", "team", "period", "name", "position", "back_n", "median_rank", "moments", "flag"]]
      .to_string(index=False))
print(f"\nsaved {out}")
