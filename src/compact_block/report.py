"""Numbers for the one-page coach report per team (log Step 14).

Everything here uses well-observed block moments (>= 8 of 10 defenders on camera) and the two
spacing rules from log Step 11: back line to midfield line within 4 m in a low block, 11 m in a
medium block. Medium and low blocks are always kept apart (camera mix, log Step 5).
"""
import numpy as np
import pandas as pd

from .breaches import BREACH_CHANNELS, BREACH_THIRDS
from .config import MIN_DETECTED_DEFENDERS
from .load import load_meta, match_ids
from .breaches import WINDOW
from .patterns import RULE, steady_lines

BLOCKS = ("low_block", "medium_block")
LOW_BANDS = [-np.inf, 4, 6, 8, np.inf]
LOW_BAND_NAMES = ["4 m or less", "4-6 m", "6-8 m", "over 8 m"]
FPS_KEPT = 5                      # block_frames keeps every 2nd tracking frame (10 fps)


def match_info() -> pd.DataFrame:
    """One row per (match, team): team name, opponent, home/away, date."""
    rows = []
    for m in match_ids():
        meta = load_meta(m)
        h, a = meta["home_team"], meta["away_team"]
        date = meta["date_time"][:10]
        for t, o, ha in ((h, a, "home"), (a, h, "away")):
            rows.append({"match_id": m, "team_id": t["id"], "team": t["short_name"],
                         "opponent_id": o["id"], "opponent": o["short_name"], "venue": ha, "date": date})
    return pd.DataFrame(rows)


def well_observed(frames: pd.DataFrame) -> pd.DataFrame:
    f = frames[frames.n_detected >= MIN_DETECTED_DEFENDERS].copy()
    f["above_rule"] = f.back_mid_gap > f.block_type.map(RULE)
    f["low_band"] = pd.cut(f.back_mid_gap, LOW_BANDS, labels=LOW_BAND_NAMES)
    return f


def central_balls(rec: pd.DataFrame, info: pd.DataFrame) -> pd.DataFrame:
    """Central receptions against the block with a measured gap, labelled with the defending team."""
    c = rec[rec.channel_start.isin(BREACH_CHANNELS) & rec.third_start.isin(BREACH_THIRDS)
            & rec.back_mid_gap.notna()].copy()
    opp = info.set_index(["match_id", "team_id"]).opponent_id
    c["defending_team_id"] = opp.loc[list(zip(c.match_id, c.team_id))].to_numpy()
    c["above_rule"] = c.back_mid_gap > c.block_type.map(RULE)
    c["low_band"] = pd.cut(c.back_mid_gap, LOW_BANDS, labels=LOW_BAND_NAMES)
    return c


def spacing_summary(f: pd.DataFrame, by_team: bool = True) -> pd.DataFrame:
    """Minutes in each block, share of that time above the rule, typical (median) gap."""
    keys = (["defending_team_id"] if by_team else []) + ["block_type"]
    return f.groupby(keys).agg(matches=("match_id", "nunique"),
                               minutes=("frame", lambda s: len(s) / FPS_KEPT / 60),
                               above_rule=("above_rule", "mean"),
                               typical_gap=("back_mid_gap", "median"))


def low_band_shares(f: pd.DataFrame, by_team: bool = True) -> pd.DataFrame:
    """Share of low-block time in each gap band."""
    lb = f[f.block_type == "low_block"]
    if not by_team:
        return lb.low_band.value_counts(normalize=True).reindex(LOW_BAND_NAMES).to_frame("league").T
    return pd.crosstab(lb.defending_team_id, lb.low_band, normalize="index").reindex(columns=LOW_BAND_NAMES)


def inside_rates(c: pd.DataFrame) -> pd.DataFrame:
    """League: how often a central ball is received inside the block, within vs above the rule."""
    return (c.groupby(["block_type", "third_start", "above_rule"]).breach.agg(balls="size", inside="mean")
            .reset_index())


def low_band_inside(c: pd.DataFrame) -> pd.DataFrame:
    """League: inside rate by low-block gap band, per third (the 'every metre counts' table)."""
    lc = c[c.block_type == "low_block"]
    return lc.groupby(["third_start", "low_band"], observed=True).breach.agg(balls="size", inside="mean")


def clips(c: pd.DataFrame, info: pd.DataFrame, frames: pd.DataFrame, team_id: int, n: int = 6) -> pd.DataFrame:
    """Moments worth watching: central balls received inside the block while the gap broke the rule.

    Only moments where the lines kept the same players in the rule's window (1-2 s before), so the
    gap isn't an artefact of re-labelling. Shots first, then the widest gaps; one reception per
    move and at most two per match so the list covers several games.
    """
    k = c[(c.defending_team_id == team_id) & c.breach & c.above_rule].copy()
    k = k[steady_lines(k, frames, WINDOW).eq(True)]
    # One reception per move: drop receptions within 15 s of an earlier kept one in the same match
    k = k.sort_values(["match_id", "frame_start"])
    k = k[k.groupby("match_id").frame_start.diff().fillna(1e9) > 150]
    k = k.sort_values(["lead_to_shot", "back_mid_gap"], ascending=[False, False])
    k = k.groupby("match_id").head(2).head(n)
    i = info.set_index(["match_id", "team_id"])
    k["vs"] = [i.loc[(m, team_id)].opponent for m in k.match_id]
    k["venue"] = [i.loc[(m, team_id)].venue for m in k.match_id]
    k["date"] = [i.loc[(m, team_id)].date for m in k.match_id]
    return k[["match_id", "date", "vs", "venue", "period", "time_start", "block_type", "player_name",
              "third_start", "back_mid_gap", "lead_to_shot", "lead_to_goal"]]
