"""Write the one-page coach report for each team, plus a league page of pattern examples.

Usage: python scripts/build_team_reports.py
Needs:  outputs/cache/block_frames.parquet and outputs/cache/receptions.parquet
Output: reports/<team>.md, reports/figures/<team>.png, reports/README.md (index),
        reports/patterns.md (league-wide examples of the two patterns)
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from compact_block import patterns, report
from compact_block.config import OUTPUT_DIR, REPO_ROOT

OUT = REPO_ROOT / "reports"
FIG = OUT / "figures"
FIG.mkdir(parents=True, exist_ok=True)
BLOCK_NAME = {"low_block": "Low block", "medium_block": "Medium block"}
THIRD_NAME = {"attacking_third": "final third", "middle_third": "middle third"}
TEAM_C, LEAGUE_C = "#c0392b", "#b0b4b8"


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def pct(x: float) -> str:
    return "–" if pd.isna(x) else f"{x:.0%}"


def figure(team: str, bands_team: pd.Series, bands_league: pd.Series, med_team: float, med_league: float,
           path: Path) -> None:
    fig, (a, b) = plt.subplots(1, 2, figsize=(9, 2.6), gridspec_kw={"width_ratios": [3, 1.3]})
    x = range(len(report.LOW_BAND_NAMES))
    a.bar([i - 0.2 for i in x], bands_league.values * 100, 0.4, color=LEAGUE_C, label="League")
    a.bar([i + 0.2 for i in x], bands_team.values * 100, 0.4, color=TEAM_C, label=team)
    a.set_xticks(list(x), report.LOW_BAND_NAMES)
    a.set_title("Low block: time spent at each gap between the lines", fontsize=10, loc="left")
    a.set_ylabel("% of low-block time")
    a.axvline(0.5, color="#555", lw=1, ls="--")
    a.text(0.55, a.get_ylim()[1] * 0.92, "rule: 4 m", fontsize=8, color="#555")
    a.legend(frameon=False, fontsize=8)
    b.bar([0, 1], [med_league * 100, med_team * 100], color=[LEAGUE_C, TEAM_C])
    b.set_xticks([0, 1], ["League", team])
    b.set_title("Medium block: time\nwith gap over 11 m", fontsize=10, loc="left")
    b.set_ylabel("% of medium-block time")
    for ax in (a, b):
        ax.spines[["top", "right"]].set_visible(False)
        ax.tick_params(labelsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)


def clip_table(k: pd.DataFrame) -> str:
    if k.empty:
        return "_No central balls received inside the block while the gap broke the rule._\n"
    lines = ["| Match | Half | Clock | Block | Received by | Where | Gap 1–2 s before | Outcome |",
             "|---|---|---|---|---|---|---|---|"]
    for r in k.itertuples():
        out = "goal" if r.lead_to_goal else "shot" if r.lead_to_shot else "–"
        lines.append(f"| vs {r.vs} ({r.venue}, {r.date}) | {r.period} | {r.time_start[:5]} | "
                     f"{BLOCK_NAME[r.block_type]} | {r.player_name} | {THIRD_NAME[r.third_start]} | "
                     f"{r.back_mid_gap:.1f} m | {out} |")
    return "\n".join(lines) + "\n"


def main() -> None:
    frames = pd.read_parquet(OUTPUT_DIR / "cache" / "block_frames.parquet")
    rec = pd.read_parquet(OUTPUT_DIR / "cache" / "receptions.parquet")
    info = report.match_info()
    names = info.drop_duplicates("team_id").set_index("team_id").team
    f = report.well_observed(frames)
    c = report.central_balls(rec, info)

    team_sp = report.spacing_summary(f)
    league_sp = report.spacing_summary(f, by_team=False)
    bands = report.low_band_shares(f)
    bands_lg = report.low_band_shares(f, by_team=False).iloc[0]
    rates = report.inside_rates(c).set_index(["block_type", "third_start", "above_rule"])
    band_in = report.low_band_inside(c)

    # League cost lines, shared by every page
    def r(bt, third, above):
        return rates.loc[(bt, third, above), "inside"]
    cost = (
        f"- **Low block**, ball received centrally in the final third: inside the block "
        f"**{pct(r('low_block', 'attacking_third', False))}** of the time with the lines within 4 m, "
        f"**{pct(r('low_block', 'attacking_third', True))}** when further apart.\n"
        f"- **Medium block**, ball received centrally in the middle third: inside the block "
        f"**{pct(r('medium_block', 'middle_third', False))}** within 11 m, "
        f"**{pct(r('medium_block', 'middle_third', True))}** when further apart.\n")
    fb = band_in.loc["attacking_third"]
    every_metre = " → ".join(f"{b}: {fb.loc[b, 'inside']:.0%}" for b in report.LOW_BAND_NAMES)

    index = ["# Coach reports: compact, but vulnerable?\n",
             "One page per team. A-League 2024/25, SkillCorner open data (20 matches). "
             "Teams appear in different numbers of matches.\n",
             "| Team | Matches | Low block: time over 4 m | Medium block: time over 11 m |",
             "|---|---|---|---|"]

    for team_id in sorted(names.index, key=lambda t: names[t]):
        team = names[team_id]
        s = team_sp.loc[team_id]
        n_matches = info[info.team_id == team_id].match_id.nunique()
        low = s.loc["low_block"] if "low_block" in s.index else None
        med = s.loc["medium_block"] if "medium_block" in s.index else None
        lg_low, lg_med = league_sp.loc["low_block"], league_sp.loc["medium_block"]
        tc = c[c.defending_team_id == team_id]

        figure(team, bands.loc[team_id], bands_lg, med.above_rule, lg_med.above_rule, FIG / f"{slug(team)}.png")

        rows = []
        for bt, sp, lg in (("low_block", low, lg_low), ("medium_block", med, lg_med)):
            balls = tc[tc.block_type == bt]
            rows.append(f"| {BLOCK_NAME[bt]} | {sp.minutes:.0f} min | **{pct(sp.above_rule)}** "
                        f"(league {pct(lg.above_rule)}) | {sp.typical_gap:.1f} m (league {lg.typical_gap:.1f} m) | "
                        f"{len(balls)} | {pct(balls.breach.mean())} (league "
                        f"{pct(c[c.block_type == bt].breach.mean())}) |")

        page = f"""# {team}: compact, but vulnerable?

_{n_matches} match{'es' if n_matches > 1 else ''} in the SkillCorner open data (A-League 2024/25). Only moments when at least 8 of the 10 outfield defenders were on camera count._

## The rule
Keep the **back line and the midfield line close** when the block is set:
- **Low block: within 4 m.**
- **Medium block: within 11 m.**

Past these distances, balls played centrally get received **inside** the block much more often (league, all 20 matches):
{cost}
Low block, every metre counts (central balls received inside the block, final third): {every_metre}.

## How often {team} broke it

| Block | Time in block | Time with lines too far apart | Typical gap | Central balls faced | Received inside |
|---|---|---|---|---|---|
{chr(10).join(rows)}

![{team} spacing](figures/{slug(team)}.png)

## Moments to watch
Central balls received **inside** the block while the gap between the lines was over the rule (shots first). Clock = match clock.

{clip_table(report.clips(c, info, frames, team_id))}
_Small numbers: one team's matches are a small sample, and each team faced different opponents. Read the team columns as a guide, the league columns as the evidence._
"""
        (OUT / f"{slug(team)}.md").write_text(page, encoding="utf-8")
        index.append(f"| [{team}]({slug(team)}.md) | {n_matches} | {pct(low.above_rule)} | {pct(med.above_rule)} |")
        print(f"wrote reports/{slug(team)}.md")

    index.append(f"| **League** | 20 | {pct(lg_low.above_rule)} | {pct(lg_med.above_rule)} |")
    index.append("\nHow the gaps were opened (league-wide examples): [patterns.md](patterns.md)")
    (OUT / "README.md").write_text("\n".join(index) + "\n", encoding="utf-8")

    # League page: the two named patterns, best examples
    p = patterns.classify(rec, frames)
    p = p.merge(info[["match_id", "team_id", "opponent", "team", "date"]], on=["match_id", "team_id"])
    known = p[p.pattern.isin([patterns.OPEN, patterns.DROPS, patterns.STEPS])]
    share = known.groupby("block_type").pattern.value_counts(normalize=True)
    lines = ["# How the gap opened: two patterns (league-wide)\n",
             "For central balls received while the lines were too far apart, we compared the lines 3–4 s "
             "before with 1–2 s before. Most of the time the gap was **already open**: low block "
             f"{share['low_block'][patterns.OPEN]:.0%}, medium block {share['medium_block'][patterns.OPEN]:.0%} "
             f"of {len(known)} cases where the lines kept the same players throughout. "
             "When it was pulled open, one of two things happened:\n"]
    for pat, col, what in ((patterns.DROPS, "back_moved", "back line dropped"),
                           (patterns.STEPS, "mid_moved", "midfield stepped up")):
        k = p[(p.pattern == pat) & p.breach].sort_values(["lead_to_shot", col], ascending=[False, False])
        k = k.groupby("match_id").head(1).head(6)
        lines += [f"\n## {pat.capitalize()}\n",
                  "| Defending | Attacking | Date | Half | Clock | Block | Received by | Gap grew | " + what + " |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for r in k.itertuples():
            lines.append(f"| {r.opponent} | {r.team} | {r.date} | {r.period} | {r.time_start[:5]} | "
                         f"{BLOCK_NAME[r.block_type]} | {r.player_name} | {r.gap_grew:.1f} m | "
                         f"{getattr(r, col):.1f} m |")
    (OUT / "patterns.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("wrote reports/README.md and reports/patterns.md")


if __name__ == "__main__":
    main()
