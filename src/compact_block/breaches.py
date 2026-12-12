"""Receptions against a block, which of them are breaches, and the block's gaps just before.

A *reception* is a player possession that starts with a pass reception while the other team
defends in a medium or low block. It is a *breach* when it starts inside the defending team's
shape (SkillCorner's convex hull), in the centre or a half-space, in the middle or attacking third
(log Step 7). For each reception we average the block's gaps over a window just before it,
using only well-observed frames from the frame table (block_frames.parquet).
"""
import numpy as np
import pandas as pd

from .config import BLOCK_PHASES, MIN_DETECTED_DEFENDERS
from .load import load_events

BREACH_CHANNELS = ("center", "half_space_left", "half_space_right")
BREACH_THIRDS = ("middle_third", "attacking_third")

# Window before the reception, in tracking frames (10 per second): 2 s to 1 s before.
WINDOW = (-20, -10)
MIN_FRAMES_IN_WINDOW = 3      # of the 5-6 sampled frames, at least this many well observed
GAPS = ["screen_gap", "back_mid_gap", "back_max_gap", "mid_max_gap"]


def receptions(match_id: str) -> pd.DataFrame:
    """Pass receptions by the attacking team during medium/low-block phases, with a breach flag."""
    e = load_events(match_id)
    r = e[e.event_type.eq("player_possession")
          & e.start_type.eq("pass_reception")
          & e.team_out_of_possession_phase_type.isin(BLOCK_PHASES)].copy()
    r["match_id"] = str(match_id)
    r["block_type"] = r.team_out_of_possession_phase_type
    r["breach"] = (r.inside_defensive_shape_start.eq(True)
                   & r.channel_start.isin(BREACH_CHANNELS)
                   & r.third_start.isin(BREACH_THIRDS))
    keep = ["match_id", "event_id", "frame_start", "period", "time_start", "phase_index", "team_id",
            "player_id", "player_name", "block_type", "x_start", "y_start", "channel_start", "third_start",
            "inside_defensive_shape_start", "breach", "lead_to_shot", "lead_to_goal"]
    return r[keep].reset_index(drop=True)


def gaps_before(rec: pd.DataFrame, frames: pd.DataFrame, window: tuple[int, int] = WINDOW,
                min_frames: int = MIN_FRAMES_IN_WINDOW,
                min_detected: int = MIN_DETECTED_DEFENDERS, cols: list[str] = GAPS,
                suffix: str = "") -> pd.DataFrame:
    """Add the defending team's average gaps in the window before each reception.

    Only well-observed frames (>= min_detected defenders on camera) of the same match and the
    same defending team count. Receptions with fewer than `min_frames` such frames get NaN.
    `cols` picks which frame-table columns to average; `suffix` is added to the new column names.
    """
    f = frames[frames.n_detected >= min_detected]
    out, idx = [], []
    for m, rm in rec.groupby("match_id"):
        fm = f[f.match_id == m]
        by_team = {t: g.sort_values("frame") for t, g in fm.groupby("attacking_team_id")}
        for i, r in zip(rm.index, rm.itertuples()):
            g = by_team.get(r.team_id)
            row = {"n_frames_before": 0, **{c: np.nan for c in cols}}
            if g is not None:
                lo, hi = r.frame_start + window[0], r.frame_start + window[1]
                fr = g.frame.to_numpy()
                w = g.iloc[np.searchsorted(fr, lo):np.searchsorted(fr, hi, side="right")]
                row["n_frames_before"] = len(w)
                if len(w) >= min_frames:
                    row.update(w[cols].mean().to_dict())
            out.append(row)
            idx.append(i)
    new = pd.DataFrame(out, index=idx).reindex(rec.index).add_suffix(suffix)
    return pd.concat([rec, new], axis=1)
