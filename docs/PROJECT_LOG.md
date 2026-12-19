# Project log — Compact, but vulnerable?

A plain-language record of each step: what we did, why, how the measures were built, and what might be wrong. Newest step at the bottom. Code details live in the code; this file is for understanding and decisions.

**Status markers:** ✅ done · 🟡 open question · ⚠️ possible problem

---

## Step 0 — Setup (19 Nov 2026)

**What:** downloaded the SkillCorner open data and installed the Python tools.

- Data: [SkillCorner/opendata](https://github.com/SkillCorner/opendata), version `4340d27` (the same version inspected in October).
- 20 matches; each has four files (match sheet, tracking, events, phases). See `docs/DATA_REFERENCE.md`.
- Tracking files are large (1.8 GB in total) and stored separately on GitHub. All 20 were downloaded and checked against their published checksums.
- Competition deadline: 18 December 2026. Only SkillCorner data may be used.

---

## Step 1 — Choosing the topic (19 Nov)

**Question:** which of two ideas is stronger?
- **A.** "Compact, but vulnerable?": how attackers still get inside a compact block.
- **B.** "Dangerous runs left unused": which threatening runs teammates ignore.

**How:** quick tests on the event data for all 20 matches (scripts in `exploration/`).

**Idea A test.** We took every medium- and low-block phase (3,737 usable). Compactness was SkillCorner's own width × length of the defending team at the start of each phase. We asked whether the attackers got a player on the ball *inside the defensive shape*, in the centre or half-spaces, in the middle or final third (our working definition of a **breach**).

| Medium block, by compactness | Most compact | 2 | 3 | Least compact |
|---|---|---|---|---|
| Phases with a breach | 26% | 41% | 45% | 50% |

Compact blocks were breached about half as often, but still about a quarter of the time. They did not concede fewer shots or breaks of the last line.

**Idea B test.** 18% of passes had a "dangerous" receiver available; 57% of those went to one. Dangerous runs were picked slightly less often than other runs (38% vs 41%).

**Decision:** Idea A. SkillCorner already publishes targeted/received/dangerous run counts per player, so B would be hard to make original. A needs frame-by-frame measurement from tracking, which nobody publishes, and it fits the "Defensive Positioning" theme other entrants mention.

**What went wrong along the way:**
- ⚠️ *Bug 1, fixed.* Missing values were counted as "dangerous". In pandas, an empty cell can count as true when you ask "is any value true?". This made it look as if 96% of passes had a dangerous option. Lesson: always compare explicitly (`== True`).
- ⚠️ *Bug 2, fixed.* Events were joined on `event_id` alone, but event IDs repeat in every match. Joins must use `match_id` + `event_id`. The handoff notes said so; I missed it at first.
- ⚠️ *Sketchy:* the 26% → 50% pattern is partly built in. A looser block has more space inside it by definition. It is also mixed up with *where* the block is (deep blocks are compact *and* near goal). It shows the question is worth asking, not the answer.

---

## Step 2 — Understanding the data (19 Nov)

**What:** wrote `docs/DATA_REFERENCE.md`, a guide to every file and the fields that matter.

**Key finding — players off camera.** Tracking comes from TV broadcast video. Players outside the shot have **estimated** positions (`is_detected = false`). In medium and low blocks, about 70% of defenders are on camera on average. Only about half of moments have at least 8 of 10 defenders on camera. Any shape measurement built on estimated positions would partly measure SkillCorner's guesses.

**Other limits:** clubs appear in 1 to 7 of the 20 matches (most 2–4); xThreat and pass-completion values are model estimates, not outcomes.

---

## Step 3 — Week 1: measuring the block frame by frame (19 Nov)

**Goal:** a table that describes the defending team's shape 5 times per second, for every moment it defends in a medium or low block.

**Code:** `src/compact_block/` (`load.py` reads files, `frames.py` picks moments, `block.py` measures shape, `viz.py` draws pictures). Run `scripts/build_block_frames.py` to build the table; `scripts/check_block_frames.py` draws check pictures.

### How it works

1. **Pick the moments.** Take every phase SkillCorner labels as the defending team in a *medium block* or *low block*. Within those, keep every second tracking frame (5 per second instead of 10; neighbouring frames are almost identical).
2. **Turn the pitch the same way every time.** Rotate coordinates so the attacking team always plays left to right. The defending goal is then always on the right, and "deeper" always means larger x.
3. **Take the 10 outfield defenders** (goalkeeper left out). Frames with fewer than 9 outfield defenders are skipped.
4. **Count how many are on camera** (`n_detected`). Analysis will use only frames with **at least 8 of 10** on camera.
5. **Find the lines.** The back line is the players whose position in that match is full-back, wing-back or centre-back. The remaining players are split into a midfield line and a front line by depth.
6. **Measure the shape** (table below).

### The measures

| Measure | What it is | Why we want it |
|---|---|---|
| `depth` | Distance from the deepest to the most advanced outfield defender (m) | Vertical compactness |
| `width` | Distance from the widest player on one side to the other (m) | Horizontal compactness |
| `area` | Area of the outline around all 10 defenders (m²) | Overall compactness in one number |
| `back_mid_gap` | Average position of back line minus average position of midfield line (m) | The classic "space between the lines" |
| `screen_gap` | Back line to the two deepest players in front of it (m) | The space right in front of the centre-backs, where many breaches happen; steadier when a midfielder steps out |
| `back_max_gap` | Biggest side-to-side gap between neighbours in the back line (m) | A hole a pass or run can go through |
| `mid_max_gap` | Same for the midfield line (m) | Holes in the first screen |

### What changed along the way

- ⚠️ *First version mislabelled lines (fixed).* Lines were first found by depth alone. When the block slid across toward the ball, a far-side player dropped and got put in the wrong line (a 4-4-2 shown as 4-2-4). Using player positions for the back line fixed it.
- Added `screen_gap` after seeing a midfielder step up to press: one midfielder stepping out makes `back_mid_gap` jump even if the space in front of the defence hasn't changed.

### Results

- **193,920 block moments** across 20 matches; **57% well observed** (≥ 8 of 10 defenders on camera).
- Typical shapes (median, well-observed frames):

| | Depth | Width | Back–mid gap | Screen gap | Biggest back-line hole |
|---|---|---|---|---|---|
| Medium block | 25.2 m | 37.1 m | 9.5 m | 8.3 m | 13.2 m |
| Low block | 23.1 m | 32.2 m | 6.6 m | 4.7 m | 11.6 m |

- Lines found: 4-4-2 (29%), 4-3-3 (21%), 4-5-1 (11%), 4-2-4 (11%), 5-3-2 (10%), 5-4-1 (7%).
- **Teams differ.** In a medium block, median screen gap ranges from 6.9 m (Wellington) to 9.4 m (Central Coast).
- Sanity checks passed: low blocks sit deeper than medium blocks (back line ~35 m vs ~16 m from halfway); pictures of four moments match what the numbers say.

### Things that may be wrong or sketchy

- ⚠️ **The camera filter may bias the sample.** The broadcast camera follows the ball, so *stretched* blocks (players far apart) are more likely to have players off camera and get filtered out. Our "well observed" moments may lean toward compact moments. Need to check by comparing shapes with and without the filter.
- ⚠️ **The 8-of-10 threshold is a judgement call**, not derived from anything. Should test 7 and 9 to see if results change.
- ⚠️ **Positions are one per player per match** (the most common one in that match's events). If a team changes system mid-match, or a full-back plays as a wing-back for half the game, some frames will have the wrong back line.
- ⚠️ **Always three lines.** Teams that defend in four lines (e.g. 4-1-4-1) get squeezed into three. The front "line" is often one or two players, so front-line measures mean little.
- ⚠️ **Width is set by the two widest players.** One winger tracking a full-back can make the whole block look wide.
- ⚠️ **Frames are not independent.** 5 frames per second from the same spell of play are nearly copies. Any statistics must treat a phase or match as the unit, not a frame. Testing must hold out whole matches.
- ⚠️ **Uneven teams.** Auckland appears in 7 matches, Newcastle in 1. League-wide averages lean toward the teams we see most.
- 🟡 **The breach definition rests on SkillCorner's "inside the defensive shape" field.** We have not yet confirmed exactly how SkillCorner draws that shape. Must check the event specification before relying on it.
- 🟡 **Red cards:** frames with 9 outfield defenders are kept but measured the same way as 10.

### Decisions to make

- 🟡 Build the coaching rule around **screen gap** (steadier) or **back–mid gap** (familiar coaching language)?
- 🟡 Is the **breach definition** right from a coaching point of view? Currently: on the ball inside the defensive shape, in the centre or half-spaces, in the middle or final third.
- 🟡 Keep the **8-of-10 camera filter**, or test alternatives first?

---

## Step 4 — Moving to Claude Code on Aabheer's PC (20 Nov)

**What:** decided to continue in Claude Code on Aabheer's own PC, so he can see and run the code himself. A new Claude Code session doesn't see the claude.ai chat, so `CLAUDE.md` (read automatically at the start of every session) now records how Aabheer wants to work, where things stand, the open decisions, risks and technical pitfalls.

**Fix made:** ⚠️ `scripts/download_data.py` ran git with only the `PATH` setting, which would likely fail on Windows (git needs other system settings there). It now passes the full environment.

**Agreed way of working:** notebooks (one per stage) for understanding, `src/` for reusable code; discuss changes before making them; log every step here.

**Set up on this PC (20 Nov):** Python 3.13.2, virtual environment in `.venv` (git-ignored). pip installed **pandas 3.1.1**, newer than the pandas 2.x the code was written with. Handover files committed (`7146a0e`) and all local commits pushed to GitHub. Git author for this repo: `Aabheer <aabheer7360@users.noreply.github.com>`.

**Reproduction check ✅:** downloaded all 20 matches (1.8 GB, every tracking file matched its checksum), rebuilt `block_frames.parquet` and got the same result as Step 3: **193,920 frames, 57% well observed**. The medians for both block types and the shares of each line structure also match exactly. So pandas 3 changes nothing here.

- ⚠️ *Windows text-encoding bug (fixed).* On the 4th match the build crashed with `UnicodeDecodeError`. Windows opens text files as cp1252 by default instead of UTF-8, and a match file contains a character cp1252 can't read (probably an accented name). The check above was first run with `PYTHONUTF8=1` set as a workaround. Fix (agreed with Aabheer): `encoding="utf-8"` added to the two `open()` calls in `src/compact_block/load.py` and the two in `exploration/example_pictures.py`. Rebuilt without the workaround: same 193,920 frames, 57% well observed. Lesson: always pass `encoding="utf-8"` when opening data files.

---

## Step 5 — Walkthrough notebook, first half (23 Nov)

**What:** `notebooks/01_measure_block.ipynb`, Parts 1–4, walks slowly through Week 1 on one match: **Brisbane Roar 0–1 Perth Glory (21 Dec 2024, match 1925299)**, following one spell, **phase 304** (Perth in possession, Brisbane in a medium block for 7.1 s, 8:50 into the second half). It calls the code in `src/compact_block/` and only adds small drawing helpers. Parts 5–7 (lines, measures, picture) come after Aabheer has reviewed this half.

1. **Load the match:** the four files; each player's usual position and whether it counts as back line.
2. **Pick the block moments:** 255 of the match's 483 phases are medium/low blocks (65% of out-of-possession time); 72 frames in phase 304 → 36 kept at 5 per second.
3. **Turn the pitch:** the same frame drawn before and after rotating (attack always left to right).
4. **Players off camera:** in this match, 53% of the 11,709 block moments are well observed (≥ 8 of 10).

**New finding ⚠️ — the camera filter changes the mix of blocks.** Across all 20 matches, **74% of low-block moments are well observed but only 48% of medium-block moments**, and low blocks come out ahead in **all 20** matches. Our guess (not checked): a low block is packed near its goal and near the ball, so it fits in the shot; a medium block is spread over more pitch. Consequence: after filtering, low blocks are over-represented, so Week 2 must compare **medium with medium and low with low**, never pooled. This is separate from (and adds to) the existing worry that the filter favours compact moments *within* a block type.

**Housekeeping:** the notebook text originally said "about a third" of phases are blocks before checking; the real share is 255 of 483 by count. The notebook now computes it instead.

**Questions put to Aabheer** (end of the notebook): are SkillCorner's medium/low block labels the right moments; does "most common position in the match" work for A-League set-ups; is 8 of 10 the right camera bar.

---

## Step 6 — Aabheer's answers, and checking the back line against the tracking (1 Dec)

**Answers to the notebook questions:**
- ✅ **Block moments:** keep SkillCorner's `medium_block` + `low_block` only.
- ✅ **Camera filter:** keep **8 of 10** as the main rule; in Week 2, check the spacing rule doesn't change much at 7 or 9.
- **Back line:** Aabheer asked for positions **per half** instead of per match. Checking this showed it isn't possible from SkillCorner's labels: **in all 622 player-match records, each player has exactly one position** (events and match sheet alike). Substitutions were already handled (each sub has their own position, and the back line is built frame by frame from who is on the pitch). What we miss is a tactical switch without a substitution. Agreed instead: keep one position per match, and check it against where players actually stand.

**The check (`scripts/check_back_line.py`):** in every well-observed block moment, rank the 10 outfield defenders by depth (1 = deepest). For each player-half with at least 100 moments (20 s), take the median rank and flag (a) a labelled back-liner usually ahead of the back line, or (b) a non-back-liner usually among the 3 deepest. Output: `outputs/back_line_check.csv`.

**Result:** 948 player-halves checked, **9 flagged**, in 7 of 80 team-halves (9.8% of well-observed moments). Reviewed with Aabheer:

| Case | Decision |
|---|---|
| T. Payne (Wellington, 1899585), RWB, usually **9th of 10** in both halves | **Corrected**: not back line in this match (he defends as a winger). In another match (1927964) he ranks 4th, so the fix is for this match only |
| Mariners 2nd half (1953632): Doka (LW) 3rd, Roux (RWB) 6th | Left as is |
| Melbourne City 2nd half (2010085): Trewin (DM) 3rd, Atkinson (RB) 5th; only 463 moments | Left as is |
| H. Van Der Saag (Brisbane, 1874553), labelled RDM, 3rd | Left as is |
| Sutton (Wellington 1927964, LWB, 6th in a back five); Kuzevski (Mariners 2006363, RB, 5th in a back four) | Left as is (borderline: wing-backs/full-backs sitting slightly high) |

**How the correction works:** `src/compact_block/back_line_corrections.csv` lists hand-checked fixes (match, player, back line yes/no, reason). New function `load.back_line_players()` takes SkillCorner's positions and applies the file; `frames.py` and `viz.py` both use it. The check script deliberately still tests SkillCorner's raw labels.

**Effect after rebuilding:** still 193,920 frames, 57% well observed. Only Wellington in 1899585 changed (3,463 rows). There, median back line 5 → 4 players, `screen_gap` 4.5 → 7.4 m, `back_mid_gap` 6.0 → 8.8 m: one mislabelled player made the block look much tighter than it was. League-wide medians move by 0.1 m (medium block: back–mid 9.5 → 9.6, screen 8.3 → 8.4; low block: 6.6 → 6.7, 4.7 → 4.8), so the Step 3 table is now very slightly out of date. Team range for medium-block screen gap is now **7.0 m (Melbourne Victory, Sydney FC) to 9.4 m (Central Coast)**; Wellington is no longer the tightest.

- ⚠️ The remaining flagged cases (≈ 8% of well-observed moments in those team-halves) keep possibly wrong back lines. Known limitation.
- ⚠️ The check thresholds (median rank, 100 moments) are judgement calls.
- 🟡 Notebook Part 1 still shows raw SkillCorner labels; fine for its example match (no corrections), but Parts 5–7 should use `back_line_players()`.

---

## Step 7 — Settling the breach definition and the gap measure (1 Dec)

**How SkillCorner draws the "defensive shape".** From their Dynamic Events CSV specification (linked in the open-data README): `inside_defensive_shape_start` is TRUE if the player is inside "the smallest convex polygon that contains all the players from the opponent team", i.e. a rubber band stretched around the defending team, at the start of the possession.

**Checked against the tracking** (`exploration/check_defensive_shape.py`, first 8 matches, 5,187 player possessions in medium/low-block phases): we rebuilt the rubber band at the possession's start frame.
- With the goalkeeper it matches SkillCorner's flag in **99.0%** of possessions, without in **99.4%**. In practice the goalkeeper makes no difference.
- **0%** of possessions flagged "inside" started deeper than the last outfield defender. So "inside the shape" means **in front of the back line, among the defenders**. A ball played in behind the defence never counts as a breach under our definition.
- 29.7% of these possessions start inside the shape (all channels and thirds).

**Channels and thirds** (not given in metres in the spec; read off the event data, attack left to right, y positive = left):
| Zone | Boundaries |
|---|---|
| Centre | \|y\| < 9.2 m (edges of the 6-yard box) |
| Half-spaces | 9.2–20.2 m either side (to the edges of the penalty area) |
| Wide | beyond 20.2 m |
| Thirds | equal 35 m bands: defensive x < −17.5, middle −17.5 to 17.5, attacking > 17.5 |

**Decisions (Aabheer):**
- ✅ **Breach definition kept as is:** a player possession starting inside the defensive shape, in the centre or a half-space, in the middle or attacking third.
- ✅ **Gap measure:** test both `screen_gap` and `back_mid_gap` in Week 2 and keep whichever separates breach from non-breach moments more clearly; explain it in coaching language either way.

- ⚠️ The goalkeeper and "behind" checks cover 8 of 20 matches, not all.
- Note: `pypdf` was installed in `.venv` to read the specification PDF (not added to `requirements.txt`; the project code doesn't need it).

---

## Step 8 — Does the camera filter favour compact moments? (1 Dec)

**Why:** the camera follows the ball, so a stretched block may lose players out of shot more often. Our 8-of-10 filter would then drop stretched moments more than compact ones and make blocks look tighter than they are.

**How (`scripts/check_camera_bias.py`):** medium and low blocks separately. (1) Median shape of moments kept vs dropped, at cut-offs 7, 8 and 9. (2) Within kept moments, shape at 8, 9 and 10 defenders on camera. Caveat: dropped moments are partly measured from estimated positions.

**Results (medians, all 20 matches):**

| | Screen gap | Back–mid gap | Depth | Width |
|---|---|---|---|---|
| Medium block, all moments | 8.6 m | 9.8 m | 26.4 m | 36.9 m |
| Medium block, kept (≥ 8) | 8.4 m | 9.6 m | 25.2 m | 37.1 m |
| Medium block, kept, 8 → 9 → 10 on camera | 8.3 → 8.3 → 8.4 | 9.6 → 9.7 → 9.4 | 27.4 → 25.7 → 23.9 | 36.9 → 37.2 → 37.1 |
| Low block, all moments | 4.9 m | 6.8 m | 24.9 m | 32.5 m |
| Low block, kept (≥ 8) | 4.8 m | 6.7 m | 23.1 m | 32.2 m |
| Low block, kept, 8 → 9 → 10 on camera | 4.9 → 4.7 → 4.9 | 7.1 → 6.9 → 6.2 | 29.1 → 25.1 → 19.5 | 31.9 → 31.9 → 32.8 |

**What it means:**
- ✅ **The gap measures are barely affected.** Filtering moves the median screen gap and back–mid gap by 0.1–0.2 m, and the screen gap is flat across 8, 9 and 10 on camera. Cut-offs of 7 or 9 give the same gaps to within 0.1–0.3 m. The space between the back line and the players in front of it is near the ball and well filmed.
- ⚠️ **Depth (and so area) is strongly affected.** Kept medium blocks look 1.2 m shorter than all moments; kept low blocks 1.8 m shorter. Within kept low blocks, depth falls from 29.1 m (8 on camera) to 19.5 m (10). The players the camera loses are mostly at the *front* of the block (e.g. a striker left high), and when they're out of shot the block can only be counted as complete when it's short. Width is hardly affected.
- So the filter does bias the sample towards compact moments, but through **depth**, not through the gaps between the back line and midfield.

✅ **Decided (Aabheer, 2 Dec):** build the Week 2 rule on the gap measures only (`screen_gap`, `back_mid_gap`). Depth and area are reported as background, not used in the rule. The planned 7 / 9 cut-off test is largely answered here for the gaps (they move by ≤ 0.3 m).

---

## Step 9 — Walkthrough notebook finished, and a half-time bug (2–3 Dec)

**Notebook** `notebooks/01_measure_block.ipynb` now has all seven parts. New:
- **Part 5, find the lines.** The example frame comes out 4-2-4 (Shour and O'Shea screen the back four; Jelacic, Bérenguer and Zimarino level with the striker). Shows why the back line comes from positions: in a sample of 400 well-observed moments from this match, a depth-only split picks a different back line in about **60%**. Example drawn: frame 49710, where depth-only puts Shour (RDM) in the back line instead of Hingert (RB).
- **Part 6, measure the shape.** The measures in coaching terms, and both gaps through the 7 seconds of phase 304. They're identical until about 5.5 s, when a midfielder steps out and they split.
- **Part 7, picture and sanity check.** The example frame plus a *typically tight* and a *typically loose* moment (closest to the tightest and loosest 5% of screen gaps in this match's well-observed medium blocks). Part 1 now uses `load.back_line_players()`; Part 4 now states the Step 8 camera-bias result.

**Bug found by Part 7 ⚠️ (fixed, agreed with Aabheer).** Part 7 first drew the single tightest and loosest moments. The "tightest" had a screen gap of **−22.2 m**: the block was drawn facing the wrong way. Cause: **17 block phases run across half-time** (e.g. match 1925299 phase 251 starts at frame 30239, the first half ends at 30240). Teams swap ends at the break, but the phase keeps its first-half `attacking_side`, so its second-half frames were turned the wrong way. Fix: `frames.py` (and `scripts/check_back_line.py`, which copies the same lookup) skip any frame not in the same half as its phase. Rebuild: **193,663 moments (257 removed, 163 of them well observed; 250 of the 257 had screen gaps below −10 m), still 57% well observed**; medians unchanged (medium block back–mid 9.6 m, screen 8.4 m; low block 6.7 m, 4.8 m). Lesson: look at the extremes once, because that's where errors show.

**Other negative screen gaps (kept, agreed).** After the fix, 2.83% of well-observed moments still have a negative screen gap (the two deepest players in front of the back line are actually behind it). Small negatives (−5 to 0 m, ~2,900) look like a midfielder dropping level with or between the centre-backs. 188 moments are below −5 m, e.g. Brisbane vs Adelaide (1874553, frames 6917–6931) where the back line stands up to 7 m ahead of the midfield: real but unusual (back line stepping up while midfielders recover). Too few (0.17%) to matter for a rule; kept.

**Found while checking Part 7 🟡.** Perth in 1925299: after R. Warland (LB) was replaced by J. Anasmo (LW) at frame 51240, the code sees only 3 back-liners (3-3-4). Tracking shows the four deepest are Lebib, Mrčela, Risdon, then Carluccio (RW, median rank 4) and Pennington (LM, 5): it looks like a **back three with the wingers dropping in as wing-backs**, holding a 1–0 lead. The code's back three matches that, but by our own rule labelled wing-backs count as back line and here they're labelled wingers. ~1,200 well-observed moments (~1%). Also shows a blind spot in `check_back_line.py`: it flags non-back-liners only if they're among the 3 deepest, so a sub playing as the 4th or 5th defender isn't flagged. To ask Aabheer; no change made.

**Questions put to Aabheer** (end of notebook): 4-2-4 or 4-4-2 with wingers high? Frame 49710, is Shour dropping in or Hingert stepping out? Do "typically tight/loose" look right?

---

## Step 10 — Week 2 begins: receptions, breaches and the gaps before them (11 Dec)

⚠️ **Schedule:** started 11 Dec, a week before the deadline (18 Dec). Week 2 compressed into 2–3 days; Weeks 3–4 must shrink.

**What we built.** `src/compact_block/breaches.py` + `scripts/build_receptions.py` → `outputs/cache/receptions.parquet`.
- A **reception** = a player possession that starts with a **pass reception** (`start_type = pass_reception`) by the attacking team during a medium/low-block phase. Recoveries, interceptions, throw-ins and other restarts are left out (🟡 to confirm with Aabheer).
- A **breach** = the agreed definition (Step 7): starts inside the defending shape, centre or half-space, middle or attacking third.
- **Gaps before:** for each reception, the defending team's average `screen_gap`, `back_mid_gap`, `back_max_gap`, `mid_max_gap` over the window **2 s to 1 s before** the reception (tracking frames −20 to −10), using only well-observed frames; at least 3 such frames needed, otherwise left blank.

**Counts:** 9,230 receptions against a medium/low block; 1,693 breaches (18.3%). 5,103 (55%) have a well-observed block before. Breach rate among those: low block 20.3% (2,630 receptions), medium block 16.1% (2,473).

**First look 1: all receptions (weak).** Breach rate by gap is mostly flat. Medium block ~15–16% until the screen gap passes 12 m (23.8%, n=151). Low block: `back_mid_gap` rises 14.8% → 22.7%; `screen_gap` rises to 24% at 6–7.5 m then dips. Reason: wide receptions can never be breaches, and where the ball is matters a lot.

**First look 2: central receptions only (clear in the low block).** Only receptions in the centre/half-spaces in the middle or attacking third (2,402 with a well-observed block before). The question becomes "when they got the ball centrally, did they get it *inside* the block or in front of it?"

| Low block (1,131 central receptions, 47.2% inside) | screen gap ≤ 3 m | 3–4.5 | 4.5–6 | 6–7.5 | > 7.5 m |
|---|---|---|---|---|---|
| Final third: % inside the block | 51% (184) | 57% (132) | 60% (137) | 74% (127) | 75% (101) |
| Middle third | 6% (70) | 11% (61) | 21% (78) | 36% (105) | 35% (136) |

`back_mid_gap` shows the same direction (final third 50% → 70%; middle third 3% → 39%).

Medium block (1,271 central receptions, 31.2% inside): flat at 26–32% in the middle third until the screen gap passes 12 m (51%, n=71). `back_mid_gap`: 21–34%, then 44% past 12 m (n=177). Almost no medium-block receptions are in the final third (≤ 5 per bin).

**Candidate rule (not yet tested):** *in a low block, past ~6 m between the back line and the players screening it, a central ball gets inside the block about 3 times in 4 instead of about half the time.*

⚠️ **Not yet done, needed before believing it:** (1) hold out whole matches and check the pattern on them; (2) uncertainty with match as the unit (receptions in the same match and spell aren't independent); (3) check it isn't just *where* the ball is within the third (e.g. closer to goal → bigger gap and easier entry); (4) the 7 / 9 camera cut-off check; (5) choose between `screen_gap` and `back_mid_gap`.

✅ **Decided (Aabheer, 11 Dec):** the rule uses **central receptions only**; receptions are **pass receptions only**; Week 3 is cut to **1–2 named patterns**, counted per team.

---

## Step 11 — Testing the spacing rule (11 Dec)

**How (`scripts/test_spacing_rule.py`, output saved in `outputs/spacing_rule_test.txt`).** Central receptions only, low and medium blocks separately, for both gaps. For a threshold T, the **effect** = share received inside the block when the gap 1–2 s before was above T, minus the share when it was at or below T, **compared within 5 m bands of pitch position** (weighted average across bands), so "closer to goal" can't explain it.
1. **Held-out matches:** T chosen on 14 matches (the T with the biggest effect, each side holding at least 15% of receptions; candidates 3–8 m for low blocks, 8–14 m for medium), then checked on 6 matches not used to choose it (1874553, 1927964, 1953632, 1996435, 2006229, 2007448; random, seed 0).
2. **Uncertainty:** whole matches resampled 2,000 times; 95% range.
3. **Camera cut-off:** gaps rebuilt with 7 and 9 of 10 on camera (`gaps_before(min_detected=…)`, a new optional setting; default still 8).

**Results:**

| | T | Effect, training | **Effect, held-out** | 95% range, all 20 | Cut-off 7 / 9 |
|---|---|---|---|---|---|
| Low block, `back_mid_gap` | 4 m | +24.2% | **+25.8%** | +16.5% to +31.5% | +22.8% / +23.3% |
| Low block, `screen_gap` | 4 m | +21.3% | +13.9% | +12.9% to +24.3% | +16.8% / +18.1% |
| Medium block, `back_mid_gap` | 11 m | +19.1% | **+15.9%** | +13.4% to +23.2% | +17.3% / +15.5% |
| Medium block, `screen_gap` | 10 m | +16.7% | +10.5% | +8.2% to +21.0% | +13.8% / +11.1% |

Plain rates, `back_mid_gap`, all 20 matches:
- **Low block, 4 m:** final third 45% (n=127) → **66%** (n=554); middle third 2% (n=63) → 29% (n=387). Held-out matches: 31% → 49%.
- **Medium block, 11 m:** middle third 27% (n=945) → **40%** (n=310). Held-out: 29% → 38%.

**What it means:**
- ✅ The pattern is real by every check we have: positive in held-out matches, the range stays well above zero with match as the unit, it survives comparing within pitch-position bands, and it barely moves at 7 or 9 on camera.
- ✅ **`back_mid_gap` is the better measure** by the agreed criterion (holds up better on held-out matches, both block types). It's also the familiar coaching phrase "distance between the lines". **Confirmed by Aabheer (11 Dec), together with both rules below.**
- **Candidate rules:**
  - *Low block:* keep the back line and midfield line **within 4 m**. Past that, a central ball in your final third gets inside the block about **2 times in 3** instead of under half the time.
  - *Medium block:* past **11 m** between the lines, a central ball in midfield gets inside the block about **40%** of the time instead of about **27%**.

⚠️ **Limits:**
- Observational. A bigger gap may partly be *caused* by the attack (e.g. a forward pinning the back line) rather than being the defence's choice. "Associated with", not "causes".
- Only 6 held-out matches, and the same teams appear in training and held-out matches: it's tested on new games, not new teams.
- Thresholds come from a coarse grid (whole metres) chosen on 14 matches; 4 m vs 5 m isn't a sharp line.
- Low-block 4 m is tight: only about 17% of low-block central receptions come with the lines that close, so the rule asks for something teams rarely do.
- The "effect" is a weighted within-band difference, so it doesn't equal the plain rate difference exactly.

---

## Step 12 — Rechecking the official competition rules (11 Dec)

Read the official Analytics Cup 2.0 page (pysport.org/analytics-cup/editions/analytics-cup2: Dates, Competition, Rules, FAQ) in a browser; the plain fetch returned nothing because the site is built with JavaScript. The separate page pysport.org/analytics-cup/rules is for **edition 1.0** (individual only, Dec 2025 deadline, tracks and templates) and doesn't apply. Full summary now in `CLAUDE.md` → Competition facts.

**What changed from the October notes:**
- ⚠️ **Video is up to 3 minutes**, not 1. Must cover what, why, how, implications and open-source potential, voiced by Aabheer.
- ⚠️ The repo **must contain a `LICENSE.md` file**. ✅ `LICENSE` renamed to `LICENSE.md` (text unchanged), 12 Dec.
- ⚠️ **Signups are closed.** Only registered participants can submit. ✅ Aabheer confirmed he is registered (Europe, Football), 12 Dec.
- The repo must **work out of the box**; failing to run = disqualification. Plan a clean-environment test before submitting.
- README: ≤ 1,000 words, ≤ 2 figures/tables, own words, aligned with the video, with clean-environment run instructions. (Current README: 433 words, setup only.)
- No tracks or templates in 2.0; submit at submissions.analytics-cup.org.

**Confirmed:** deadline 18 Dec 2026; individual or pair; only SkillCorner data provided for the event (= github.com/SkillCorner/opendata, which we use); judging 20% each on relevance, methodology, originality, communication, open-source potential; Paris final 17 Feb 2027, in person, travel not reimbursed (€500 per finalist). The football theme is **"Defensive Positioning"**, naming team shape, spacing and compactness: our project fits it.

**Not found:** any rule on AI-assisted code or writing.

---

## Step 13 — Week 3: who opened the gap? (12 Dec)

**Decided (Aabheer, 12 Dec):** two named patterns, **back line drops off** and **midfield steps out**. Also: Aabheer is registered; `LICENSE` renamed `LICENSE.md`.

**How (`src/compact_block/patterns.py`).** Take the central receptions where the gap between the lines broke the rule (`back_mid_gap` > 4 m low block / > 11 m medium block, 1–2 s before). Compare the lines' average depth **3–4 s before** with **1–2 s before**. If the gap grew by at least **2 m**, the pattern is whichever line moved more: the back line towards its own goal (*drops off*) or the midfield line forward (*steps out*). Otherwise **already open**. If the earlier window isn't well observed: *unknown*. (The gap's growth equals back-line movement plus midfield movement exactly, which was checked.) `gaps_before()` gained optional `cols`/`suffix` settings and now matches results to receptions by index; rebuilding `receptions.parquet` gave an identical table, so earlier results were unaffected.

**Result: gaps are mostly *left* open, not *pulled* open.** 1,257 central receptions broke the rule:

| | Already open | Back line drops off | Midfield steps out | Unknown |
|---|---|---|---|---|
| Low block (941) | 670 (71%) | 40 (4%) | 46 (5%) | 185 (20%) |
| Medium block (316) | 174 (55%) | 13 (4%) | 36 (11%) | 93 (29%) |

When the gap *was* pulled open, it grew by a median 2.9 m in 2 s, almost all from one line moving (back line −4.0 m deeper, or midfield 3.9 m forward). Per defending team the two patterns number only **0–11 cases**, too few to compare teams.

**Sensitivity (share among known cases):**

| Settings | Low block: open / drops / steps | Medium block: open / drops / steps |
|---|---|---|
| 3–4 s before, grew ≥ 2 m (default) | 89% / 5% / 6% | 78% / 6% / 16% |
| 3–4 s, ≥ 1 m | 74% / 11% / 15% | 60% / 16% / 24% |
| 5–6 s, ≥ 2 m | 83% / 8% / 9% | 61% / 18% / 20% |
| 5–6 s, ≥ 1 m | 69% / 15% / 15% | 47% / 21% / 31% |

**Why:** low blocks spend **81%** of their well-observed time with the lines more than 4 m apart (medium blocks: 31% above 11 m). The low-block rule is rarely met to begin with, so there's seldom anything to "pull open". The two patterns matter more in medium blocks.

**Coaching message emerging:** *the gap between the lines is usually set too wide from the start, not torn open in the moment.* The fix is the starting distance, which can be trained.

⚠️ Earlier-window coverage: 20–29% of cases can't be classified (block not well observed 3–4 s before). The 2 m and 3–4 s settings are judgement calls; results are in the same direction under all four tried.

✅ **Decided (Aabheer, 12 Dec):**
- The per-team report **leads with "set too wide"**: per team, the share of block time above the rule, and how often central balls got inside then. The two patterns appear as **league-wide examples with clip timestamps**, not per-team counts.
- The low-block rule gets a **"next best" banding** (inside-the-block rate at ≤ 4 m, 4–6 m, 6–8 m, > 8 m), so coaches see every metre counts, not one hard line.

---

## Step 14 — Week 4: the coach report, and a fix to the patterns (12 Dec)

**What was built.** `src/compact_block/report.py` (numbers) and `scripts/build_team_reports.py` (pages) write:
- `reports/<team>.md`: one page per team (13 teams), each with a figure in `reports/figures/`.
- `reports/README.md`: an index table.
- `reports/patterns.md`: league-wide examples of the two patterns.

Each team page is laid out as agreed (Step 13). Aabheer approved the layout on the Auckland FC draft (12 Dec):
1. **The rule**: low block within 4 m, medium block within 11 m.
2. **What breaking it costs**, from the league data: final third, low block 45% → 66% received inside; middle third, medium block 27% → 40%. Then the low-block bands for "every metre counts" (final third): 45% → 60% → 62% → 72% across ≤ 4, 4–6, 6–8 and > 8 m.
3. **How often the team broke it**: minutes in each block, % of time over the rule, typical gap, central balls faced, and % received inside, each against the league. The figure shows the low-block bands and the medium-block share over 11 m.
4. **Moments to watch**: up to 6 central balls received inside the block while the gap was over the rule.
   - Shots first, then the widest gaps.
   - One reception per move (receptions within 15 s of each other in the same match count as one).
   - At most 2 per match.
   - Each row gives the match clock and half, so a coach can find it in their own footage.

League: low blocks spend 81% of their time over 4 m (team range 63–94%). Medium blocks spend 31% over 11 m (range 15–42%).

**⚠️ Problem found: players re-labelled between lines.** One pattern example showed the "back line dropped 12.4 m in 2 s". In the tracking, the whole team was sprinting back (about 6 m/s). Partway through, the depth split moved players from the front line into midfield (1, then 2, then 5 midfielders), so the gap jumped from 1.5 m to 13 m **in one frame** without anyone opening it. This is the "always three lines" limitation biting.

Checking all cases:
- The line counts changed during the 3 s in **79%** of "drops off" cases and **85%** of "steps out" cases, against 46% of "already open" cases.
- Overall, half of the cases (49%) had steady lines.

**✅ Fix (agreed with Aabheer, 12 Dec):** `patterns.steady_lines()` checks that the back and midfield lines kept the same number of players over the window.
- **Patterns:** cases where the count changed between 4 s and 1 s before are labelled `lines re-labelled` and left out.
- **Clips:** must have steady lines in the rule's window (2 s to 1 s before).

**Result with steady lines only (482 cases):** "already open" is **96%** in low blocks and **91%** in medium blocks. Back line drops off: 9 and 2 cases. Midfield steps out: 6 and 6 cases. This makes the Step 13 message stronger: the gap is set too wide, not torn open. The pattern page now shows 5 and 4 examples. Every team still has 2–6 clips.

**Spot check:** Auckland vs Western Sydney, 82:49, Kraev (1986691, frame 50487). A steady 4-4-2 with the gap at about 12 m for the full 2 s before. The ball is received at x = 19 m, between the midfield line (14.6 m) and the back line (26.7 m), and leads to a shot. This looks right.

⚠️ The same relabelling can also add noise to the **rule's** gap measure. We did not change the rule: it was tested on held-out matches and held (Step 11). Worth one sentence in the README as a limitation.

⚠️ Team pages use small samples (1–7 matches, different opponents). Each page says to read the team columns as a guide and the league columns as the evidence.

ℹ️ The reports show player names and match clocks taken from the data's event files. These are derived outputs, not the data, so they are committed. (`outputs/back_line_check.csv` stays uncommitted as before.)

🟡 For Aabheer: watch 2–3 of the clips in real footage and confirm they show what the page claims. Footage can't be part of the submission (data rule), but it's fine for checking.

---

## Step 15 — README plan and candidate figures (12 Dec)

The README must be in Aabheer's own words, so I wrote a plan rather than the text: `docs/README_PLAN.md`. It covers the structure, a word budget of about 950, every number with its source step, the limitations, and a ready-to-use "Run it" block.

⚠️ **Rule detail:** the limit is 2 figures **or tables in total**, so markdown tables count. The current README's folder and measures tables must go in the final version.

**Candidate figures** (`scripts/make_readme_figures.py` → `outputs/figures/`):
1. `readme_rule.png`: inside-the-block rate by gap band (low block, final third) and before/after 11 m (medium block, middle third), with n under each bar.
2. `readme_pitch.png`: Auckland FC tight (2.9 m, vs CC Mariners, 2007721 frame 21763) next to too wide (11.9 m, away at Western Sydney, 1986691 frame 50467, 2 s before Kraev's reception that led to a shot).

**Choosing the tight example.** The first pick, the tightest frame, had a 0.2 m gap with everyone packed in the box: a scramble, not a set block. The rule for picking was changed to:
- gap 2.5–4 m;
- back four outside the box;
- ball centrally in front;
- at least 9 of 10 defenders on camera.

In the Western Sydney match, every tight Auckland low-block moment was inside the box, so the tight example comes from another Auckland match.

🟡 For Aabheer: which two figures to use; whether to add a one-command `scripts/run_all.py`.

---

## Step 16 — One command, tested from a fresh clone (12 Dec)

**Added** `scripts/run_all.py`. It runs these in order: download → block frames → receptions → rule test → coach reports → README figures. Aabheer agreed to add it and test it.

**Test (12 Dec):**
- Cloned the repo (commit 157e4ee) into an empty scratch folder.
- Made a brand-new Python 3.13 environment and ran `pip install -r requirements.txt`. That gave pandas 3.1.2, numpy 2.5.5, matplotlib 3.11.2, mplsoccer 1.8.1, pyarrow 26.0.1 and scipy 1.18.1.
- Ran `python scripts/run_all.py`, with no `PYTHONUTF8` or other settings.

**Result: ✅ exit code 0, about 21 minutes in total.**

| Step | Time |
|---|---|
| Download | 6 min |
| Block frames | 9 min |
| Receptions | 11 s |
| Rule test | 5 min |
| Reports | 20 s |
| Figures | 15 s |

`block_frames.parquet` (193,663 rows) and `receptions.parquet` (9,230 rows) came out **identical** to ours. The rule-test output matches the committed `outputs/spacing_rule_test.txt` apart from one blank line. Every committed report page and figure was regenerated **byte for byte** (git showed no changes).

⚠️ Still to do before submitting:
- Repeat this test on the final commit.
- `download_data.py` takes SkillCorner's current `master`, not a fixed commit. Each tracking file is checked against its hash, but if SkillCorner changes the repo, the results could change. This is low risk before 18 Dec.

---

## Step 17 — Final README and submission day (19 Dec)

**Deadline:** the submission page (pretalx.pysport.org/analytics-cup-2/cfp) closes at 08:01 UTC on 19 Dec (13:31 India time), later than the "18 December" on the rules page.

**README:** Aabheer supplied the text for all seven sections; the run instructions were prepared separately. Figures: the rule chart and the pitch pair, no tables. Four wording changes for accuracy:
- "almost never one player stepping out" → "rarely one line moving": we measured lines, not single players.
- "6 matches I hadn't looked at" → "hadn't used to pick them": our first look at the receptions (Step 10) covered all 20 matches.
- "what that cost them compared with the league" → "how often central balls got inside their block compared with the league": this is what the pages show.
- "works on any SkillCorner match" → "is built for any SkillCorner match in the same format", since it has only been run on these 20. Two scripts, not one, redo the limits and the pages.

**Fresh-copy test repeated:** commit 362f3a2 cloned from GitHub, new Python environment, `run_all.py` finished without errors, and committed reports and figures were unchanged. Only documentation has changed since.
