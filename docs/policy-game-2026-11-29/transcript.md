# The policy game: two teams run the economy month by month (session 4)

**Date:** 2026-11-29 · **Model version:** commit `ecdec68` (branch `claude/nice-planck-80hu5l`), after the fixes listed in
[`../fixes-2026-11-29/CHANGES.md`](../fixes-2026-11-29/CHANGES.md)
**Format:** the same 8 MBA students as sessions 1–3, as two teams of policy makers and bankers:
- **Team A, "Markets & Evidence":** Wharton + Stanford (Priya, Marcus, Kenji, Sofia).
- **Team B, "Institutions & People":** Harvard + Trinity (Elena, Daniel, Aoife, Rory).

Each team got its own copy of the same economy (200 agents, seed 11) after the 30-day price-discovery warm-up. They
played **15 months, deciding every month**, using only the levers the game offers: taxes, benefits, public works,
spending policies, how bonds are issued, the policy rate, bank lending rules. There were **5 rounds** of 3 months,
each followed by a debrief.

> **For auditors:** the students are **fictional personas** written by Claude; their reasoning is simulated. **Every
> decision was actually applied** to the simulation through the same functions the game's interface uses
> ([`game.py`](game.py)), and **every result is real**. Each team's month-by-month log, with its decisions and notes,
> is in [`log_A.json`](log_A.json) and [`log_B.json`](log_B.json), and the final tables are in
> [`scorecard.txt`](scorecard.txt). One seed, one playthrough: these are two stories, not a statistical result.

---

## What they inherited (day 30)

Unemployment 41% of the labour force (82 of 200 unemployed). Wage $180 a day. Price index 100. Treasury $100k, no debt.
Policy rate 0% (Taylor rule on). 3 banks with $1.8k of loans. Top 10% hold 97% of wealth.

## Final scorecard (after 15 months)

| | Team A (Wharton + Stanford) | Team B (Harvard + Trinity) |
|---|---|---|
| Deaths | **30** | **0** |
| Real output, 15 months | 17.3M | 21.1M |
| Average unemployment (ILO) | 67% | 63% |
| Average / peak deprivation (survival & security) | 29% / 82% | 4% / 16% |
| New capacity built | 87.7 | 199.8 |
| Tax collected | $1.7M | $3.7M |
| Final public debt | $1.70M | $0.13M |
| Final approval | 52% | 61% |

## Month-by-month decisions

| Month | Team A | Team B |
|---|---|---|
| 1 | Profit tax 15% → 8% | Public works 10 units/day; bonds keep a 30-day cash buffer |
| 2 | Benefit 40% → 30% | Public health service, $20k/month |
| 3 | Production tax 5% → 2% | Cheaper bank credit: loan spread 5% → 2%, lend up to 80% of a month's income |
| 4 | Public works 5 units/day (experiment) | Policy rate set manually to 6% |
| 5 | Public works 10 | Rate back to 2% |
| 6 | Production tax back to 4% | Bonds only when an expense lacks cash |
| 7 | No change (clean read) | Profit tax 15% → 20% |
| 8 | Rate 4% (override the Taylor rule) | Public works 15 |
| 9 | Rate 2%; benefit back to 40% | No change |
| 10 | Safety net: $60k/month budget | Public works 20 |
| 11 | Safety net $150k; bonds keep a cash buffer | Profit tax 20% → 17% |
| 12 | Public works 20 | No change |
| 13 | Water aid in kind, $60k/month | Rate 4% |
| 14 | Aid shared equally (not neediest first); public works 10; public water service $60k | No change |
| 15 | Bonds only when an expense lacks cash | Safety net shared equally |

---

## Round 1 (months 1–3): first moves

| End of month 3 | Team A | Team B |
|---|---|---|
| Unemployment | 86% | 77% |
| Price index | 115.5 | 119.1 |
| Treasury / debt | $28k / $0 | $214k / $201k |
| Private employees | 11 | 10 |
| Public employees | 0 | 20 |
| Bank loans | $10.5k | $10.3k |

**Debrief**

**Priya (A):** We cut profit tax to 8% to pull in investment, and capacity built went up a little: 6.7, then 4.5, then 5.4 a month. Meanwhile private employment collapsed from 44 to 11. Taxes weren't the problem.

**Marcus (A):** In month 1 both economies' prices jumped: +47% for us, +68% for them. Neither of us did that. The economy was still finding its prices after the 30-day warm-up. **Feedback: the game hands you an economy that isn't settled yet.**

**Rory (B):** We made credit cheaper and nothing happened. Loans stayed around $10k. Nobody here wants to borrow.

**Aoife (B):** Which is what we said last session: no credit channel. Cheaper credit is a lever attached to nothing.

**Elena (B):** Public works employ 20 people and kept our unemployment 9 points below A's. Our cash buffer means we can keep paying.

**Kenji (A):** UX note: I had to dig to find that the problem was job capacity: firms could use 14 units of labour and 90 were offered. That should be on the dashboard as the headline problem, not hidden in a "Why?".

**Logged:**
- **G-01:** the economy isn't settled at the end of the warm-up (prices +47–68% in month 1).
- **G-08:** looser credit had no effect: there's no demand for loans.
- **G-10:** a structural shortage of jobs (14 job units for 90 offered) dominates everything.

---

## Round 2 (months 4–6): dose-response and a monetary mistake

| End of month 6 | Team A | Team B |
|---|---|---|
| Unemployment | 68% (65% a month earlier) | 65% (60% a month earlier) |
| 3-month inflation (yearly pace) | −16% | −51% |
| Policy rate | 0% (rule) | 2% |
| Debt | $113k | $283k |
| Private / public employees | 26 / 20 | 33 / 20 |
| Approval | 55% | 59% |

**Debrief**

**Sofia (A):** Our public-works experiment worked as an experiment. 5 units took unemployment 86% → 81.5%; 10 units, plus a recovery in private hiring, took it to 65%. We can now read a dose-response curve.

**Aoife (B):** And I owe the room a confession. The 3-month inflation pace read +103%, so I raised the rate to 6% by hand. The next month the same gauge read −85%. I tightened into a price fall. **Feedback: the 3-month yearly pace whipsaws by 180 points in a month. A central banker needs a 12-month or a "core" (trimmed) measure.**

**Marcus (A):** For the record, the Taylor rule didn't move at all. It needs 3 months of index data, and by then the spike had reversed. Doing nothing was right by accident.

**Kenji (A):** Approval rose when unemployment fell, from 52% to 59%. Voters here reward jobs, not tax cuts.

**Logged:**
- **G-02:** the inflation measure the players see is too noisy for policy.

---

## Round 3 (months 7–9): stagflation and the first Taylor-rule fight

| | Team A end of month 8 | Team A end of month 9 | Team B end of month 9 |
|---|---|---|---|
| Unemployment | 71% | 76% | 72% |
| Price index | 109.4 (yearly pace 82% → 19% after the hike) | 102.1 | 100.9 |
| Deprivation | **16.5%** | **55%** | 1% |
| Debt | $142k | $239k | $198k |
| Treasury | $2k | $1.4k | $183k |
| Approval | 52% | 57% | 60% |

**Debrief**

**Marcus (A):** In month 8 prices were rising at an 82% yearly pace, and the Taylor rule said 0%, because unemployment of 64% outweighs inflation in its formula. That's stagflation, and the rule can't resolve it. I overrode it with 4%. Inflation fell to a 19% pace in a month. Unemployment rose to 71% and deprivation to 16.5%. It behaved like a textbook, on one seed.

**Sofia (A):** I abstained. With no credit channel, I don't know *how* the rate did that. Probably the saving channel: higher real rates made people stop stocking up. That's a mechanism, but a thin one.

**Elena (B):** We raised profit tax to 20% and revenue went to a record $269k, and debt fell $80k. Rory said investment would collapse; capacity built was 9 and then 16.5. It didn't.

**Rory (B):** One seed. Ask me again on ten.

**Daniel (B):** Notice that Team A's deprivation started climbing *before* their rate hike. Something is building up in their economy that a monthly report doesn't show.

**Logged:**
- **G-14:** the Taylor rule reads the old units-based unemployment measure and outputs 0% in stagflation without explaining why. Show its calculation and let players choose its measures.

---

## Round 4 (months 10–12): the downturn hits, and the buffers decide

| | Team A end of month 11 | Team A end of month 12 | Team B end of month 12 |
|---|---|---|---|
| Unemployment | 58% | 42% | 52% |
| Deprivation | **73%** | **82%** | 10% |
| Deaths so far | 1 | 1 | 0 |
| Debt | **$875k** | **$1.09M** | $198k |
| Treasury | $321k | $327k | $240k |

**Debrief**

**Priya (A):** At the end of month 9 both economies had lost their private jobs again: 9 and 7 employees. Ours went into a spiral: deprivation 17% → 55% → 75% over months 8–10. Theirs stayed at 1%.

**Aoife (B):** Because our treasury held a 30-day cash reserve. Your treasury was at $1.4k, and your safety net is "as needed".

**Kenji (A):** Which is the next piece of feedback: **"as needed" means "only from cash on hand: it can't borrow"**. Nothing in the game warned us that our safety net had stopped paying. We found out from the deprivation number, a month late.

**Sofia (A):** So we gave it a budget, $60k and then $150k, which bonds can fund, and switched to a cash buffer. Debt went from $347k to $875k in a month. Deprivation stayed at 73%.

**Daniel (B):** Then I clicked "Why?" on your deprivation number: 111 thirsty and 105 hungry. Water costs $212, a day's wage is $177, and most of you don't have a wage. You spent $319k a month and got 73% deprivation; we spent $255k and got 6%. Once people are hungry and weak, it costs much more to bring them back. That's hysteresis, and it's realistic.

**Elena (B):** We learned that we can't change the cash-reserve rule during the game, though. It's a setup setting. We'd have liked to lower it once debt was safe.

**Logged:**
- **G-03:** the "as needed" safety net silently stops paying when cash runs out.
- **G-06:** the cash reserve isn't changeable in game.
- **G-09:** hysteresis is realistic, but invisible: show "scarring" (time spent deprived, lasting losses).

---

## Round 5 (months 13–15): the worst month, and the fix

| | Team A end of month 13 | Team A end of month 14 | Team A end of month 15 | Team B end of month 15 |
|---|---|---|---|---|
| Deaths in the month | **26** | 3 | 0 | 0 |
| Deprivation | 79% | **27%** | 17% | 14.5% |
| Unemployment | 48% | 60% | 69% | 61% |
| Debt | $1.38M | $1.70M | $1.70M | $0.13M |

**Debrief**

**Kenji (A):** Month 13 was the worst of the game: 26 deaths, 19 of thirst and 8 of hunger, while we spent $360k a month on support. Then I looked at who the aid reached: **the safety net reached 3 people the day before, the water aid 9, and 110 were thirsty.** "Neediest first" gives a few people their whole shortfall and nobody else gets anything.

**Priya (A):** And we were paying 69 people in public works who *produce nothing*, while people died of thirst. Real governments don't hire people to dig holes during a famine. They hire them to run water and clinics.

**Sofia (A):** So we spread the aid equally, moved 10 units of public works into a public water service, and deprivation fell from 79% to 27% in one month. Deaths fell from 26 to 3. It was the best decision of the game, and it came from reading the delivery data, not the macro data.

**Daniel (B):** We copied the equal-shares switch for our own safety net in the last month. Our deprivation had crept from 6.5% to 16% with "neediest first".

**Aoife (B):** And I raised rates to 4% in one step, once prices had risen two months in a row. The second time, I waited for a trend.

**Marcus (A):** Our debt is $1.7M and the economy is shrinking. r is 3% and g is negative, so that debt grows faster than the economy unless we run a surplus. Next year's team inherits a fiscal crisis.

---

## Final debrief: feedback and suggestions

**What felt realistic**
- **Elena:** "Buffers decide recessions. The team with a cash reserve weathered the same shock without a single death."
- **Marcus:** "Raising rates lowered prices and raised unemployment. The Taylor rule froze in stagflation, as it would in reality."
- **Daniel:** "Hysteresis: the longer people stay deprived, the more it costs to bring them back."
- **Aoife:** "Noisy data led me into a policy mistake. Central bankers know that feeling."
- **Rory:** "Higher profit tax didn't kill investment in a demand-starved economy. That's a real debate, and the game took a side we could argue about."

**What didn't**
- **Kenji:** "60% unemployment for 15 months. No real economy runs that long with a jobs shortage that size without mass emigration or revolt. It's the capital shortage from session 3, still there."
- **Priya:** "Public works produce nothing. Government employment should produce public services."
- **Sofia:** "Cheaper credit did nothing because nobody borrows."
- **Aoife:** "The safety net stopped paying without telling anyone."
- **Rory:** "Approval was 52% with 30 deaths and 61% with none. Deaths should be politically catastrophic."
- **Elena:** "The first month's price spike isn't policy; it's the model settling. Start us from a settled economy."

**What they wanted to do but couldn't**
- **Priya:** "A wage subsidy: pay firms to hire."
- **Rory:** "An investment tax credit, and public investment that raises productivity (roads, power)."
- **Daniel:** "Run a public water utility as a firm."
- **Elena:** "A minimum income guarantee with a clear budget."
- **Aoife:** "Lower the reserve, set a debt brake, choose the Taylor rule's inflation measure."

**What they want from the game as a product**
- **Kenji:** "A side-by-side team comparison and an automatic debrief at the end of each round."
- **Sofia:** "Run the same decisions on 10 seeds afterwards, to see which results were luck."
- **Elena:** "A 'the safety net ran out of cash' alert, and a 'top problem this month' card."

All of this is merged into the ranked backlog: [`../BACKLOG.md`](../BACKLOG.md).
