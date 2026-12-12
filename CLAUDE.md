# CLAUDE.md — briefing for Claude Code sessions

Read this first, then `docs/PROJECT_LOG.md` (full step-by-step history) and `docs/DATA_REFERENCE.md` (what the data contains). This project was started in a claude.ai chat on 19–20 Nov 2026 and continues here.

## The project

**Owner:** Aabheer (GitHub `aabheer7360`). Former youth football coach (6 years), economics/data-analytics background, comfortable with Python. Wants to build a football-analytics portfolio and contacts in UK/European football data companies.

**Entry:** SkillCorner / PySport **Analytics Cup 2.0**, Paris edition. Repo: `aabheer7360/analytics-cup-compact-block` (public, MIT).

**Question — "Compact, but vulnerable?"** When a defensive block (medium or low) is compact, how do attackers still get the ball inside it centrally, and what simple spacing rules can coaches use to prevent it?

**What matters most to Aabheer:** findings that coaches and non-data staff can actually use. Not "the optimal way to defend", but simple rules (e.g. "past X m between the lines, breaches double"), named patterns in coaching language, and a per-team report with clip timestamps.

## How Aabheer wants to work (important)

- **Go slowly and explain.** He wants to understand every step, not just receive results.
- **Discuss before changing things.** Propose changes to method or code and agree them before making them.
- **Log every step** in `docs/PROJECT_LOG.md`: what was done, why, how the measures were built and used. Include what went wrong and anything sketchy (⚠️) and open decisions (🟡). No line-by-line code explanation needed.
- **Keep everything organised in this folder** (`D:\Analytics Cup 2.0`). Code, figures and docs all live here.
- **Notebooks for understanding, `src/` for reusable code.** One notebook per stage in `notebooks/` that walks through the step with text, tables and pictures, calling functions from `src/compact_block/` rather than copying them.
- He is the football expert: ask him to judge definitions, pictures and pattern names. He writes and voices the README and the video.
- Plain language, exact numbers, say clearly when something is uncertain. Never claim something was done or verified when it wasn't.

## Competition facts

**Checked against the official 2.0 page on 11 Dec 2026** (pysport.org/analytics-cup/editions/analytics-cup2, sections Dates, Competition, Rules, FAQ; log Step 12). The older page pysport.org/analytics-cup/rules is for edition 1.0 and does not apply.

- **Deadline 18 Dec 2026**; submit at submissions.analytics-cup.org. Signups are **closed**: only registered participants can submit. Individual or pair. Europe region final: **Paris, 17 Feb 2027**, in person, travel not reimbursed (each of 6 finalists gets €500). Finalists announced 8 Jan 2027.
- **Theme (optional):** "Football: Defensive Positioning" (team shape, spacing, pressure, **compactness**, …). Our project fits it. No fixed tracks or templates in 2.0.
- **Data:** only the SkillCorner data provided for the event (github.com/SkillCorner/opendata = what we use) and/or prior Analytics Cups. Any other data = immediate disqualification.
- **Submission = three things:**
  1. **YouTube video, max 3 minutes** (not 1), presented and voiced by the participant: what, why, how, implications and open-source potential.
  2. **Public GitHub repo**, everything except the data, open-source licence, **must include a `LICENSE.md` file**, must **work out of the box** (not running = disqualification).
  3. **README.md ≤ 1,000 words, ≤ 2 figures/tables in total**, in the participant's own words, aligned with the video, with instructions to reproduce in a clean environment.
- No proprietary software (no Excel/Tableau/PowerBI). Pre-existing libraries fine if licensed and disclosed. Substantial new work made for the Cup.
- **Judging, 20% each:** relevance, methodology, originality, communication, open-source potential.
- No rule found on AI-assisted code or writing; README must be in the participant's own words.

## Plan (about 6 hours a week)

| Week | Stage | Status |
|---|---|---|
| 1 (to 26 Nov) | Measure the block frame by frame from tracking | **Done** (code, checks, notebook 01 all 7 parts). Running ~1 week late |
| 2 (11 Dec) | Spacing rule: `back_mid_gap` > 4 m low / > 11 m medium (log Steps 10–11) | **Done** |
| 3 (12 Dec) | Back line drops off / midfield steps out (`patterns.py`, log Step 13): rare; gaps mostly **already open**. Report leads with "set too wide" | **Done** |
| 4 (12–18 Dec) | Coach report **done** (`reports/`, log Step 14); README; video script | In progress |

## Where things stand (12 Dec 2026)

**Done**
- Topic chosen (Idea A) after testing it against "dangerous runs left unused" (Idea B, dropped: SkillCorner already publishes those counts). Tests in `exploration/`.
- Week 1 code: `src/compact_block/` measures the defending team's shape 5 times a second in every medium/low-block moment of all 20 matches → `outputs/cache/block_frames.parquet` (193,663 rows after the half-time fix; 57% well observed).
- Docs: `docs/PROJECT_LOG.md`, `docs/DATA_REFERENCE.md`, README with folder layout.

**Next steps, in order**
0. ✅ Handover files committed and pushed (20 Nov).
1. ✅ Set up on this PC; build reproduces 193,920 frames, 57% well observed, identical medians (pandas 3.1.1). Windows UTF-8 bug fixed.
2. ✅ `notebooks/01_measure_block.ipynb` all 7 parts (3 Dec, log Step 9). Aabheer's answers to its 3 closing questions still to collect. Builder script lives only in the session scratchpad; edit the notebook directly from now on.
   - ✅ Back line checked against tracking (`scripts/check_back_line.py`); one correction (Payne, 1899585) in `src/compact_block/back_line_corrections.csv`.
3. ✅ Open decisions settled (1 Dec, log Steps 6–7).
4. ✅ Camera-filter bias tested (log Step 8): gaps barely affected, depth/area strongly biased. Rule uses gaps only (decided 2 Dec).
5. **Week 2 in progress** (log Step 10): `breaches.py`, `scripts/build_receptions.py` → `outputs/cache/receptions.parquet`. Rule uses central receptions only, pass receptions only (decided 11 Dec). ✅ Tested (log Step 11, `scripts/test_spacing_rule.py`): `back_mid_gap` holds up best. Low block > 4 m: central final-third balls inside 45% → 66%; medium block > 11 m: 27% → 40% (middle third). Held-out +26% / +16%. ✅ Rules confirmed 11 Dec. ✅ Competition rules rechecked (log Step 12). ✅ Week 3 done (log Step 13): patterns rare, gaps mostly already open. Report decisions (12 Dec): per team lead with % of block time above the rule + inside rate then; patterns as league-wide clip examples; low block shown in bands (≤4, 4–6, 6–8, >8 m). ✅ Coach report built (log Step 14): `scripts/build_team_reports.py` → `reports/`. Patterns now need steady lines (relabelling artefact found; already open 96% low / 91% medium). ✅ README plan + 2 candidate figures (log Step 15, `docs/README_PLAN.md`; ⚠️ tables count towards the 2). ✅ `scripts/run_all.py` passes from a fresh clone + fresh venv, outputs identical (log Step 16). **Next: Aabheer picks figures and writes README; video script (≤3 min); rerun fresh test on final commit.** Aabheer confirmed he is registered (Europe, Football). `LICENSE` renamed to `LICENSE.md` (rule).

**Open decisions (ask Aabheer)**
- ✅ Gap measure: test **both** `screen_gap` and `back_mid_gap` in Week 2; keep whichever separates breach from non-breach moments more clearly (decided 1 Dec). Result (11 Dec): `back_mid_gap` wins (log Step 11); ✅ confirmed with both rules (low > 4 m, medium > 11 m).
- ✅ **Breach definition** kept: player possession starting `inside_defensive_shape_start == True`, channel `center` / `half_space_left` / `half_space_right`, `middle_third` or `attacking_third`. SkillCorner's shape = convex hull of the whole defending team; checked against tracking it's always in front of the back line, never behind (log Step 7). Centre = |y| < 9.2 m, half-spaces to ±20.2 m, thirds = 35 m bands.
- ✅ Camera filter: keep **8 of 10**; in Week 2 check results at 7 and 9 (decided 1 Dec).
- ✅ Block moments: medium + low only (decided 1 Dec).
- 🟡 Perth 1925299 after frame 51240: back three with wingers as wing-backs, counted as 3-3-4 (~1% of moments). Treat wingers-as-wing-backs as back line? Also `check_back_line.py` misses subs playing as 4th/5th defender (log Step 9).

**Known risks**
- ⚠️ Camera filter biases **depth and area** (front players lost off camera; kept blocks look 1–2 m shorter, and depth falls ~10 m from 8 to 10 on camera in low blocks). Gaps move ≤ 0.3 m. So: never use depth/area in the rule (log Step 8).
- ⚠️ The filter also changes the **mix**: 74% of low-block moments are well observed vs 48% of medium-block (low ahead in 20/20 matches). Analyse medium and low blocks separately, never pooled.
- ⚠️ Frames are not independent (5 per second from the same spell). Use phase or match as the unit; hold out whole matches for testing.
- ⚠️ Team coverage is uneven: Auckland 7 matches, Newcastle 1.
- ⚠️ SkillCorner gives one position per player per match (no per-half data exists); switches without a substitution are missed. Checked against tracking: 9 of 948 player-halves flagged, 1 corrected (Payne), the rest left (≈9.8% of well-observed moments are in flagged team-halves). Always three lines, so 4-1-4-1 shapes get squeezed. Width is set by the two widest players.
- ⚠️ The 26% → 50% breach pattern from topic selection is partly built in (a looser block has more space by definition) and mixed up with pitch location.

## Technical notes and pitfalls

- **Data:** `python scripts/download_data.py` puts SkillCorner open data (commit `4340d27`, 20 A-League 2024/25 matches, ~1.9 GB) in `data/matches/`. Tracking files are Git LFS objects fetched from `media.githubusercontent.com` and checked against their SHA-256. `data/` is git-ignored. Path override: `SKILLCORNER_DATA` environment variable.
- **Join events on `(match_id, event_id)`**; event IDs repeat across matches (a bug we hit).
- **Boolean columns contain NaN.** Compare with `.eq(True)`; `any()` on object columns counts NaN as true (a bug we hit).
- **Half-time:** 17 block phases run across half-time; `frames.py` skips frames not in the phase's own half, or they'd be turned the wrong way (a bug we hit).
- **Orientation:** each phase has `attacking_side`; `block.orient()` rotates tracking so attack is left to right and the defending goal is at +x. Event coordinates already follow this convention.
- **Back line** = `load.back_line_players()`: players whose position in that match is LB/RB/CB/LCB/RCB/LWB/RWB, plus hand-checked fixes from `src/compact_block/back_line_corrections.csv`; the others are split by depth into midfield and front lines (`block.assign_lines`). Depth-only splitting mislabelled shifted blocks (a bug we fixed).
- `is_detected` is per player per frame; hollow dots in our pictures = estimated positions.
- Tracking line format starts `{"frame": N,`; `load.iter_tracking` uses this to skip unneeded frames quickly. One match builds in about 6 seconds.
- Code needs **Python 3.10+** (uses `X | None` type hints).
- If git shows every file as modified with mode changes only, that came from copying files across; on Windows `git config core.fileMode false` hides it.

## Setup on Windows (first session)

```powershell
cd "D:\Analytics Cup 2.0"
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt jupyter
python scripts\download_data.py
python scripts\build_block_frames.py
```

**GitHub:** the claude.ai cloud session could not push (the Claude GitHub App wasn't installed). The local commits `40a1b17` and `bbc51ba` (plus later ones) exist only in this folder until pushed. From this PC, push with Aabheer's own git login: `git push origin main`.

## Related

- claude.ai project "Football Data Outreach" holds `PROJECT_HANDOFF.md` (wider career/outreach context and October notes) and the data reference doc. The outreach work and a separate "2–0 lead" study are out of scope here.
