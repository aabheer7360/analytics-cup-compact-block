"""Who opened the gap between the lines? Two named patterns for coaches.

For central receptions where the gap between the back line and midfield line broke the spacing
rule (log Step 11), compare the lines' average depth in an EARLIER window (3-4 s before the
reception) with the rule's window (1-2 s before). Depth is x in the turned pitch: larger x =
closer to the defending team's own goal.

- **Back line drops off:** the gap grew by at least GREW_BY metres, mostly because the back line
  moved towards its own goal.
- **Midfield steps out:** the gap grew by at least GREW_BY metres, mostly because the midfield
  line moved forward (away from its own goal).
- **Already open:** the gap broke the rule but hadn't grown by GREW_BY: it was loose already.
- **Lines re-labelled:** the number of players in the back or midfield line changed during the
  3 s (e.g. the whole team sprinting back and front players being counted as midfield). The gap
  change is then partly an artefact of the labels, so these cases are left out (decided 12 Dec,
  log Step 14).
"""
import numpy as np
import pandas as pd

from .breaches import BREACH_CHANNELS, BREACH_THIRDS, gaps_before
from .config import MIN_DETECTED_DEFENDERS

# The spacing rule (log Step 11): back_mid_gap above this counts as "too open".
RULE = {"low_block": 4.0, "medium_block": 11.0}
EARLIER = (-40, -30)        # 4 s to 3 s before the reception (tracking frames)
GREW_BY = 2.0               # metres the gap must have grown to count as "opened"

DROPS, STEPS, OPEN = "back line drops off", "midfield steps out", "already open"
RELABELLED = "lines re-labelled"


def steady_lines(rec: pd.DataFrame, frames: pd.DataFrame, window: tuple[int, int],
                 min_detected: int = MIN_DETECTED_DEFENDERS) -> pd.Series:
    """True when the back and midfield lines kept the same number of players over the window
    (well-observed frames only). NaN when there are no such frames."""
    f = frames[frames.n_detected >= min_detected]
    groups = {k: g.sort_values("frame") for k, g in f.groupby(["match_id", "attacking_team_id"])}
    out = []
    for r in rec.itertuples():
        g = groups.get((r.match_id, r.team_id))
        if g is None:
            out.append(np.nan)
            continue
        fr = g.frame.to_numpy()
        w = g.iloc[np.searchsorted(fr, r.frame_start + window[0]):
                   np.searchsorted(fr, r.frame_start + window[1], side="right")]
        out.append(np.nan if w.empty else bool(w.back_n.nunique() == 1 and w.mid_n.nunique() == 1))
    return pd.Series(out, index=rec.index, dtype="object")


def classify(rec: pd.DataFrame, frames: pd.DataFrame) -> pd.DataFrame:
    """Central receptions that broke the rule, with the pattern that opened the gap."""
    c = rec[rec.channel_start.isin(BREACH_CHANNELS) & rec.third_start.isin(BREACH_THIRDS)
            & rec.back_mid_gap.notna()].copy()
    c["rule_m"] = c.block_type.map(RULE)
    c = c[c.back_mid_gap > c.rule_m]
    c = gaps_before(c, frames, cols=["back_x", "mid_x"], suffix="_late")      # 2-1 s before
    c = gaps_before(c, frames, window=EARLIER, cols=["back_x", "mid_x", "back_mid_gap"], suffix="_early")
    c = c.drop(columns=[k for k in c.columns if k.startswith("n_frames_before_")])
    c["back_moved"] = c.back_x_late - c.back_x_early          # + = back line dropped towards own goal
    c["mid_moved"] = c.mid_x_early - c.mid_x_late             # + = midfield stepped forward
    c["gap_grew"] = c.back_mid_gap - c.back_mid_gap_early
    c["steady"] = steady_lines(c, frames, (EARLIER[0], -10))
    c["pattern"] = np.select(
        [c.back_x_early.isna(),
         c.steady.ne(True),
         c.gap_grew < GREW_BY,
         c.back_moved >= c.mid_moved],
        ["unknown", RELABELLED, OPEN, DROPS], STEPS)
    return c.reset_index(drop=True)
