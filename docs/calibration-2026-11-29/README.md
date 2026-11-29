# Capital and jobs calibration (backlog #1) — 2026-11-29

**Goal (backlog #1):** firms employ most of the workforce, and capital earns a realistic return (about 5–15% a
year, not 65–3,300%).

## What was wrong (root causes, in the order they were found)

| # | Finding | Evidence | Fix |
|---|---|---|---|
| 1 | Prices were pushed to their 4× cap by counting buyers against sellers in the shop | Every industry at the cap; consumption 8% of value added | **Cournot markup** from market structure: 1 ÷ (1 − 1 ÷ (n × e)), n = 1 ÷ HHI of capacity, e = 3 |
| 2 | Investors required 1% a day (3,700% a year) | asset_return default 0.01/day | **Required return = policy rate + 6% equity premium** |
| 3 | Meeting needs took ~20% of labour, so most people had no job | job capacity 14 for 90 offered (game) | **Labour intensity** (labour per unit and jobs per share × 2.5; output per share unchanged) |
| 4 | Workers far from water died of thirst with money | 29–38 thirst deaths | **Delivery** beyond the trading radius at 5% per 100 px; the job-vs-self-production choice only counts goods actually on sale |
| 5 | Plant cost ~0.2 years of its output, so capital earned 50–700% a year | `diag_q.py`: K/VA 0.01–0.9 by industry | **Capital intensity** 10 (capital goods per share ×10): K/Y ≈ 3 at normal prices (`calibrate_capital.py`) |
| 6 | Prices didn't include the cost of capital | | **Normal-cost pricing**: price = inputs + labour + (wear + required return) × plant per unit; firms plan on a rate that follows the policy rate with a 1-year half-life |
| 7 | Asset value ignored wear | value = profit ÷ r | value = profit ÷ (r + depreciation) (a decaying annuity) |
| 8 | Capital industries were sized only by a fixed minimum | steel, cement, machinery short; prices 2–3× cost | **Sizing includes replacing worn plant** (and its inputs down the layers) |
| 9 | Machinery sold at a fifth of its cost in a glut | capital stock "fell" 5× in value | **Shutdown rule**: posted prices never below variable cost (inputs + labour); clearance and distress sales still can |
| 10 | Capital goods used for building weren't counted as used, so the inventory signal saw no demand | construction "used" = 0 all year | New **"invested" flow** (gross fixed capital formation) counted in the inventory signal and the national accounts |
| 11 | A builder needed a whole share's capital goods on offer at once (20–30 units), even for a 0.05-share project | 0–6 projects a year with q = 20–150 | **Projects sized to the capital goods on offer**; borrowing sized after that cap |
| 12 | Perishables were judged against 30 days of stock they can't keep | telecom/software at a permanent scarcity premium | Inventory target ≤ half the shelf life |
| 13 | The 10% "normal margin" double-counted the owners' return once capital cost was in prices | labour share 0.3–0.4 | Margin over full cost 0 by default (market power adds the markup) |
| 14 | At labour intensity 3, a day's work bought less than a day of living | real wage 0.86–1.0; 10–30% deprived | Labour intensity **2.5** (2 left jobs short of workers: 18–53% unemployment) |
| 15 | **Bug:** a sick, thirsty agent bought spirits for its thirst but (rightly) wouldn't drink them, and counted the bottles as water | seed 13: 6 thirst deaths holding up to 13 bottles | A good counts for a need (buying, stock held) only if the agent would consume it for that need (`economy.helps`) |
| 16 | "GDP" was gross output (inputs counted at every stage) | | **GDP = value added** (double deflation for real GDP); gross output kept separately |

## Results (200 agents, defaults, no policy changes; second half of year 1)

| Measure | Before (λ = 3, 2026-11-29 morning) | After | Real economies |
|---|---|---|---|
| Capital ÷ a year of GDP | 0.1–0.9 | 2.1–3.6 | about 3 |
| Return on capital | 70–700% a year | 5–23% (mean ≈ 14%) | 5–10% net |
| Labour share | 0.34–0.84, swinging | 0.31–0.65 (mean ≈ 0.5) | 0.50–0.65 |
| Investment ÷ GDP | 3–6% | 11–19% | 20–25% |
| People in serious need | 0–7% | 0.5–9.5% (mostly < 5%) | 2–7% |
| Real wage (days of living per day of work) | 1.4–2.8 (prices without capital cost) | 1.1–1.3 | 1.5–3 |
| Deaths in 450 days (seeds 11–14) | 2 / 0 / 0 (seeds 11–13) | **0 / 0 / 0 / 0** | 0 |

`stability_450.txt`: four seeds, 450 days, no deaths, wage within its cap, CPI 90–147.

**Still open** (into the backlog): unemployment is 0% (no job-search frictions); the early price surge
(+30–45% in months 2–3, backlog G-01); the top 10% hold ~100% of wealth (owners hold all plant, workers only
cash); part of GDP is neither consumed nor invested (unsold stock and waste).

## Files

- `calibrate_capital.py`: normal-cost prices and national accounts for a capital/labour intensity, no simulation.
- `diag_structure.py`: monthly national accounts of a run (GDP, labour share, K/Y, returns, investment, jobs).
- `diag_q.py`, `diag_capital.py`, `diag_capgoods.py`: per-industry q and K/VA; capital goods supply and use.
- `diag_deaths2.py`, `diag_dying.py`: who is about to die and why.
- Runs: `l3*` (λ = 3, before), `k10*` (capital intensity 10, step by step), `lam*` (λ = 2 and 2.5), `final_*` (after).

## Follow-up: waste, and the paradox of thrift

`diag_gap.py` splits value added into consumption, investment, stock built up and goods thrown away.
With the calibration above, **27% of value added expired unsold** (electricity 65% of its output; media, meat,
fast food, telecom, healthcare). Two causes:

1. **Perishable inputs kept for weeks.** Firms kept 20 days of every input at full capacity, including
   electricity that keeps 20 days. Electricity producers that also owned a media plant hoarded their own output
   for it, offered none for sale (the price sat at its 3× cap), and downstream industries (electronics,
   plastics, telecom) stood idle without it. **Fix:** a perishable input is kept for at most half its shelf
   life (`economy.INPUT_SHELF_SHARE`). Waste fell to **8–15%** of value added.
2. **Stock made ahead by capacity, not sales.** Tested in `diag_variants.py` (seed 12, 240 days):

   | Variant | Labour used | Deprivation | Waste |
   |---|---|---|---|
   | base (by capacity, perishable inputs capped) — **shipped** | 99–100% | 0–2% | 5–15% |
   | produce to demand (output and inputs follow sales) | 23–85% | up to 17% | 1–10% |
   | output by sales, inputs by capacity | 44–100% | up to 21% | 1–15% |
   | perishables only by sales | 51–100% | up to 17% | 1–8% |

   Every produce-to-demand variant set off a **Keynesian spiral** (the paradox of thrift): firms that only
   replace what sold hire fewer people, who then buy less. Nothing here turns owners' profits back into
   spending, so overproduction was what kept incomes up. Producing to demand is kept as a **scenario**
   (`produce_to_demand`, off by default, explained on click); the missing mechanism (profits spent or
   invested, credit) goes to the backlog as a root cause.

`stability_450_v3.txt`: four seeds, 450 days, with public-works services and policy reach: no deaths.
