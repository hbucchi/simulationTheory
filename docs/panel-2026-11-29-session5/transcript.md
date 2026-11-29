# MBA panel, session 5: "Is it a real economy now?" (full transcript)

**Date:** 2026-11-29 · **Model version:** branch `claude/nice-planck-80hu5l` after the backlog work of the day
(capital and jobs calibration, model-health card, aid reach, public services, settled start, core inflation,
new fiscal levers, approval that counts deaths)
**Format:** the same 8 MBA students as sessions [1](../panel-2026-11-28/transcript.md),
[2](../panel-2026-11-28-debate/transcript.md), [3](../panel-2026-11-28-session3/transcript.md) and the
[policy game](../policy-game-2026-11-29/transcript.md): Elena and Daniel (Harvard), Aoife and Rory (Trinity College
Dublin), Priya and Marcus (Wharton), Kenji and Sofia (Stanford). Brief: **very critical, open-minded**, each
states what evidence would change their mind. 8 rounds, then a vote of 10 points each.

> **For auditors:** the students are **fictional personas** written by Claude; their opinions are simulated.
> **Every number they quote is real**: runs of the current code in [`data/`](data/) and in
> [`../calibration-2026-11-29/`](../calibration-2026-11-29/README.md).

---

## Evidence pack

| Run | What it is | File |
|---|---|---|
| Default, a year of play | 200 agents, settled start (150 days), then 360 days with no setting touched; seeds 11–14 | `data/default_360.jsonl` |
| Settled start | CPI during the first 300 days of play, seeds 11–14 | `data/settled_300.jsonl` |
| Levers | seed 12, settled, then 120 days: baseline, 30% wage subsidy, 30% investment credit, 10 units a day of public works building infrastructure | `data/levers_s12.jsonl` |
| Rates | seeds 12–13, settled at 2%, then 180 days at 0% or 10% (Taylor rule off); again with capital goods made to order | `data/rates_*.jsonl` |
| Producing to demand | seed 12, 240 days: stocking by capacity (default) vs three produce-to-demand variants | `data/var_*_s12.jsonl` |
| Calibration | before/after tables, waste breakdown, 450-day stability on four seeds | `../calibration-2026-11-29/README.md` |

### The default economy, a year after players take over (average of the last 90 days)

| Fact | Seed 11 | Seed 12 | Seed 13 | Seed 14 | Real economies | Session 3 (seed 11) |
|---|---|---|---|---|---|---|
| Labour share of GDP | 56% | 53% | 56% | 49% | 50–65% | wages 6% of income |
| Capital ÷ a year of GDP | 2.9 | 2.8 | 2.9 | 3.3 | ≈ 3 | 0.1–0.9 |
| Net return on capital | 8.6% | 10.5% | 9.0% | 9.6% | 5–10% | 65–3,300% |
| Investment ÷ GDP | 18.5% | 18.6% | 21.4% | 13.8% | 20–25% | |
| Consumption ÷ GDP | 57% | 52% | 56% | 51% | 55–70% | 73% of gross output |
| People in serious need | 0.3% | 0.7% | 0.2% | 0.6% | 2–7% (EU) | 81% |
| Inflation (12 months) | −5.5% | −1.5% | +1.0% | −10.8% | 0–5% | CPI 48.5 |
| Unemployment (ILO) | 7.1% | 0% | 0% | 0% | 3–10% | |
| Days of living a day's work buys | 1.32 | 1.38 | 1.32 | 1.40 | 1.5–3 | |
| Below 60% of median income | 0% | 0% | 0% | 0% | 10–20% | |
| Wealth of the richest 10% | 98.7% | 99.3% | 99.1% | 99.0% | 50–75% | 99% |
| Deaths | 0 | 0 | 0 | 0 | ≈ 0 | |
| **Model health: green / amber / red** | 8 / 1 / 3 | 7 / 2 / 3 | 8 / 1 / 3 | 5 / 3 / 4 | | 1 of 5 in range |

Also from the runs: the nominal wage starts at $181.3 and ends at $181.0 on every seed; the policy rate (Taylor
rule) stays between 0% and 2.7%; the treasury falls from $475–634k to $155–340k with no debt; approval 75–84%.

---

## Round 1: What changed, and does it hold up?

**Facilitator:** The team worked the ranked backlog: capital and jobs, the model-health card, aid reach, public
services, the settled start, core inflation, new levers and approval. Then they ran the default for a year on four seeds.

**Kenji (Stanford):** Session 3, I asked for a default that runs a stable, recognisable economy for two years with
no settings touched. They ran 450 days on four seeds: no deaths, the wage within its cap, prices between 90 and 150.
And the health card shows 7 or 8 green facts out of 12 where session 3 managed one out of five. I said I'd call it
a teaching tool. It's a teaching tool.

**Priya (Wharton):** Capital is three years of GDP and earns 9–10%. Last time it earned 65 to 3,300%, which meant any
lesson about investment was fiction. The calibration notes even show the dead ends: labour intensity 3 left people
earning less than a day of living per day of work, and intensity 2 left a fifth of workers without jobs. That's how a
calibration should be documented.

**Aoife (TCD):** Then I'll be the one who reads the red rows. Unemployment is 0% on three seeds. Nobody is below
60% of median income. The top 10% own 99% of the wealth. Those three together describe a planet where every worker
earns the same wage and owns nothing. And the wage itself, $181.3 to $181.0 in a year: a frozen nominal wage is not
a labour market.

**Elena (HBS):** I'd frame that differently. The card *tells* you those three are wrong, with sources. Last session
we had to find them ourselves in a spreadsheet. A model that knows where it's unrealistic is more useful in class than
one that pretends.

**What would change my mind?**
- **Aoife:** "Unemployment between 3 and 10% that comes from people searching for jobs, and a wage that moves with it."
- **Kenji:** "The same health card on ten seeds, with the spread. Four seeds is a start."

---

## Round 2: The labour market is still a spot market

**Rory (TCD):** Here's why unemployment is zero. Labour is sold every day like vegetables. Firms' job capacity is
above the labour force, so everyone who offers labour sells it. There's no search, no matching, no separations. Real
labour markets have people between jobs even at full employment: that's the 4–5% "natural" rate.

**Marcus (Wharton):** And it breaks the central bank. The Taylor rule reads 0% unemployment against 5% normal, so
the output gap says "overheating": plus 10 points of gap, half of it into the rate. It's only saved by deflation
pulling the other way. A central bank whose inputs are wrong by construction is a lesson in the wrong direction.

**Daniel (HBS):** Seed 11 shows 7.1% unemployment on average over the last 90 days, so it isn't impossible here.
But it comes from a demand slump in a few weeks, not from a steady flow of people between jobs.

**Sofia (Stanford):** The fix is textbook: a matching function. Each month some jobs end (2–3%), and the unemployed
find jobs at a rate that rises with vacancies per job seeker. That gives a Beveridge curve and a natural rate. And
it gives the wage something to react to: vacancies against job seekers instead of "funded jobs minus labour offered",
which is zero by construction.

**Logged:**
- **P-01 Missing mechanism (root): job search and matching.** Separations and a hiring rate that depends on
  tightness (vacancies ÷ job seekers); unemployment from flows; the wage reacts to tightness. Test: 3–8%
  unemployment in the default; a Beveridge curve in a recession.
- **P-05 Calibration: the nominal wage is frozen.** $181.3 → $181.0 in a year on every seed. Follows from P-01 (no
  measured gap) and expectations being off by default (no indexation to inflation).

---

## Round 3: Rates still don't move investment

**Aoife (TCD):** Session 3's vote put monetary transmission in the top four. Look at `rates_*.jsonl`: policy rate 0%
versus 10% for six months. Investment 13.7% and 14.5% of GDP at 0%, 13.5% and 13.4% at 10%. The same plant built.
The team even tried making machinery to order so that orders could fall. Investment came out *higher* at 10%.

**Priya (Wharton):** But read the diagnostic before you call it broken. At 10% the median Tobin's q falls from about
1.5 to 0.7–1.0, and the number of industries worth building drops from 23 to 13–20. The *price* signal works.
The *quantity* doesn't, because builders with cash still find industries where q stays above 1: concentrated ones,
where q runs into the tens.

**Marcus (Wharton):** Which is half-realistic. In real life high rates don't stop all building. They stop the
marginal projects. What's missing is the margin: real firms invest gradually, in proportion to how far q is above 1,
with adjustment costs. Here it's all or nothing per project, and cash is the constraint.

**Aoife (TCD):** And savers have no portfolio choice. At 10% a deposit or a bond should pull money *away* from
building. Here the comparison happens only for borrowed money.

**Kenji (Stanford):** I respect that they reverted the made-to-order change because it didn't deliver. Shipping a
rule labelled "how rates reach investment" that doesn't would have been worse.

**What would change my mind?**
- **Aoife:** "10% vs 0% on ten seeds: investment at least a fifth lower by month six, and inflation lower by month 18."

**Logged:**
- **P-02 Missing mechanism (root): an investment function and portfolio choice.** Investment proportional to (q − 1)
  with adjustment costs; savers split wealth between deposits, bonds and equity by expected returns; then the
  credit channel (firm working capital, household loans) from the old backlog.

---

## Round 4: Where the money goes, and where it doesn't

**Daniel (HBS):** The finding of the day for me is in the calibration notes. A quarter of everything produced was
being thrown away: two thirds of the electricity. They traced it to firms hoarding perishable inputs and cut the waste
to 8–15%. Then they tried "produce only what sells", and the economy collapsed: employment down to a quarter in one
variant, 85–90 deaths in another.

**Sofia (Stanford):** That's the paradox of thrift, live. Firms replace only what sold, so they hire fewer people,
who buy less. It's a better Keynes lesson than any slide. I want it in a case pack.

**Elena (HBS):** But it also shows the economy runs on overproduction. If owners kept spending their profits,
producing to demand would be stable. Owners here earn about half of GDP and spend little of it. That's why the wealth
of the top 10% sits at 99%: profits pile up with the owners and never come back as demand.

**Priya (Wharton):** Careful: in real economies the rich *do* save most of their income. The difference is that
savings come back as investment through banks and markets, and some as consumption of luxuries. Here neither
channel is wide enough. It's P-02 again from the other side.

**Logged:**
- **P-04 Missing mechanism (root): profits recycled into spending.** Owners' consumption out of wealth (a wealth
  effect), dividends that households spend, savings that fund investment (with P-02). Test: producing to demand
  becomes stable and waste falls below 5%.

---

## Round 5: Inequality: identical workers, owners with everything

**Rory (TCD):** Relative poverty is 0% on all four seeds. Every worker has the same capacity and earns the same
wage, so no one's income is below 60% of the median. Meanwhile 99% of the wealth is with the top tenth. Real
societies have a wage distribution *and* a middle class that owns houses and pensions.

**Elena (HBS):** In a class on inequality you can't use this yet. You can use it for "who captures a subsidy",
though: the 30% wage subsidy raised GDP 18% and investment to 19.8% of GDP, and the real wage didn't move
(1.21 → 1.20). At full employment, the subsidy went to profits. That's a real incidence result: the Kurzarbeit
debate in one chart.

**Daniel (HBS):** I want the chart, then: who gained from each policy, by wealth group. The data is there.

**Logged:**
- **P-03 Missing mechanism: different workers and household wealth.** Skills and experience that set different
  wages (the specialisation module is a start); households holding houses and pension funds, so wealth is spread
  more like real economies (top 10%: 50–70%).
- **P-12 Tool: who gained.** For any policy, the change in income and wealth by group (bottom 50%, middle 40%, top 10%).

---

## Round 6: The new levers

**Marcus (Wharton):** The levers we asked for in the policy game are there, and they behave. Investment credit at
30%: investment from 12.5% to 15.7% of GDP, 32% more plant built, for $155k over four months. Public works building
infrastructure: productivity up 5.8% in four months, but GDP 7% lower and deprivation up from 0.3% to 2.5%, because
the labour came out of production. Crowding out before the payoff: that's the real trade-off of public investment.

**Kenji (Stanford):** And now public works produce something. In the policy game we paid 69 people to produce
nothing while others died of thirst. Now the default is a public service for whoever needs it most, and "nothing" is
there on purpose, as Keynes's holes.

**Sofia (Stanford):** One complaint: four months on one seed is an anecdote. "+18% GDP" for the wage subsidy needs a
range, or students will quote it as a law.

**Aoife (TCD):** And a payback horizon for infrastructure. Students will turn it off after month two because GDP
fell. Show them when it pays back.

**Logged:**
- **P-07 Tool (carried, now urgent): policy lab.** Every lever with and without on N seeds, the effect with a range.
- **P-13 Indicator: payback of public investment.** Productivity gained against output lost, with the break-even month.

---

## Round 7: Settled start, inflation gauge, aid reach

**Daniel (HBS):** The settled start fixes what wrecked round one of the policy game. Prices during play stay within
93–109 of the takeover level on three seeds. But seed 14 fell to 83 within six months, and core inflation there read
−26% a year. Core isn't always steadier than headline here: on seed 12 it was −4% when headline read +11.5%.

**Priya (Wharton):** Because prices in this economy cycle ±5–10% over a few months: the inventory signal overshoots.
A trimmed mean can't fix a real cycle, only a single spike. Damp the cycle and both gauges calm down.

**Elena (HBS):** The aid-reach work answers what Kenji found in the game: every policy card now says "reached X of N
eligible" and what covering all of them would cost, and a red alert names the policy when it runs short. And "as needed" now borrows like an entitlement,
which is how real safety nets are funded.

**Rory (TCD):** And approval finally notices deaths. Two deaths per thousand people in a month take a quarter off.

**Marcus (Wharton):** One thing nobody warns you about: the treasury falls from about $600k to $155–340k in a year
with no debt. That's a structural deficit, invisible until the cash runs out. Same story as G-03, one level up.

**Logged:**
- **P-06 Calibration: price cycles.** Damp the inventory signal (speed, elasticity, perishable targets) until
  monthly inflation moves like real data; then core inflation earns its keep.
- **P-09 UX: fiscal runway.** "At this pace the treasury empties in N months", next to the budget.

---

## Round 8: The vote

Each participant spread 10 points over the items from this session and the open backlog.

| Item | Priya | Marcus | Kenji | Sofia | Elena | Daniel | Aoife | Rory | **Total** |
|---|---|---|---|---|---|---|---|---|---|
| P-01 Job search and matching (natural unemployment; wage reacts) | 2 | 3 | 2 | 2 | 1 | 2 | 2 | 3 | **17** |
| P-02 Investment function and portfolio choice (rates matter) | 3 | 3 | 1 | 1 | | | 4 | 1 | **13** |
| P-04 Profits recycled into spending | 2 | 1 | 1 | 2 | 2 | 1 | | 1 | **10** |
| P-03 Different workers and household wealth | | | | | 2 | 2 | 1 | 3 | **8** |
| P-07 Policy lab (seeds, effect ± range) | 1 | | 2 | 3 | 1 | | 1 | | **8** |
| P-06 Damp price cycles | 1 | 1 | 1 | 1 | | 1 | | | **5** |
| P-12 Who gained (incidence by wealth group) | | | | | 2 | 2 | | 1 | **5** |
| Team game mode in the interface (old #12) | | | 2 | 1 | 1 | | | | **4** |
| P-09 Fiscal runway warning | | 2 | | | | 1 | | | **3** |
| P-13 Payback of public investment | | | | | | | 2 | | **2** |
| Firm entry and exit (old #10) | 1 | | | | 1 | | | | **2** |
| Speed (old #16) | | | 1 | | | 1 | | 1 | **3** |
| **Total** | 10 | 10 | 10 | 10 | 10 | 10 | 10 | 10 | **80** |

**Closing statements**

- **Kenji:** "It's a teaching tool now. The next step is making its results trustworthy: seeds and ranges."
- **Priya:** "The supply side is credible. The demand side, where profits and savings go, is the frontier."
- **Aoife:** "Until rates move investment, I'd teach monetary policy with a caveat on the slide."
- **Elena:** "Use the health card on day one of the course. It teaches what an economy should look like."
- **Rory:** "Give the workers different skills and a house, and you'll have an inequality module."
- **Sofia:** "The paradox-of-thrift scenario is the best Keynes demo I've seen. Package it."
- **Marcus:** "Fix unemployment first: every policy lesson routes through it, the central bank most of all."
- **Daniel:** "The day's best moment was the team reverting a change that didn't work. Keep doing that."

---

## Sources for the real-world ranges

OECD and ILO labour income share; Penn World Table 10 (capital-output ratios); Gomme, Ravikumar and Rupert (2011),
"The return to capital and the business cycle"; World Bank (gross fixed capital formation % of GDP); Eurostat (severe
material deprivation; at-risk-of-poverty rate); World Inequality Database (top 10% wealth shares); Dallas Fed
trimmed-mean inflation; Bom and Ligthart (2014), "What have we learned from three decades of research on the
productivity of public capital?"; Mortensen and Pissarides (1994) on job matching; Tobin (1969) and Hayashi (1982)
on q and investment.
