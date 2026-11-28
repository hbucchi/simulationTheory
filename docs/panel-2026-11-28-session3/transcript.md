# MBA panel, session 3: "Does it explain real life?" (full transcript)

**Date:** 2026-11-28 · **Model version:** commit `700f02b` on branch `claude/nice-planck-80hu5l` (after the
session-2 fixes: leftover-treasury choice, balanced starting ownership, chained CPI, anchored expectations,
labour breakdown, "Why?" buttons, editorial design)
**Format:** the same 8 MBA students as sessions [1](../panel-2026-11-28/transcript.md) and
[2](../panel-2026-11-28-debate/transcript.md). No fixed teams this time: they argue issue by issue. Brief from
the product owner: **be very critical, but open-minded**. Every persona states what evidence would change
their mind. 10 rounds, then a vote on up to 15 items.

> **For auditors:** the students are **fictional personas** written by Claude (profiles grounded in their
> schools' admissions criteria; see session 2, Appendix B). Their opinions are simulated. **Every number
> they quote is real**: runs of the current code saved in [`data/`](data/), plus two diagnostics the
> facilitator ran during the session. Real-world benchmarks are cited with sources at the end.

---

## Evidence pack

### The runs (200 agents, seed 11 unless marked; rows every 30 days in `data/s3_<name>.json`)

| Run | What it changes | Why |
|---|---|---|
| `default` | nothing (today's defaults) | the out-of-the-box experience |
| `bonds_off` | savers can't buy government bonds | the obvious fix for last session's deflation |
| `bonds_off_s12` | same, seed 12 | replication |
| `recirculate` | treasury spends all leftover cash (public works, then equal transfers) | the old "balanced budget" behaviour |
| `rate_0`, `rate_15` | `bonds_off` with the Taylor rule off and the policy rate fixed at 0% or 15% a year | does monetary policy work? |
| `fiscal_plus` | `bonds_off` + a cash transfer of $20,000 a month to the poorest 30% | does fiscal policy work? |
| `bonds_off_long` | `bonds_off` for 720 days (2 years) | is the economy stable? |
| `default` × 3 seeds | (from the seed investigation, `../seed-investigation/after_270.json`) | |

### Headline results

| Day 270 | default | bonds_off | recirculate | fiscal_plus | rate_15 |
|---|---|---|---|---|---|
| CPI (100 = day 31) | 48.5 | 68.6 | 65.2 | 83.6 | 84.8 |
| Policy rate | 0% | 0% | 0% | 0% | 15% (fixed) |
| Survival & security need | 81% | 81% | **7.5%** | 72% | 85% |
| Treasury cash held | $619k | $518k | $31k | $436k | $442k |
| Public debt | $641k | $0 | **$5.0M** | $0 | $0 |
| Money held by agents | $31k | $78k | $486k | $111k | $112k |
| Capital built | 31.2 | 79.4 | 10.9 | 56.3 | 78.5 |
| Bank loans outstanding | $3.4k | $5.2k | $0.8k | $0.8k | $4.5k |

### Stylized facts vs real economies (average of days 120–270; `data/facts.txt`)

| Measure | default | bonds_off | recirculate | Real-world benchmark |
|---|---|---|---|---|
| Wages ÷ all income | 6% | 5% | 6% | labour compensation ≈ 52–58% of GDP (OECD countries) |
| Consumption ÷ output | 73% | 55% | 85% | household consumption ≈ 52.5% of GDP (euro area) |
| Government spending ÷ output | 13% | 12% | 74% | |
| Wealth: richest 10% hold | 99.2% | 99.4% | 93.1% | 59% (EU), 71% (US) |
| Income Gini | 0.73 | 0.77 | 0.52 | |
| Severe deprivation | 68% | 68% | 7% | 6.4% of the EU population (2024) |
| Unemployment (people, ILO) | swings 0–69% | swings 0–65% | 0% | typically 3–10% |

### Diagnostics run during the session

- `data/diag_long.json`: the 2-year run, every 15 days from day 270 (wage, wage-pressure streak, labour wanted vs offered,
  safety-net spending, treasury, deaths by cause).
- `data/diag_supply.json`: where labour goes at days 150, 300, 400 and 450 of the same run.

---

## Round 1: What changed since last time, and did it help?

**Facilitator:** Since session 2 the team shipped your top items: balanced starting ownership, the chained price index,
anchored expectations, the leftover-treasury choice, the labour breakdown, "Why?" buttons and a new design. Be honest.

**Sofia (Stanford):** Credit where due. Seed spread on prices cut five-fold, the real wage seven-fold. Last time I said
"the seed matters more than the policy". The team went and found the reason, a lottery for market concentration, instead of hiding it
behind averages. That's how you earn trust.

**Elena (HBS):** The "Why?" button is the best thing in the product. I clicked "Why?" on mortgages and it said "nobody
without a home can put down the $3,742 deposit". That is a case discussion in one sentence. I want it on *every* number.

**Kenji (Stanford):** It looks like a business publication now. Instructors will take it seriously in a boardroom. But then I pressed Play on
the defaults and watched prices halve and the central bank sit at zero for nine months. The *first* thing a new user sees
is a deflationary depression they didn't cause. A sim whose default only works after you fix three settings has a broken default.

**Priya (Wharton):** I disagree with the word "broken". The default does exactly what the rules say. The treasury keeps
its taxes, savers lend it their cash, and money leaves circulation. That's the paradox of thrift with a government
attached. Japan lived it. I'd rather teach that than hide it.

**Aoife (TCD):** And I'd answer Priya that it's realistic *as a mechanism* and unrealistic *as a starting point*. No
finance ministry sits on half the country's money stock. In the `default` run the treasury holds $619k while agents hold
$31k. Real treasuries run near zero cash and borrow only what they need. So the mechanism is right, but the magnitude is fantasy.

**Rory (TCD):** I turned off savers' bonds, the "obvious fix". The treasury *still* ends with $518k, because taxes pile up
too. Money held by agents fell from $248k to $78k. It's not one switch, it's the whole fiscal stance.

**Daniel (HBS):** The labour breakdown is the right idea. Hold that thought, though: I'll come back to it in Round 6,
because I think it's hiding something.

**What would change my mind?**
- **Kenji:** "Show me a default that runs a stable, recognisable economy for two years with no settings touched. Then I'll call it a teaching tool."
- **Priya:** "Show me a real economy where the government's cash pile is the size of the private money stock. Then I'll call the default realistic."

**Logged:**
- **S-05 Critique + Recommendation:** the default fiscal stance drains money (a treasury holding about 85–95% of all money). The player should choose a fiscal stance at setup, with a realistic one preselected and explained.

---

## Round 2: Stylized facts. Does it look like any real economy?

**Marcus (Wharton):** I put our numbers next to real ones. This is the table I'd show a regulator:

| | Us | Real |
|---|---|---|
| Wages as a share of income | **5–6%** | 52–58% of GDP |
| Richest 10% hold | **99%** | 59% (EU), 71% (US) |
| Severe deprivation | **68%** | 6.4% (EU) |
| Consumption ÷ output | 55–73% | ≈ 52.5% (euro area) |
| Unemployment | **swings 0–69%** | 3–10% |

One of five is in range. The others aren't off by a little. They're off by a factor of ten.

**Rory (TCD):** The wage share is the one that kills me. Five percent means this isn't a capitalist economy with wage
labour. It's a subsistence economy with a handful of factories. 20 people own everything and almost nobody works for them.
In my farm we had nine employees and I was the smallest business in the valley.

**Priya (Wharton):** Devil's advocate: maybe it's a fine model of a *developing* economy. Lots of own-account work, tiny
formal sector, extreme concentration.

**Aoife (TCD):** Then say so on the box. You can't market it to corporate trainers in Dublin and London as "how the
economy works" and have 68% of people severely deprived. Our students will dismiss everything else after that one number.

**Sofia (Stanford):** **[open-minded]** I'd frame it as a *choice*, not a verdict. Pick a target economy, write down its numbers,
and make the model hit them. That's what central banks do with their models. If the target is "a mid-income OECD
country", these are the calibration targets. If it's "a developing economy", different targets. But never "no targets".

**Elena (HBS):** And the model should check itself. Session 1 asked for a model-health page. It's now the most important item:
before a class, the instructor sees "labour share 5% (real 55%): red".

**Verdict:** consensus that the model doesn't currently resemble the economies the target users live in. Disagreement on
whether a subsistence-economy reading is acceptable (Priya, partly) or not (Aoife, Rory).

**Logged:**
- **S-03 Recommendation:** calibration targets for a named reference economy, and an automatic model-health page that grades each stylized fact red, amber or green.
- **S-07 Critique:** the wage-labour economy is missing. Wages are 5% of income against 52–58% in reality.

---

## Round 3: Does monetary policy work?

**Aoife (TCD):** I ran the cleanest experiment I could: same economy, Taylor rule off, policy rate fixed at 0% in one run
and 15% in the other. Here's what 15 points of interest rate did:

| | Rate 0% | Rate 15% |
|---|---|---|
| CPI, day 270 | 68.6 | **84.8** |
| Real GDP, day 270 | 21.99M | 21.07M (−4%) |
| Capital built | 79.4 | 78.5 |
| Bank loans | $5.2k | $4.5k |

Prices ended *higher* with the high rate. Output fell 4%, which is the right sign but tiny. Investment didn't move. And
the whole banking system has $5k of loans in a $20M economy. In the real economy, rates bite through credit: mortgages, business
loans, asset prices, the exchange rate. We have none of those channels working.

**Marcus (Wharton):** The higher prices have an explanation: cost-based pricing puts the cost of capital into prices.
Raise the rate and every firm's price floor rises. Economists call a short-run version of this the "price puzzle", and it shows up in real data. But in real economies it fades within months as demand cools. Here nothing cools demand,
because nobody borrows.

**Priya (Wharton):** Let me push back on the realism bar. Real firms finance about 80% of investment from their own retained
earnings, not banks. So a weak credit channel isn't crazy.

**Aoife (TCD):** **[concedes partly]** True, and I like that the model reflects it. But "80% internal" leaves 20% at the
margin, and the margin is where policy works. Plus households: the rate should change whether people save or spend.
Nobody here saves *because* of the rate.

**Kenji (Stanford):** And timing. Real policy peaks after 12–18 months, and our runs are nine months long. We're asking a
two-year question with a nine-month instrument.

**What would change my mind?**
- **Aoife:** "Same experiment with credit switched on, over two years, on 10 seeds. If inflation is lower at 15% by month 18, I'll sign off the central bank tab."

**Logged:**
- **S-04 Critique + Recommendation:** monetary transmission is missing. Add bank credit to firms (working capital and investment) and to households, make saving respond to the rate, and fade the cost-of-capital price effect as demand responds. Test: higher rates lower inflation within 12–18 months.

---

## Round 4: Does fiscal policy work?

**Rory (TCD):** I gave the poorest 30% an extra $20,000 a month in cash for nine months ($180k in total):

| | Without | With the transfer |
|---|---|---|
| Real GDP (rolling sum), day 270 | 21.99M | 22.29M (+$304k) |
| Severe deprivation, day 270 | 81% | 72% |
| CPI | 68.6 | 83.6 |
| Capital built | 79.4 | 56.3 |

A real multiplier of about 1.7: each dollar given raised real output by $1.70. The IMF's estimates for advanced
economies are around 0.5–1, and up to about 1.5 for public investment. Deprivation fell 9 points. Plausible!

**Sofia (Stanford):** Plausible at day 270. At day 180 the same calculation gives **8.9**. One seed, two dates, two
stories. A multiplier you can't reproduce isn't a lesson, it's a coincidence. We need the same experiment on many seeds,
reported as an estimate with an error band.

**Priya (Wharton):** And note the crowding out: capital built fell 29%. The transfer bought consumption and higher
prices, not capacity. That's the efficiency-equity trade-off from session 2, again on one seed.

**Elena (HBS):** **[open-minded]** Then the product should *run the experiment for me*. "Policy lab: add this policy,
run 10 seeds with and without, show me the effect ± range." That's the case moment.

**Logged:**
- **S-08 Recommendation:** a policy lab. Any change is tested against the same economy without it on N seeds, reported as an effect with an uncertainty range (multipliers, deprivation, prices). It builds on D-03 and D-12 from session 2.

---

## Round 5: The two-year run blows up

**Daniel (HBS):** I ran the "fixed" economy (savers' bonds off) for two years. Day 300 looks fine. Then:

| Day | Wage | CPI | Labour wanted / offered | Treasury | Deaths (hunger) |
|---|---|---|---|---|---|
| 270 | $149 | 69 | 48 / 10 | $518k | 0 |
| 360 | $260 | 173 | 45 / 9 | $72k | 0 |
| 450 | $923 | 334 | 48 / 4 | $13k | 0 |
| 480 | $1,471 | 310 | 44 / 2 | $6k | 85 |
| 510 | $2,386 | 292 | 38 / 1 | $7k | **132** |

By day 720, 160 of 200 agents are dead. No shock, no war, no policy change.

**Facilitator (diagnostic, `data/diag_long.json`):** Two mechanisms, one after the other:
1. **The wage rule.** Employers can pay for 40–60 units of labour a day, but only 10 and then 1 are offered. The wage rule
   raises its monthly speed by doubling it for every month the shortage lasts, up to +64% a month. The shortage lasted
   **314 days in a row**. A wage that can rise 64% a month for a year is a hyperinflation engine.
2. **The safety net.** The default "food and water safety net" has an "as needed" budget. It paid $120k–300k every 15
   days, drained the treasury from $518k to $6k, and since "as needed" can't borrow, it then paid only what taxes
   brought in. Hunger deaths started at day 455.

**Marcus (Wharton):** Real wages don't do this without money printing. Even in tight labour markets, wages grow
5–10% a year. And there's strong evidence wages rarely *fall*: in one US study, 19.5% of hourly workers had no nominal change in a year. The rule should be
calibrated to a Phillips curve: wage growth tied to the size of the gap, bounded, with downward stickiness.

**Kenji (Stanford):** This is the finding of the day. A trainer runs a two-year case, and halfway through the class 80% of the
population starves for reasons nobody can explain. That ends the product.

**Aoife (TCD):** And the safety net is a fiscal time bomb with no warning light. A real welfare budget shows its
funding gap. Ours just quietly stops paying.

**Logged:**
- **S-01 Critique (bug-level): the wage rule explodes.** Replace the doubling streak with a wage Phillips curve (growth proportional to the labour gap, bounded per year, downward-sticky), and make employers' labour demand respond to the wage.
- **S-09 Recommendation:** a long-run stability test. Every release must run 5 simulated years on several seeds with no shocks and no collapse.
- **S-05** (extended): the safety net shows its funding and warns before it runs dry. Its budget is part of the fiscal stance the player chooses.

---

## Round 6: Why doesn't anyone take the jobs?

**Daniel (HBS):** Back to the labour breakdown. Employers want 50 units of labour; 10 are offered. Why? The facilitator's
diagnostic (`data/diag_supply.json`):

| Day | Autonomous production | Hired by firms | Own business | "Lost" (as shown) | Survival effort beyond capacity |
|---|---|---|---|---|---|
| 150 | 71.8 | 10.5 | 5.4 | 12.2 | 50.6 |
| 300 | 80.7 | 9.7 | 5.7 | 4.0 | 80.5 |
| 450 | 85.7 | 3.8 | 6.0 | 4.4 | 85.7 |

Agents spend 72–86% of all labour fetching their own food and water. And look at the last column: most of that comes from
"survival effort", which uses the agent's *full* labour regardless of how hungry or ill it is. Needs penalties apply
only to labour *sold to employers*. So a starving agent can carry water all day at full strength but can only give an
employer about 15% of its labour.

**Priya (Wharton):** That's not a labour-supply decision, that's an accounting asymmetry. Of course nobody takes the
jobs: the model makes you weak for wage work and strong for fetching water.

**Daniel (HBS):** And the breakdown we celebrated in Round 1 shows "lost 4%". It nets the survival effort against the
loss, so the gross loss of market capacity, about 90%, disappears from view. **[open-minded]** The panel was built
in good faith and the idea is right. But a chart that hides the main finding is worse than no chart.

**Facilitator:** Confirmed. The breakdown reports lost labour net of survival effort. That's a reporting flaw in last session's work, and it's logged as one.

**Sofia (Stanford):** Real hungry people do the opposite. They look for paid work *because* it buys food more efficiently
than growing it, and their productivity suffers in *both*. Penalties must apply to every use of time, or none.

**Logged:**
- **S-02 Critique (bug-level): survival effort ignores needs penalties, and the breakdown hides it.** Apply the same penalties to every use of labour. Report the gross loss and survival effort as separate bars.

---

## Round 7: Who owns what, and who starts a business?

**Rory (TCD):** In the 2-year run the number of agents with *any* assets is 20 on day 150, 20 on day 300 and 20 on day
450. In 15 months, nobody started a business. In Ireland about one firm in ten is new each year, and small firms employ
around half the private workforce. Our economy has no entrepreneurs, only heirs.

**Elena (HBS):** Which explains the 99% wealth share. If the only way to own capital is to be born with it, concentration
can only grow.

**Priya (Wharton):** **[concedes]** I've argued for markets all three sessions. Markets need entry. Without entry and
exit there is no competition, and no creative destruction. Our "investment" is just existing owners
adding plants.

**Marcus (Wharton):** And exit. The firms module tracks firms but none of them go bankrupt: unprofitable ones linger. Bankruptcy is the
mechanism that recycles capital to better uses.

**Logged:**
- **S-06 Recommendation:** firm entry and exit. Workers with savings (or a loan) start small businesses, and loss-making firms fail, with their assets sold. Track entry and exit rates against real ones (around 10% a year).

---

## Round 8: Needs, deprivation and households

**Sofia (Stanford):** The real wage looks healthy: a day's work buys 1.4 days of living. Yet 68% are severely deprived.
Both are true because almost nobody *has* a wage: wages are 5% of income. An average over the lucky few is not a
living standard. We should report the *median* household's income against a poverty line, like Eurostat does.

**Daniel (HBS):** And the efficiency drag. On day 1, before anyone is badly off, 33% of all labour is lost, because every
need, even half-met, drags capacity down and the weights add up to 130%. Real people with a mild headache and an
afternoon slump still work a full day. This one parameter set is quietly crushing the whole labour market.

**Aoife (TCD):** And there are no households. Every agent is a single adult who must cover everything alone. Real
deprivation is measured by household, because families pool income: one wage feeds three.

**Rory (TCD):** **[open-minded]** I wouldn't add families yet. That's a big build. Fix the drag and the survival asymmetry
first, then see how much deprivation is left before adding complexity.

**Logged:**
- **S-10 Critique + Recommendation:** recalibrate the efficiency drag. Mild needs shouldn't cost a third of labour, and losses should start near the warning level. Report median income against a poverty line. (Households are parked until after S-01, S-02 and S-10 are re-measured.)

---

## Round 9: What our users (instructors and trainers) need

**Kenji (Stanford):** Speed. Two simulated years of 200 agents took 2 minutes 22 seconds. A five-year case is six
minutes of watching a progress bar. Trainers need "+1 year" in under 20 seconds.

**Elena (HBS):** Trust before features. An instructor needs to know, before class, that the economy will behave. That's the
model-health page from Round 2, plus a "known limitations" note, which central banks call a model card. Today
we found two bugs that would have ended a class. A trainer would have found them live.

**Marcus (Wharton):** A healthy reference scenario. Ship a default that is a recognisable mid-income economy: wage share
around 50%, unemployment around 5–8%, inflation 2–3%, deprivation under 10%. Then every case is a deviation from a known
baseline, which is how macro is taught.

**Aoife (TCD):** And economy presets for different teaching goals: "OECD economy", "developing economy", "post-war rebuild",
"commodity exporter". Each is calibrated to its own targets.

**Daniel (HBS):** Public services as real production: a health service that employs nurses and produces health, not
cash transfers labelled "health". Health is still the biggest real deprivation, and the state is where most of it is
delivered.

**Priya (Wharton):** Keep the "Why?" buttons, the predict-run-explain loop and the case packs from session 2. They're
still right. But they're useless on top of an economy that starves at month 15.

**Logged:**
- **S-11 Recommendation:** a healthy reference scenario plus calibrated economy presets.
- **S-12 Recommendation:** speed, so that 1 year of 200 agents runs in under 20 seconds.
- **S-13 Recommendation:** a model card: assumptions, calibration targets, known limitations, version history.
- **S-14 Recommendation:** carried over from session 2: predict-run-explain and case packs, after S-01 to S-03.
- **S-15 Recommendation:** public services as real production (a health service with public employees).

---

## Round 10: The vote

Each participant spread 10 points.

| Item | Priya | Marcus | Kenji | Sofia | Elena | Daniel | Aoife | Rory | **Total** |
|---|---|---|---|---|---|---|---|---|---|
| S-01 Fix the wage rule (Phillips curve, bounded, sticky) | 3 | 3 | 2 | 2 | 1 | 1 | 2 | 1 | **15** |
| S-02 Survival effort under penalties; honest breakdown | 2 | 1 | 1 | 2 | 1 | 3 | 1 | 2 | **13** |
| S-03 Calibration targets and model-health page | 1 | 2 | 1 | 2 | 2 | | 2 | | **10** |
| S-04 Monetary transmission (credit, saving) | 1 | 2 | | | | | 3 | | **6** |
| S-05 Fiscal stance chosen at setup; safety-net funding gap | 1 | 1 | | | 1 | 1 | 1 | 1 | **6** |
| S-06 Firm entry and exit | 2 | | | | 1 | | | 3 | **6** |
| S-11 Healthy reference scenario and presets | | 1 | 2 | | 1 | | 1 | | **5** |
| S-09 Long-run stability test | | | 1 | 2 | | 1 | | | **4** |
| S-10 Recalibrate efficiency drag; median income vs poverty line | | | | 1 | | 2 | | 1 | **4** |
| S-08 Policy lab (seeds, effect ± range) | | | 1 | 1 | 1 | | | | **3** |
| S-12 Speed | | | 2 | | | | | | **2** |
| S-13 Model card | | | | | 2 | | | | **2** |
| S-15 Public services as real production | | | | | | 2 | | | **2** |
| S-07 Wage-labour economy (labour share) | | | | | | | | 2 | **2** |
| S-14 Predict-run-explain, case packs | | | | | | | | | **0** |
| **Total** | 10 | 10 | 10 | 10 | 10 | 10 | 10 | 10 | **80** |

**Reading the vote**
- The top two are **bugs** that end a two-year class (S-01, S-02). Every participant voted for both.
- S-07 got few votes *as a separate item* because the panel expects S-01, S-02 and S-10 to raise the wage share by
  themselves. They asked for it to be measured after those fixes, not built separately.
- S-14 got zero this time, and not because they changed their minds. Their words: "Cases on a broken economy are
  worse than no cases. Fix the engine first."

## Closing lines

- **Kenji:** "I came in calling the default broken. I leave thinking the *engine* is mostly sound and three rules are wrong. That's fixable."
- **Priya:** "The deflation was a lesson. The starvation was a bug. The product has to know the difference, and today it couldn't."
- **Aoife:** "Make the central bank matter and I'll bring this to my old colleagues."
- **Daniel:** "The labour breakdown found its own blind spot within one session. Keep building tools like that."
- **Sofia:** "Measure everything twice, on ten seeds. You're closer than you think."
- **Rory:** "Let my workers start businesses."
- **Elena:** "Put a 'Why?' on the model itself: a page that tells me whether to trust it today."
- **Marcus:** "Calibrate, then teach."

---

## Sources for the real-world benchmarks

- Labour share: [OECD, *Has the labour share declined?*](https://www.oecd.org/en/publications/has-the-labour-share-declined_2dcfc715-en.html); [Figure.NZ, labour compensation share of GDP, OECD countries](https://figure.nz/chart/Ux5zzIjYiN6S2xB6-0P9QwZ6rwN5wfZhF) (third-party chart, indicative)
- Consumption share: [Trading Economics / Eurostat, euro area household consumption](https://tradingeconomics.com/euro-area/final-consumption-expenditure-of-households-non-profit-institutions-serving-households-eurostat-data.html)
- Wealth concentration: [Statista / World Inequality Database, share of wealth held by the richest 10%](https://www.statista.com/chart/34240/share-of-wealth-held-by-the-richest-10-percent/); [Our World in Data](https://ourworldindata.org/grapher/wealth-share-richest-10-percent)
- Deprivation: [Eurostat, people at risk of poverty or social exclusion in 2024](https://ec.europa.eu/eurostat/web/products-eurostat-news/w/ddn-20250430-2); [Eurostat, material deprivation and economic strain](https://ec.europa.eu/eurostat/statistics-explained/index.php/Living_conditions_in_Europe_-_material_deprivation_and_economic_strain)
- Fiscal multipliers: [IMF Working Paper 2023/240](https://imf.org/-/media/Files/Publications/WP/2023/English/wpiea2023240-print-pdf.ashx); [IMF Regional Economic Outlook, May 2018, ch. 4](https://www.imf.org/-/media/files/publications/reo/whd/2018/may/wreo0518-chp4.pdf.md)
- Monetary transmission lags: [CEPR VoxEU, monetary policy transmission in the euro area](https://cepr.org/index%2Ephp/voxeu/columns/monetary-policy-transmission-euro-area-why-time-its-different); [IMF Working Paper 2023/204](https://www.imf.org/-/media/files/publications/wp/2023/english/wpiea2023204-print-pdf.pdf.md)
- Wage rigidity: [Federal Reserve FEDS 2016-001](https://www.federalreserve.gov/econres/feds/files/2016001r1pap.pdf); [Jo, Downward Nominal Wage Rigidity in the United States](https://www.k-state.edu/economics/about/seminars/docs/Jo_DNWR_in_the_US.pdf)
- Investment finance: [Money and Banking, *Sources of finance: internal versus external*](https://moneyandbanking.com/commentary/2018/8/17/sources-of-finance-internal-versus-external)
