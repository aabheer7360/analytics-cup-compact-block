# README plan (for Aabheer to write from)

The README must be **in your own words** (competition rule), so this file gives the structure, the facts and the numbers, not finished prose. The one exception is the "Run it" section at the bottom, which is technical and can be used as it is.

## Rules the README must meet (official 2.0 page, checked 11 Dec)

- **At most 1,000 words.**
- **At most 2 figures or tables *in total*.** ⚠️ Any markdown table counts, so the current README's folder and measures tables have to go (use short lists instead), and the team index table can't go in. Link to `reports/README.md` instead.
- Must line up with the 3-minute video: **what, why, how, implications, open-source potential.**
- Must say how to run it in a **clean environment**.
- Pre-existing libraries must be **disclosed** (pandas, numpy, scipy, matplotlib, mplsoccer, pyarrow).

## Suggested structure and word budget (≈ 950 words)

| Section | Words | What goes in it |
|---|---|---|
| Title + one-line answer | 40 | "Compact, but vulnerable?" plus the headline: *keep the back line and midfield within 4 m (low block) / 11 m (medium); past that, central balls get received inside the block far more often, and the gap is usually set too wide from the start, not torn open.* |
| 1. The question (what) | 90 | Medium/low blocks; how attackers still receive centrally *inside* the block. |
| 2. Why it matters | 100 | Your coaching angle: coaches talk about "staying compact" but rarely have a number; a simple distance they can train and check. Fits the 2.0 theme (Defensive Positioning: spacing, compactness). |
| 3. How (method) | 260 | See "Method in brief" below. |
| 4. What we found | 200 | Figure 1 + the four headline numbers + "already open". |
| 5. What a coach gets | 110 | One page per team (`reports/`): how often they broke the rule, what it cost, 2–6 moments to watch with match clock. |
| 6. Limits (be honest) | 90 | See "Limitations" below; pick 3–4. |
| 7. Open source / reuse | 60 | The code measures any SkillCorner match; thresholds re-estimated on new data with one script; the report regenerates per team. Ideas: package as a kloppy/databallpy add-on, other leagues, live tagging. |
| Run it | ~80 | Use the block at the bottom. |

## Method in brief (facts to put in your words)

1. **Data:** SkillCorner open data, A-League 2024/25, 20 matches. Tracking (10 frames/s), dynamic events, phases of play. Nothing else.
2. **Block moments:** SkillCorner's phase labels: the defending team is in a **medium or low block**. 5 frames a second, attack always turned to go left to right.
3. **Camera filter:** a moment counts only if **at least 8 of the 10 outfield defenders are on camera** (the others are estimated). We checked that this barely moves the gaps (≤ 0.3 m), but it biases depth and area, so only gaps are used.
4. **Lines:** the back line comes from player positions (full-backs, centre-backs, wing-backs, one hand-checked correction). The rest are split by depth into midfield and front lines.
5. **Gap between the lines (`back_mid_gap`):** average depth of the back line minus average depth of the midfield line. It beat the alternative (back line to the two deepest players in front of it).
6. **Breach (what we're trying to prevent):** a pass received **inside the defending team's shape** (SkillCorner's flag; checked against tracking: 99% agreement, never behind the back line), centrally or in a half-space, in the middle or final third.
7. **Test:** for each central pass reception, the gap 1–2 seconds earlier. Threshold chosen on 14 matches, then checked on 6 **held-out** matches. Uncertainty from re-sampling whole matches (2,000 times). Repeated with 7 and 9 defenders on camera.
8. **Patterns:** for rule-breaking moments, compare the lines 3–4 s before with 1–2 s before: did the back line drop off, the midfield step out, or was the gap already open? Only moments where the lines kept the same players.

## Numbers to use (all from the log)

**The rule (log Step 11)**

- **Low block, more than 4 m:** central balls in the final third received inside the block **45% → 66%**. Effect +24% (train), **+26% on held-out matches**, 95% range +17% to +32%.
- **Medium block, more than 11 m:** central balls in the middle third received inside the block **27% → 40%**. Effect +19% (train), **+16% held-out**, 95% range +13% to +23%.
- Same direction with 7 or 9 defenders on camera.
- **Every metre counts** (low block, final third): **45%** (≤ 4 m) → **60%** (4–6 m) → **62%** (6–8 m) → **72%** (> 8 m).

**How often teams break it (log Step 14)**

- **Low blocks spend 81% of their time over 4 m** (team range 63–94%).
- **Medium blocks spend 31% of their time over 11 m** (team range 15–42%).

**Who opened it (log Steps 13–14)**

- With steady lines, the gap was **already open 3–4 s earlier in 96% (low) / 91% (medium)** of cases.
- Back line dropping off or midfield stepping out: about 2–6% each.

**Size of the data**

- 20 matches, 13 teams (1–7 matches each).
- 9,230 pass receptions against a block; 2,402 central ones with a measured gap.

## Limitations (pick 3–4)

- **Correlation, not proof:** a looser block has more space by definition. We hold pitch zone fixed, but the opponent's quality and the game state aren't controlled.
- **One season, one league, 20 matches.** Teams appear in 1–7 matches against different opponents, so team pages are a guide, not a ranking.
- **Camera:** about 43% of block moments are dropped because defenders are off camera. Low blocks are better observed than medium ones, which is why they're always analysed separately.
- **Three lines only.** A 4-1-4-1 is squeezed into three lines. Players are sometimes re-labelled between lines when the whole team sprints back (found and filtered for the patterns).
- **Positions:** SkillCorner gives one position per player per match; one wrong label corrected by hand.

## Figures (choose at most two, and then no tables)

- **Figure 1: the rule** (`outputs/figures/readme_rule.png`). Low-block bands and the medium-block before/after. Recommended: this is the evidence.
- **Figure 2: what it looks like** (`outputs/figures/readme_pitch.png`). Auckland FC tight (2.9 m, vs CC Mariners) next to too wide (11.9 m, away at Western Sydney, 2 s before a central ball that led to a shot). Recommended: a coach understands it at a glance.

Both are made by `python scripts/make_readme_figures.py`.

## Run it (draft, technical, can be used as is)

```bash
# Python 3.10 or newer
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python scripts/download_data.py       # SkillCorner open data (~1.9 GB) into data/matches/
python scripts/build_block_frames.py  # measures the block 5 times a second (~2 min)
python scripts/build_receptions.py    # pass receptions + gaps before each
python scripts/test_spacing_rule.py   # the rule test (thresholds, held-out, bootstrap)
python scripts/build_team_reports.py  # coach pages in reports/
python scripts/make_readme_figures.py # the two README figures
```

Libraries used: pandas, numpy, scipy, matplotlib, mplsoccer, pyarrow (see `requirements.txt`). The walkthrough notebook `notebooks/01_measure_block.ipynb` explains the measurement step by step.

🟡 Proposal: add `scripts/run_all.py` that runs all of the above in order, so "works out of the box" is one command, and test it in a fresh folder with a fresh environment before submitting.
