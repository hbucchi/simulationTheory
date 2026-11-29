# Fixes after panel session 3 (2026-11-29)

The rule followed: a clear bug is fixed. A bug caused by an unrealistic rule gets a realistic rule, as a feature, with
a "Why does this matter?" explanation on click (`simulation/explain.py`, `RULES`). A badly behaving parameter is set
to a realistic value. All are configurable in Setup, most in game.

| Problem found | Kind | What changed | Explanation on click |
|---|---|---|---|
| Wages rose 16× in 8 months (monthly speed doubling while pressure lasted) | Unrealistic rule | **Wage Phillips curve** (default): growth = indexation × expected inflation + slope × labour gap, bounded at 25% a year, slow to fall (70% downward rigidity). The old rule remains as "accelerating". | "Why wages move" |
| Survival effort used full strength while penalties cut paid work | Bug | Needs penalties now apply to every use of labour | "When needs cost labour" |
| Labour breakdown netted survival effort against losses (showed "lost 4%" when about 90% was lost) | Bug (session 2 work) | Gross loss shown; survival effort beyond capacity is a separate bar | |
| 33% of labour lost on day 1 (every bit of every need dragged efficiency) | Parameter | Needs only cost labour above an onset (0.5) | "When needs cost labour" |
| Workers took no jobs while self-production was easier | Unrealistic rule | **Job or self-production choice**: a worker stays out of the job market only if self-production gives more relief per unit of labour than the wage buys | "Job or self-production?" |
| Self-production became comfortable with practice | Your instruction | Practice no longer raises it (cap 1×): a meagre living, barely surviving | "Job or self-production?" |
| Higher rates *raised* prices (the only channel was interest paid to savers) | Unrealistic rule | **Saving channel** (discretionary spending falls with the real rate) and a **cost-of-capital hurdle** for investment (it was switched off when savers couldn't buy bonds: a bug) | "How rates reach the economy" |
| Required return on assets was 1% a day (about 3,500% a year), so rates could never matter | Parameter (root cause) | **Not changed yet:** it ties into capital being far too profitable. Ranked #1 in the backlog. | |
| The treasury paid with new money whenever it was short | Unrealistic rule (your instruction) | **Funding strategy**: every expense needs cash first (taxes or bonds raised before). Bonds are issued only to cover an expense, to keep a cash buffer, or a fixed amount a month (cash kept for later). New money only if you switch on central-bank financing (off by default, with a warning). | "Every expense needs cash first", "When the government issues bonds", "Monetisation" |
| Savers lent to an idle treasury, draining money (deflation) | Unrealistic rule | Savers buy bonds only when the government issues them | "When the government issues bonds" |
| Leftover cash spent daily left the "as needed" safety net unfunded in bad weeks | Parameter | Leftover cash is used only above a 30-day reserve; default spending strategy: repay debt, then public works | "Spending strategy" |
| Everyone became depressed after ~4 months (boredom needed bought entertainment) | Unrealistic rule | **Free leisure** relieves most boredom; depression needs boredom at 1.00 for 60 days and lifts below the seek threshold (real prevalence ≈ 5%) | |
| Health worsened for everyone every day unless they bought care | Unrealistic rule | **Health self-recovery** while fed, watered and housed; it worsens with deprivation | |
| Prices swung up to 5% a day with inventories; 3-month inflation −90% to +776% | Parameter | Inventory-driven price moves at most 1% a day; saving-channel strength 1.0 | "How inflation is measured" |
| Interest owed on bonds sold the same day | Bug | Fixed (it created a few cents from nothing) | |

**Stability check** (`scripts/stability_check.py`, panel item S-09): 450 days, 3 seeds → no deaths, wage −2%, price
index within 61–167. Runs past about 450–500 days still show a structural jobs shortage that can tip into a crisis.
That's the #1 backlog item.

Data and diagnostics for these fixes are in this folder (`f_*.json`, `t_*.json`, `diag_*.json`, `stability_450.json`).
