# EconSim backlog (unified, ranked by value)

Updated 2026-11-29 after the policy game (session 4). This merges every open item from
[session 1](panel-2026-11-28/BACKLOG.md) (#n), [session 2](panel-2026-11-28-debate/BACKLOG.md) (D-n),
[session 3](panel-2026-11-28-session3/BACKLOG.md) (S-n) and the [policy game](policy-game-2026-11-29/transcript.md) (G-n).
Done items are listed at the end.

**How it's ranked.** Value = how much the item changes whether the simulation explains real life, and whether a
class can run on it. A **bug** that ends a class or misleads players ranks first. **Root causes** rank above
symptoms, then the panel's votes. **Evidence** is the run or game moment that showed the problem.

| Rank | Items | Type | What | Evidence | Why this rank |
|---|---|---|---|---|---|
| 1 | G-10, S-07, S-03 (root) | Root cause | **Too little capital, too few jobs.** Calibrate capital so firms can employ most of the workforce, and capital earns a realistic return (about 5–15% a year, not 65–3,300%). Then the required return on assets can drop from 1% a day to a realistic rate. | Job capacity 14 units for 90 offered; unemployment 42–88% for 15 months in both game economies; wages 2–5% of income (real ≈ 55%); top 10% hold 97–99% (real 59–71%) | Behind most other symptoms: unemployment, wage share, inequality, the year-2 crisis, why rates barely matter |
| 2 | S-03, #10 | Recommendation | **Calibration targets and a model-health page**: stylized facts (wage share, unemployment, deprivation, inflation, wealth shares) graded red, amber or green before class | Session 3 audit: 1 of 5 facts in range | You can't know whether a change helped without targets |
| 3 | G-03, G-04, S-05 (rest) | Bug-level UX | **Aid that reaches people, and warnings when it can't.** Show each policy's reach ("reached 3 of 110 in need") and its funding gap; alert when "as needed" runs out of cash; "neediest first" should spread a daily budget, not give a few people everything | Team A: 26 deaths in month 13 while spending $360k/month; the safety net reached 3 people a day | Deaths from a design default, invisible to players |
| 4 | G-05, S-15 | Unrealistic rule | **Public employment produces public services** (water, health, infrastructure), not nothing | 69 people paid for public works while agents died of thirst; a public water service cut deprivation 79% → 27% in a month | Governments in real crises hire to deliver; the current public works teach the wrong lesson |
| 5 | G-01 | Parameter / pacing | **Start players from a settled economy**: run the economy until prices settle (about 3–4 months) before players take over, or extend the warm-up | Prices +47–68% in the game's first month in both economies, whatever the teams did | Players blamed themselves for a model artefact |
| 6 | G-02, G-14 | Measurement | **A steadier inflation gauge for policy**: show 12-month and trimmed ("core") inflation; let the Taylor rule use them and the people-based unemployment rate; show the rule's calculation | The 3-month pace flipped +103% → −85% in a month and led to a rate mistake; the rule gave 0% in stagflation without explaining why | Policy decisions depend on it |
| 7 | S-04 (rest), G-08 | Missing mechanism | **Credit channel**: firms borrow for working capital and investment, households for big purchases, so rates and lending rules matter | Cheaper credit had zero effect (loans stayed about $10k); 15% vs 0% rates barely differ | The monetary half of macro is thin without it |
| 8 | G-07 | Missing levers | **Policy levers players asked for**: wage subsidies, investment tax credit, public investment that raises productivity, minimum income guarantee, a debt brake | Game final debrief | Each is a standard real-world tool; they are lessons in themselves |
| 9 | G-13, D-07 (rest) | Calibration | **Approval reacts to deaths and deprivation**, not just average wellbeing | 52% approval with 30 deaths vs 61% with none | Political feedback is part of the game |
| 10 | S-06 | Missing mechanism | **Firm entry and exit**: start-ups from savings or loans, bankruptcies, real entry rates | 20 asset holders all game; no start-ups | Competition and creative destruction are missing |
| 11 | D-03, S-08, #3, D-12 | Tool | **Policy lab**: replay the same decisions on N seeds; with/without comparisons and a "ghost line" counterfactual; effects ± range | Fiscal multiplier read 1.7 or 8.9 depending on the day; a one-seed game can't separate skill from luck | Makes results trustworthy and teachable |
| 12 | #4, #9, G-11 | Product | **Team game mode in the interface**: teams, monthly turns, side-by-side scoreboard, auto debrief each round (the harness used today is `docs/policy-game-2026-11-29/game.py`) | Session 4 ran outside the interface | The format worked; it should be one click |
| 13 | S-11 | Product | **Healthy reference scenario and economy presets** (OECD, developing, post-war, commodity exporter) | The default still has 40%+ unemployment | Every case needs a baseline |
| 14 | G-06 | UX | **More rules live in game**: the cash reserve, buffer days, Taylor smoothing (some already in the Products tab) | Team B couldn't lower its reserve | Players asked for it directly |
| 15 | G-09 | Indicator | **Scarring/hysteresis indicators**: days spent deprived, lasting losses | Team A needed $319k/month to do worse than Team B with $255k | Explains why early action matters |
| 16 | S-12, D-08 | Speed | 1 year of 200 agents under 20 s (now about 45 s); 5–10 year runs | Stability checks take minutes | Classroom pacing |
| 17 | S-13 | Trust | **Model card**: assumptions, calibration targets, known limitations, version history | | Instructors need it before using it in class |
| 18 | S-10 (rest) | Indicator | Median income vs a poverty line, by household | | Better measure than averages |
| 19 | D-14, D-15, #8, S-14 | Product | Predict–run–explain loop, case packs, guided missions | Panel: after the engine is calibrated | Valuable once the economy is credible |
| 20 | D-06 | Chart | Efficiency–equity frontier chart | | Useful for debates on tax and redistribution |
| 21 | D-10 | Tool | Per-module KPIs; one-factor-at-a-time helper | | Attribution of effects |
| 22 | D-11 (rest), #5 | Content | Shock library beyond epidemics (oil shock, banking crisis) with expected effects | | Epidemic presets done |
| 23 | Parked | | Households and families; foreign trade and exchange rate (I-17); distribution tools (I-14); competition policy (I-40); externalities and carbon (I-39); Sankey supply chain (I-29); CSV export (I-27); population renewal (births, migration) | | Later |

## Done (since the first panel)

| Item | Done in |
|---|---|
| #1 "Why did this change?" (the "Why?" buttons on headline numbers) | 2026-11-28 |
| #2 Trustworthy indicators (chained CPI with warm-up, ILO labour stats, real wage, debt sustainability) | 2026-11-28 |
| #7 Participation collapse explained (labour breakdown) | 2026-11-28 |
| D-01 Tiered deprivation · D-04 Owners by 80% asset cohort, SMEs · D-05 Leftover treasury rule a player choice | 2026-11-28 |
| D-07 Log-scale approval for inflation · D-09 Anchored expectations, gradual Taylor rule · D-13 Labour breakdown | 2026-11-28 |
| D-11 (part) Configurable epidemics with historical presets | 2026-11-28 |
| Seed divergence: independent random streams, balanced starting ownership | 2026-11-28 |
| S-01 Wage Phillips curve · S-02 Penalties for all labour, gross breakdown · S-09 Stability check script | 2026-11-29 |
| S-04 (part) Saving channel and cost-of-capital hurdle · S-05 (part) Funding and spending strategies, no spending without cash | 2026-11-29 |
| S-10 (part) Efficiency onset · free leisure and depression · health self-recovery · calmer shop prices | 2026-11-29 |
| Job vs self-production choice; meagre self-production (your instruction) | 2026-11-29 |
| Explanations on click for each realistic rule (Phillips, Taylor, transmission, funding, bonds, monetisation, spending, job choice, needs, expectations, CPI) | 2026-11-29 |
