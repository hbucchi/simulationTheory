# EconSim model card

For instructors: what the simulation assumes, what it is calibrated to, and where it is known to differ
from real economies. Updated 2026-11-29.

## What it is

An agent-based economy of a few hundred people (default 200) on a map. Each day agents get hungry, thirsty,
tired, sick, cold and bored; they buy goods that relieve those needs, work for wages or for their own firms,
save, invest and borrow. Thirty-seven industries in up to six layers turn raw materials into consumer goods,
capital goods and services. A government taxes, spends, borrows and runs a central bank. Every rule is a
setting, and each realistic rule has a "Why?" explanation in the interface.

## Main assumptions

| Area | Assumption | Source of the rule |
|---|---|---|
| Needs | Seven needs grow daily; goods relieve them; unmet hunger or thirst at 1.00 kills | Maslow-style tiers; survival, security and wellbeing |
| Labour | Each person can give 0.5 units of labour a day; needs above 0.5 cut it; jobs last (2% end a month, layoffs after 30 days without work); job seekers find jobs at a rate rising with vacancies per seeker | Diamond–Mortensen–Pissarides matching |
| Wages | Phillips curve on labour-market tightness (vacancies vs job seekers), downward rigid, indexed to expected inflation | Phillips (1958), Beveridge curve, Bewley (1999) |
| Prices | Normal-cost pricing: inputs + labour + the cost of capital (wear + required return), × the Cournot markup of each market's concentration, × an inventory signal; never below variable cost (shutdown rule) | Hall & Hitch (1939), Jorgenson (1963), Cournot |
| Capital | Plant is built from capital goods (machinery, construction, electronics); a share is worth profit ÷ (required return + depreciation); building happens where Tobin's q > 1 | Tobin (1969) |
| Required return | Policy rate + 6% equity premium; firms price on a rate that follows the policy rate with a one-year half-life | Equity premium 4–6% |
| Production | Firms stock ahead by capacity (a month), perishables at most half their shelf life; producing to demand is a scenario | See "Known limitations" |
| Money and banks | Banks are an industry: deposits, loans, a Basel capital rule, reserves, a lender of last resort | Basel III, fractional reserves |
| Government | Spends only cash it has (taxes or bonds); a spending waterfall; public works produce public services or infrastructure; optional monetisation | Treasury cash rule; debt sustainability (r − g) |
| Central bank | Taylor rule on core or headline inflation and ILO or labour-unit unemployment, smoothed (0.93 a month) | Taylor (1993), Clarida-Galí-Gertler smoothing |
| Expectations | Anchored to the target by credibility, otherwise adaptive with a 180-day half-life | Expectations-augmented Phillips curve |
| Measurement | GDP = value added; chained CPI rebased when players take over; core = 12-month trimmed mean; ILO labour statistics | SNA 2008, ILO 2013, Dallas Fed trimmed mean |

## Changes on 2026-11-30 (improvement loop, details in BACKLOG.md)

Pay per unit of work (experience raises wages); a consumption function (spending out of income);
per-good diminishing returns (variety); supply contracts and stock-out signals; profit tax on net
profit; normal (smoothed) capital costs in prices; a month's average stock in the inventory signal,
closing a share of its gap; a settled start that ends when prices have settled; a cash reserve sized
on a year's commitments; makers of goods that keep may hold the stock the market needs. On 8 seeds
(settled start + 1 year): unemployment ~3-6% (year average), labour share ~65%, real wage ~1.5 days
of living per day of work, CPI monthly volatility ~4.4%, no deaths. Waste (~20% of GDP, perishable
services) and price cycles remain the main gaps. The table below is from 2026-11-29.

## Calibration targets (default economy, 200 agents, no policy changes)

Graded live on the dashboard's **Model health** card (green = inside the range real economies show).

| Fact | Target (real economies) | The default economy (year 1, after a settled start) |
|---|---|---|
| Capital ÷ a year of GDP | 2–4 (≈ 3) | 2.1–3.6 ✅ |
| Net return on capital | 4–12% a year | about 5–20% (mean ≈ 12%) ✅/🟠 |
| Labour share of GDP | 50–70% | 31–65% (mean ≈ 50%) 🟠 |
| Investment ÷ GDP | 15–30% | 11–19% 🟠 |
| Consumption ÷ GDP | 50–75% | 45–70% 🟠 |
| People in serious need | under 5% | mostly under 2% ✅ |
| Deaths from want | ≈ 0 | 0 in 450 days on four seeds ✅ |
| Inflation (12 months) | 0–5% | prices within 83–109 of the takeover level 🟠 |
| Real wage (days of living a day's work buys) | 1.5–3 | 1.1–1.3 🟠 |
| Unemployment (ILO) | 3–10% | 2.4–4.8% (job search and matching) ✅/🟠 |
| Relative poverty | 10–20% | 1–4% ❌ |
| Wealth of the top 10% | 50–75% | ≈ 99% ❌ |

Calibration constants: labour intensity 2.5, capital intensity 10 (`simulation/rules.py`); the reasoning and the
runs behind them are in `docs/calibration-2026-11-29/`. `scripts/stability_check.py` runs the default economy
for 450 days on several seeds and fails on deaths, runaway wages or prices.

## Known limitations (in the backlog)

1. **Public employment is too large.** Leftover taxes hire idle workers for public works by default, about 38%
   of all labour (real public employment is about 18%). Unemployment itself is now realistic (2–5%, from job
   search and matching), but the private sector is smaller than in real economies.
2. **Interest rates barely move investment.** Builders with cash keep building where q stays above 1
   (concentrated or scarce industries have q of 5–100), and investment is limited by the capital goods
   on offer, not by the cost of finance: 0% vs 10% policy rates gave the same investment over six months.
   Missing: an investment function with adjustment costs and a portfolio choice between deposits, bonds and
   equity.
3. **Profits are not recycled into spending.** Owners spend little of their profits, so if firms only
   replace what sold, a paradox-of-thrift spiral sets in (the `produce_to_demand` scenario). By default
   firms stock ahead, and about a tenth of output (mostly perishables) is wasted.
4. **Identical workers.** Everyone has the same labour capacity and earns the same wage, so income poverty
   is low (1–4%) while wealth is extremely concentrated (owners hold all plant; workers hold cash).
   Missing: skills and wage dispersion; household wealth (housing, pensions).
5. **Price cycles.** Inventory signals make prices move ±5–10% over a few months even in a settled
   economy, so monthly inflation readings are noisier than in real data.
6. **Scale.** A few hundred agents: one death is 0.5% of the population; market power is high because
   each industry has few owners.

## Using it in class

- Start from the default (settled) economy; check the Model health card before class.
- Good lessons it supports today: fiscal multipliers and crowding out (public works, infrastructure, wage
  subsidies and their incidence), debt sustainability (r − g), the paradox of thrift (the scenario), cost
  pricing and market power, the Taylor rule and its data problems, hysteresis (scarring), safety-net design
  (reach and funding gaps).
- Lessons to avoid or caveat: monetary transmission to investment (limitation 2), the size of the state
  (limitation 1), income inequality (limitation 4).
- The **Lab** tab shows what each module does: the same economy with and without it, on several seeds.
- **[EconSim_Guide.pdf](EconSim_Guide.pdf)**: the whole economy in one instructive guide (rules, modules,
  calculations with worked examples, the industry catalogue). Rebuild it with `python docs/guide/build_guide.py`.
