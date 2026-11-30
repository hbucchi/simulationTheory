# Backlog from MBA panel session 3 (2026-11-28): "Does it explain real life?"

Source: [transcript.md](transcript.md). Fictional personas; real runs in [data/](data/).
Type: **Bug** = produces wrong behaviour today; **C** = critique; **R** = recommendation.

| Rank | ID | Type | Item | Votes | Evidence | Fix |
|---|---|---|---|---|---|---|
| 1 | S-01 | **Bug** | Wage rule explodes | 15 | Wage $149 → $2,386 in 240 days, a 314-day excess-demand streak, the monthly speed doubling up to +64% a month; 160 of 200 agents dead by day 720 (`diag_long.json`) | A wage Phillips curve: growth proportional to the labour gap, bounded per year, sticky downward (about 20% of workers see zero nominal change in a year). Employers' labour demand responds to the wage |
| 2 | S-02 | **Bug** | Survival effort ignores needs penalties; the breakdown hides it | 13 | 72–86 of 100 labour units go to fetching own food and water at full strength, while penalties leave about 15% for paid work; the breakdown shows "lost 4%" (`diag_supply.json`) | The same penalties for every use of labour; report gross loss and survival effort separately |
| 3 | S-03 | R | Calibration targets and a model-health page | 10 | Wages 5% of income (real 52–58%), top 10% hold 99% (real 59–71%), deprivation 68% (EU 6.4%), unemployment swings 0–69% | A targets file for a named reference economy; red, amber or green checks shown to instructors |
| 4 | S-04 | C + R | Monetary transmission missing | 6 | Rate 15% vs 0%: CPI 84.8 vs 68.6 (wrong sign), GDP −4%, bank loans about $5k in total | Bank credit to firms and households; saving responds to the rate; the cost-of-capital price effect fades; test: lower inflation by month 12–18 |
| 5 | S-05 | C + R | Fiscal stance chosen at setup; safety net shows its funding gap | 6 | Treasury holds $619k against agents' $31k (default); the safety net drained $518k → $6k, then deaths | A fiscal-stance step in setup with a realistic preset explained; the safety net shows funding and warns before it runs dry |
| 6 | S-06 | R | Firm entry and exit | 6 | 20 asset holders on days 150, 300 and 450: no start-ups, no bankruptcies | Start-ups from savings or loans; bankruptcy with asset sales; entry and exit rates against about 10% a year |
| 7 | S-11 | R | Healthy reference scenario and economy presets | 5 | The default starts in deflation and a zero policy rate | A recognisable mid-income default (wage share ~50%, unemployment 5–8%, inflation 2–3%, deprivation <10%); presets: OECD, developing, post-war, commodity exporter |
| 8 | S-09 | R | Long-run stability test | 4 | The collapse appears only after day 450 | A test: 5 simulated years × several seeds, no collapse without shocks |
| 9 | S-10 | C + R | Recalibrate efficiency drag; median income vs a poverty line | 4 | 33% of labour lost on day 1; the real wage looks fine but wages reach few people | Losses start near the warning level; report median income against a poverty line |
| 10 | S-08 | R | Policy lab | 3 | Fiscal multiplier 1.7 at day 270 but 8.9 at day 180 (one seed) | Every policy tested with and without on N seeds, reported as effect ± range |
| 11 | S-12 | R | Speed | 2 | 2 years × 200 agents = 142 s | +1 year in under 20 s |
| 12 | S-13 | R | Model card | 2 | Two class-ending bugs found only by long runs | Assumptions, calibration targets, known limitations, version history |
| 13 | S-15 | R | Public services as real production | 2 | Health is the largest real deprivation | A health service with public employees producing health |
| 14 | S-07 | C | Wage-labour economy | 2 | Wages 5% of income | Re-measure after S-01, S-02 and S-10; build only if still low |
| 15 | S-14 | R | Predict-run-explain, case packs | 0 | "Cases on a broken economy are worse than no cases" | After S-01 to S-03 |

## Suggested order of work

1. **S-01 + S-02 + S-09 together:** fix the two bugs, then prove it with the 5-year stability test.
2. **S-10:** then re-measure the stylized facts (S-03 table) to see how much of S-07 is left.
3. **S-03 + S-11 + S-05:** set calibration targets, then a healthy default, then a fiscal-stance step in setup.
4. **S-04 + S-06:** credit and firm dynamics (the biggest builds).
5. **S-08, S-12, S-13, S-15, S-14.**

## Parked

- Households and families pooling income (Aoife): wait until S-01, S-02 and S-10 are re-measured.
- Exchange rate and foreign trade (carried from session 1, I-17).
