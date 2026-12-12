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
"""
import numpy as np
import pandas as pd

from .breaches import BREACH_CHANNELS, BREACH_THIRDS, gaps_before

# The spacing rule (log Step 11): back_mid_gap above this counts as "too open".
RULE = {"low_block": 4.0, "medium_block": 11.0}
EARLIER = (-40, -30)        # 4 s to 3 s before the reception (tracking frames)
GREW_BY = 2.0               # metres the gap must have grown to count as "opened"

DROPS, STEPS, OPEN = "back line drops off", "midfield steps out", "already open"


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
    c["pattern"] = np.select(
        [c.back_x_early.isna(),
         c.gap_grew < GREW_BY,
         c.back_moved >= c.mid_moved],
        ["unknown", OPEN, DROPS], STEPS)
    return c.reset_index(drop=True)
