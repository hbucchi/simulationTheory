# EconSim backlog (unified, ranked by value)

Updated 2026-11-29 after MBA panel [session 5](panel-2026-11-29-session5/transcript.md) and [quick round 6](panel-2026-11-29-quick6/transcript.md). This merges every open
item from [session 1](panel-2026-11-28/BACKLOG.md) (#n), [session 2](panel-2026-11-28-debate/BACKLOG.md) (D-n),
[session 3](panel-2026-11-28-session3/BACKLOG.md) (S-n), the [policy game](policy-game-2026-11-29/transcript.md)
(G-n) and session 5 (P-n). Done items are listed at the end; the instructor-facing summary is the
[model card](MODEL_CARD.md).

**How it's ranked.** Value = how much the item changes whether the simulation explains real life, and whether a
class can run on it. **Root causes** rank above symptoms, then the panel's votes (session 5 in brackets).
**Evidence** is the run that showed the problem.

| Rank | Items | Type | What | Evidence | Why this rank |
|---|---|---|---|---|---|
| 1 | P-02, S-04, G-08 | Root cause | **Make interest rates move investment**, then the **credit channel**. An investment function (q − 1 with adjustment costs) is built but off by default: a 10% vs 0% rate cut investment only 4–24% on two seeds. Next: let capital-goods output follow orders, bring q toward 1 in concentrated industries (entry), a portfolio choice between deposits, bonds and equity, firm working-capital and household loans | 0% vs 10% for 6 months: investment 12.5/14.7% vs 11.0/15.5% of GDP (function off); 9.7/14.8% vs 9.3/11.3% (function on, `docs/matching-2026-11-29/`) | Monetary policy can't be taught honestly without it (13 votes) |
| 2 | P-14 (new) | Calibration | **Public employment is 38% of labour**: leftover taxes hire everyone idle (a de facto job guarantee). Size the default fiscal stance so public employment is about 15–20% and the private sector bigger | Labour, default economy: private hires 52%, public works 38%, owners 10% (2026-11-29) | Distorts every fiscal lesson and the size of the private economy |
| 3 | P-04 | Root cause | **Profits recycled into spending**: owners' consumption out of wealth, dividends households spend, savings funding investment (with rank 2) | Producing to demand collapsed employment to a quarter (85–90 deaths in one variant); by default ~10% of output is wasted | Lets firms produce to demand (waste < 5%) and fixes the demand side (10 votes) |
| 4 | P-03, I-14 | Missing mechanism | **Different workers and household wealth**: skills and experience setting different wages; houses and pension funds held by households | Relative poverty 0% on all seeds while the top 10% hold 99% of wealth (real 50–70%) | Inequality lessons need both (8 votes) |
| 5 | P-07, Q-03, S-08, D-03, D-12, #3 | Tool | **Policy lab (rest) and "what if?" forks**: the lab now compares modules on N seeds; extend it to any setting or lever, and fork the running game into a counterfactual run side by side | Lever results come from one seed and four months | Makes results trustworthy and teachable (8 + 16 votes) |
| 6 | P-06 | Calibration | **Damp price cycles**: the inventory signal overshoots (speed, elasticity) | Prices move ±5–10% over a few months; core inflation −26% a year on seed 14, −4% vs headline +11.5% on seed 12 | Inflation lessons need calmer data (5 votes) |
| 7 | P-12 | Tool | **Who gained**: each policy's effect on income and wealth by group (bottom 50%, middle 40%, top 10%) | 30% wage subsidy: GDP +18%, real wage 1.21 → 1.20 (the subsidy went to profits) | Incidence is a core MBA lesson (5 votes) |
| 8 | #4, #9, G-11 | Product | **Team game mode in the interface**: teams, monthly turns, side-by-side scoreboard, debrief (harness: `docs/policy-game-2026-11-29/game.py`) | Sessions run outside the interface | The format works; it should be one click (4 votes) |
| 9 | S-12, D-08 | Speed | 1 year of 200 agents under 20 s (now about 50 s); the settled start adds about 20 s to a new game | 450 days ≈ 60 s per seed | Classroom pacing; also unlocks the policy lab (3 votes) |
| 10 | P-09 | UX | **Fiscal runway**: "at this pace the treasury empties in N months" | Treasury $475–634k → $155–340k in a year with no debt, no warning | A structural deficit is invisible until cash runs out (3 votes) |
| 11 | S-06 | Missing mechanism | **Firm entry and exit**: start-ups from savings or loans, bankruptcies, entry rates around 10% a year | Few new owners appear; no bankruptcies | Competition and creative destruction (2 votes) |
| 12 | P-13 | Indicator | **Payback of public investment**: productivity gained vs output lost, break-even month | Infrastructure: productivity +5.8% but GDP −7% and deprivation 0.3% → 2.5% in four months | Stops players abandoning it too early (2 votes) |
| 12b | Q-04 | Content | **Teaching scenarios**: one-click starts (paradox of thrift, oil shock, austerity, famine) with what to watch | Quick round 6 (13 votes) | Turns the engine into lessons |
| 12c | Q-05 | Chart | **Annotated charts**: rate changes, policy changes and shocks marked on the time series | Quick round 6 (10 votes) | Cause and effect line up |
| 13 | S-11 | Product | **Economy presets** (OECD, developing, post-war, commodity exporter) and saved settled economies (skip the settling time) | The default is now healthy; presets missing | Every case needs a baseline |
| 14 | D-14, D-15, #8, S-14 | Product | Predict–run–explain loop, case packs (the paradox-of-thrift scenario first), guided missions | Panel: "the best Keynes demo I've seen" | Valuable now the economy is credible |
| 15 | D-06 | Chart | Efficiency–equity frontier chart | | Debates on tax and redistribution |
| 16 | D-10 | Tool | Per-module KPIs; one-factor-at-a-time helper | | Attribution of effects |
| 17 | D-11 (rest), #5 | Content | Shock library beyond epidemics (oil shock, banking crisis) with expected effects | | |
| 18 | Parked | | Families; foreign trade and exchange rate (I-17); competition policy (I-40); externalities and carbon (I-39); Sankey supply chain (I-29); CSV export (I-27); population renewal | | Later |

## Improvement loop (2026-11-30)

Each iteration: two flaws found by the panel (MBA, Goldman economist, Chicago entrepreneur) on
`scripts/diagnose.py` (4 seeds, settled start + 1 year), root cause, a fix to the dynamics (no forced
outcomes), tests, merge. Findings that change the backlog are noted here.

- **Iteration 1** (owners' spending, supply chains). Bugs: leisure bought only whole units of one good
  (an allowance below one unit's price never bought anything); everyone bought only the single best
  relief-per-dollar good (no taste for variety: media, telecom, software sold nothing but rotted);
  purchasing departments bought from one seller a day and skipped suppliers in a 7-day "walk apart"
  cooldown; firms kept perishable inputs for full-capacity output (electricity rotted in stores while
  its market read as short); sold-out demand was invisible to producers. Fixed: probabilistic whole
  units, per-good diminishing returns, supply contracts (no cooldown, up to 3 sellers), perishable
  inputs kept for expected sales, stock-outs counted as demand. Unemployment 11.4% → 9.1% (mean of 4
  seeds). **Finding**: capping perishable output at what sells before it expires cuts waste from ~18%
  to ~7% of GDP but raises unemployment to 30–45%: the rotting output is disguised employment, and
  profits are not recycled into demand (Kalecki: workers spend what they earn, owners must spend what
  they earn). The cap waits for rank 3 (profits recycled).

- **Iteration 2** (profit tax, consumption function). Bugs: profit tax and the dividend split were
  computed on sales minus wages only, so input costs and the wear of plant were taxed as profit
  (downstream firms paid tax on their suppliers' value added); owners and workers spent on comfort
  only out of savings, never out of income. Fixed: net profit (sales - wages - inputs - capital
  allowance); a consumption function (lavishness x leisure_income_share of disposable income above
  living costs, plus the wealth channel). Unemployment 5-11% -> 4.4-6.3% on 4 seeds. Tried and
  reverted: production smoothing (stock-adjustment) cut disguised employment (unemployment 33-37%)
  without reducing waste, so **waste is not from production buffers**: next iteration finds where
  goods rot. Also found: rent is a sane ~25% of median income, but only the 20 owners own homes
  (every worker rents): rank 4 (household wealth).

- **Iteration 3** (price cycles). Found: no deflationary trend over 3 years but a ±10-15% price cycle
  over 6-12 months, driven by the upper-layer goods (pharmaceuticals, telecom, software: 2-3x price
  swings). Causes: the cost of capital used the spot price of capital goods (one building project
  triples machinery's price for weeks, and that flowed into every price), and the inventory signal read
  one day's stock (one batch in a thin market swung the ratio tenfold). Fixed: firms price capital at
  the build cost they plan on (follows spot with the planning rate's half-life; investors still compare
  with today's cost); the signal reads a month's average stock. Monthly CPI moves mostly within ±5%;
  mean green facts 5.25 -> 6.25 (4 seeds). Waste: 55% of it is upper services rotting at their makers
  (media, software, telecom sell 0.2-0.5 units a day against capacity of 6-7): the start sizes
  industries by a catalogue plan, not by what people choose at normal-cost prices. Capping their output
  at what sells (tried again) still raises unemployment: rank 2/3 (the structure of demand).

- **Iteration 4** (a settled start that is settled). Found: every seed lost 4-13% of its price level
  in the players' first month. The basket's cost climbs ~30% from day 60 to a peak at day 120-150 and
  falls back by day 180: the fixed 150-day settle handed over economies at the top of their first
  overshoot. Fixed: after settle_days the economy runs on until the price index moved less than
  settle_tolerance (4%) in each of two months running (at most settle_max_days, 300). Seeds settle at
  days 214-274; the first month reads 94-103, no systematic drop. The remaining month-to-month noise
  (±4-5%) is why a 2% tolerance never settles: still rank 6 (price cycles).

- **Iteration 5** (prices that rest). Found: water (a quarter of the basket) moved exactly 1% a day,
  up for a week and down the next: the inventory signal moved at its full speed limit toward any
  target however close (a bang-bang controller), so prices never rested. Fixed: it closes 1/30 of the
  (log) gap a day, still at most 1%. Monthly CPI volatility (sd of monthly changes, 4 seeds) 5.1% ->
  3.1%; real CPIs move about 0.3-0.5% a month, so price cycles stay on the backlog (rank 6).

- **Iteration 6** (water's permanent premium). Found: water sold 30-40% above its full cost for years
  while its plants stood half idle: a fixed cap of 200 units per maker (max_output_stock) let the three
  makers hold at most 600 units against the ~900 a month of sales needs, so the inventory signal read
  "short" forever. Fixed: for goods that keep, the cap never stops a maker below its share of the stock
  the market counts as normal (30 days of its demand); perishables keep the fixed cap (relaxing it for
  them in iteration 3 raised waste). 8 seeds: real wage 1.40 -> 1.59 days of living per day of work,
  green facts 4.75 -> 5.5 on seeds 25-28; unemployment unchanged (~14%, 4-28% across seeds).

- **Iteration 7** (a pro-cyclical fiscal rule). Found: unemployment swung between 5% and 45% within a
  year on one seed; public jobs went from 70 people to none while 76-93 were unemployed and the treasury
  held 105k. The leftover-cash rule only spends above a reserve of 30 days of committed spending, sized
  on the last month: the unemployment benefit raised it exactly when unemployment rose, so public works
  stopped in every slump (a pro-cyclical rule). Fixed: the reserve is sized on a year's average of
  committed spending (a buffer is there to be drawn in a slump). Also: owners' income for the
  consumption function is the cash they take home (wear is a tax deduction, not money handed over).
  diagnose.py now reports year-average unemployment and its swing (more stable than the last 90 days).
  8 seeds: unemployment 11.9% -> 11.7%, its swing (sd of monthly rates) 9.1 -> 8.05 pts, CPI monthly
  volatility 3.7% -> 3.15%, real wage 1.58 -> 1.61. The remaining swing is firms' synchronized
  on-off production (an inventory cycle with far too much amplitude).

- **Iteration 8** (who gets the return to experience). Found: workers were paid per unit of time, so an
  expert doing twice the work earned what a first-day hire earned and the employer kept the whole
  return to experience. Fixed: pay per unit of work (asking wage x skill in that job); at the same price
  per unit of work, the more experienced worker is hired first. Moving income from owners (who spend
  little of it) to workers (who spend most of it) raised demand (Kalecki): on 8 seeds year-average
  unemployment 11.7% -> 2.9-5.6%, its swing 8 -> 1.7-4.7 pts, labour share ~45% -> 65%, top-10% wealth
  98% -> 94-95%. Costs: CPI monthly volatility 3.15% -> 4.4%, real wage 1.61 -> 1.50 (labour costs
  more). Tried and reverted: tapering output as the store fills (unemployment 18%).

- **CPI swings investigated (2026-11-30)**. Monthly CPI volatility ~4.4% (real: 0.3-0.5%). Findings:
  (1) no daily jumps (daily moves < 0.45%): the swings are slow drifts lasting weeks; sampling one day a
  month instead of the month's average adds ~25% (seed 21: 3.0% -> 2.2%). (2) Almost all of it is the
  inventory signal: wages, capital costs and markups barely move; for the upper layers it arrives through
  input costs. (3) The stocks themselves cycle: perishables with large overcapacity (electricity ~14x
  demand, meat ~6x, upper services ~15x) are made in batches sized by capacity, rot, then run out
  (meat: 6x normal stock at day 60, 0.4x from day 110). Electricity, an input to ten goods, carries its
  cycle into all of them. (4) The signal also lags about two months (a month's average + 1/30 of the gap
  a day), so meat was priced dear in its glut and cheap on empty shelves. Tested: a shorter lag scaled to
  shelf life made volatility worse (5.4%: the price follows the stock swings more faithfully); inventory
  elasticity 0.5 instead of 1 cut it only to 3.4%. **Root cause = the same as waste**: perishable
  industries far larger than demand (start sizing by a catalogue plan, not by what people choose) and
  production in capacity-sized batches. Candidate fixes, in order: scrap persistently idle plant
  (capacity follows demand), then produce perishables to demand (now viable once overcapacity is gone),
  then calibrate the inventory elasticity to evidence; publish the CPI as a month's average.

- **Steps 1-3 of the CPI plan (2026-11-30)**. (1) Idle plant retired: plant beyond demand at normal
  utilisation (80%, Fed G.17) wears out idle_scrap_rate a year faster (rule; capital goods, housing and
  banking excluded). (2) Perishables made to demand (rule perishables_to_demand). (3) Inventory
  elasticity 1 -> 0.5 (prices move far less than one-for-one with stocks). 8 seeds, 1 year:
  | | defaults before | step 3 only (new default) | step 1 only | steps 1+2+3 |
  |---|---|---|---|---|
  | unemployment (year avg) | 4.3% | 4.2% | 15.2% | 23.3% |
  | CPI monthly volatility | 4.45% | 3.4% | 5.1% | 3.45% (month-avg 2.95%) |
  | waste / GDP | 21.8% | ~21% | 16.5% | 10.7% |
  | capacity / demand (median) | 3.1x | 3.1x | 1.9x | 2.05x |
  Steps 1 and 2 work as designed (capacity follows demand, far less rot) but the rotting output was
  paying ~15-20% of GDP in wages, and nothing spends in its place: profit tax makes the treasury run a
  surplus in the slump (public works can only hire through job search; leftover transfers are 0 by
  default), and needs-based consumption is satiated. So 1 and 2 ship as switchable rules, off by
  default. **Next**: what replaces that spending (non-satiated consumption, hours that fall as
  productivity rises, or a fiscal stance that spends its surplus), then switch 1 and 2 on.

## Done

| Item | Done in |
|---|---|
| #1 "Why?" buttons · #2 trustworthy indicators · #7 participation explained | 2026-11-28 |
| D-01 tiered deprivation · D-04 owners by 80% cohort · D-05 leftover-treasury choice · D-07 log-scale approval for inflation · D-09 anchored expectations · D-11 (part) epidemics · D-13 labour breakdown · seed divergence | 2026-11-28 |
| S-01 wage Phillips curve · S-02 penalties for all labour · S-09 stability check · S-04 (part) saving channel · S-05 funding and spending strategies · S-10 (part) efficiency onset | 2026-11-29 |
| **G-10, S-07, S-03 root: capital and jobs calibration** (capital ≈ 3 years of GDP earning ≈ 9–10%; labour intensity 2.5; normal-cost prices with the cost of capital; Cournot markups; shutdown rule; investment recorded; projects sized to capital goods on offer; spirits bug) | 2026-11-29 ([notes](calibration-2026-11-29/README.md)) |
| **S-03, #10 model-health card** (12 stylized facts graded with sources) · GDP as value added · gross pay recorded | 2026-11-29 |
| Waste: perishable inputs kept ≤ half their shelf life (27% → 8–15% of GDP); produce to demand as a scenario | 2026-11-29 |
| **G-03, G-04, S-05 aid reach** (reached X of N, coverage cost, funding gap, alerts; "as needed" borrows like an entitlement) | 2026-11-29 |
| **G-05, S-15 public works produce public services** (or infrastructure, or nothing) | 2026-11-29 |
| **G-01 settled start** (150 days, index rebased; prices within 83–109 during play) | 2026-11-29 |
| **G-02, G-14 core inflation; Taylor rule measures and calculation shown** | 2026-11-29 |
| **G-07 levers** (wage subsidy, investment tax credit, minimum income guarantee, public investment) | 2026-11-29 |
| **G-13, D-07 approval reacts to deaths and deprivation** | 2026-11-29 |
| **G-06 cash reserve live** · **G-09, S-10 poverty and scarring indicators** · **S-13 model card** | 2026-11-29 |
| **P-01, P-05 job search and matching** (unemployment 2.4–4.8%, wages rise 2–3% a year with tightness) | 2026-11-29 ([runs](matching-2026-11-29/)) |
| **Q-01 the lab: each module's effect on several seeds** (Lab tab, `scripts/module_impact.py`) · **Q-02 Essentials setup view** with defaults shown | 2026-11-29 ([quick round](panel-2026-11-29-quick6/transcript.md)) |
