# Compact, but vulnerable?

*Analytics Cup 2.0 · Football · Europe (Paris) · SkillCorner open data, A-League 2024/25*

Keep your back line and midfield line close together from the start, not just when the ball comes. In a low block that means within about 4 m, and in a medium block within about 11 m. Past those distances, central balls get received inside your block far more often. And it's rarely one line moving that opens the gap: the team is usually standing too far apart already.

## The question

I wanted to know how attackers still get the ball inside a block that looks compact, and whether there's a distance between the lines where things start to go wrong. In six years of coaching I said "stay compact" more times than I can count, but I never had a number to give the players or to check afterwards. A simple distance is something you can train, measure and talk about in a team meeting.

## How I tested it

I used SkillCorner tracking from 20 A-League matches and looked only at moments when the defending team was in a medium or low block. Every time the attacking team received a pass centrally, I measured the distance between the back line and the midfield line 1–2 seconds before, and checked whether the ball was received inside the block or in front of it. I picked the distance limits using 14 matches. Then I checked them on 6 matches I hadn't used to pick them, to make sure the pattern wasn't just luck in the first set.

## What I found

In a low block, once the lines were more than 4 m apart, central balls in the final third were received inside the block 66% of the time instead of 45%. In a medium block, past 11 m, central balls in the middle third got inside 40% of the time instead of 27%.

When I looked at how the gap opened, it usually hadn't been pulled open in the moment. Where the lines could be tracked steadily, it was already wide 3–4 seconds earlier in 96% of low-block cases and 91% of medium-block cases. And low blocks spend 81% of their time with the lines more than 4 m apart, so this happens all the time, not just once in a while.

![How often central balls are received inside the block, by gap between the lines](outputs/figures/readme_rule.png)

![Auckland FC in a low block: tight, and too wide](outputs/figures/readme_pitch.png)

## What a coach gets

Each team gets one page showing how often they broke the rule, how often central balls got inside their block compared with the league, and 2–6 moments to watch with the match clock. As a coach, I'd take those moments into video review: find each one in our own footage, pause it 2 seconds before the pass, and show the players how far apart the lines were. Then I'd use the share of time over the limit as a simple number to track from week to week in training and matches.

See the [team reports](reports/README.md).

## Limits

- It's a link, not proof. A looser block has more space inside it anyway, and I couldn't control for the opponent's quality or the score.
- It's one league and 20 matches, and some teams appear only once or twice, so the team pages are a guide, not a ranking.
- About 43% of block moments were left out because too few defenders were on camera. I checked that this barely changes the gap measure, though.
- Every team is squeezed into three lines, so a 4-1-4-1 fits badly.

## Open source

The code is built for any SkillCorner match in the same format, so analysts at other clubs or leagues could rerun it on their own data. One script re-estimates the limits, and another regenerates the team pages. Coaches and academy staff could use the pages for video review, and analysts could build on it, for example as an add-on to kloppy or databallpy, or to tag these moments live during a match.

## Run it

Needs Python 3.10 or newer, git, and about 2 GB of disk space. The full run took about 21 minutes on a Windows PC, including the download.

```bash
git clone https://github.com/aabheer7360/analytics-cup-compact-block
cd analytics-cup-compact-block
python -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python scripts/run_all.py
```

This downloads the [SkillCorner open data](https://github.com/SkillCorner/opendata) (not stored here), measures the block, tests the rules, and writes the team reports and both figures.

- `src/compact_block/`: reusable code
- `scripts/`: the steps, in order in `run_all.py`
- `notebooks/`: walkthrough of the measurement (also needs `pip install jupyter`)
- `docs/PROJECT_LOG.md`: every decision, check and mistake

Libraries: pandas, numpy, scipy, matplotlib, mplsoccer, pyarrow. Licence: [MIT](LICENSE.md).
