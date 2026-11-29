"""Model health: how this economy compares with real ones.

Each stylized fact is measured the way a statistics office would and graded green (inside the
range real economies show), amber (unusual but seen) or red (outside anything real), so an
instructor can see before class whether the economy behaves like a real one, and players can see
what their policies did to it.

Measured over the last ``window`` days (90 by default; inflation over 12 months):

- GDP = value added: goods produced minus the goods industries used up as inputs, at each day's
  prices (capital goods built into new plant count: they are investment).
- Labour share = compensation of employees (pay before salary tax, private and public) ÷ GDP.
- Capital stock (K) = every asset share × what building one costs today (replacement cost);
  K / Y = K ÷ a year of GDP.
- Net return on capital = (GDP − compensation − production taxes − depreciation) ÷ K, a year.
- Investment = capital goods built into new plant ÷ GDP; consumption = goods consumed ÷ GDP.
- Unemployment (ILO), deprivation (core needs), the real wage, relative poverty (income below 60% of
  the median) and the wealth of the top 10% are the report's own indicators, averaged over the
  window (the top 10% on the last day).
"""

from . import economy

# key: (label, unit, green range, amber range, what real economies show)
TARGETS = {
    "labour_share": ("Wages ÷ GDP (labour share)", "pct", (0.50, 0.70), (0.40, 0.80),
                     "Compensation of employees is about 50–65% of GDP in OECD economies (OECD, ILO)."),
    "unemployment": ("Unemployment (ILO)", "pct", (0.03, 0.10), (0.01, 0.15),
                     "3–10% in most economies in normal times; above 15% only in deep crises."),
    "deprivation": ("People in serious need (survival or security)", "pct", (0.0, 0.05), (0.0, 0.15),
                    "Severe material deprivation is about 2–7% in the EU (Eurostat)."),
    "inflation": ("Inflation (12 months)", "pct", (0.0, 0.05), (-0.02, 0.10),
                  "Central banks target about 2%; 0–5% is normal, above 10% is a crisis."),
    "capital_output": ("Capital ÷ a year of GDP (K/Y)", "x", (2.0, 4.0), (1.0, 6.0),
                       "Fixed capital is about 3 years of GDP in advanced economies (Penn World Table)."),
    "return_on_capital": ("Net return on capital (a year)", "pct", (0.04, 0.12), (0.0, 0.20),
                          "Net returns on business capital are about 5–10% a year (Gomme, Ravikumar and Rupert 2011)."),
    "investment_share": ("Investment ÷ GDP", "pct", (0.15, 0.30), (0.08, 0.40),
                         "Gross fixed capital formation is about 20–25% of GDP (World Bank)."),
    "consumption_share": ("Consumption ÷ GDP", "pct", (0.50, 0.75), (0.35, 0.85),
                          "Household consumption is about 55–70% of GDP."),
    "real_wage": ("Days of living a day's work buys", "x", (1.5, 4.0), (1.1, 6.0),
                  "A full-time median wage buys about 1.5–3 times a single adult's basic needs (living-wage studies)."),
    "poverty": ("People below 60% of median income", "pct", (0.10, 0.20), (0.05, 0.30),
                "The at-risk-of-poverty rate is about 15–17% in the EU (Eurostat) and 10–25% across the OECD."),
    "top10_wealth": ("Wealth of the richest 10%", "pct", (0.50, 0.75), (0.40, 0.90),
                     "The top 10% hold about 50–70% of wealth in most rich countries (World Inequality Database)."),
    "deaths": ("Deaths from deprivation (per 1,000 people a year)", "num", (0.0, 0.5), (0.0, 3.0),
               "Deaths from hunger or thirst are close to zero in functioning economies."),
}

MIN_DAYS = 30


def grade(value, green, amber):
    if value is None:
        return None
    if green[0] <= value <= green[1]:
        return "green"
    if amber[0] <= value <= amber[1]:
        return "amber"
    return "red"


def measure(world, window=90):
    """{key: value or None} for every TARGETS key, over the last ``window`` days."""
    hist = list(world.recorder.history)[-window:]
    out = {k: None for k in TARGETS}
    if len(hist) < MIN_DAYS or not world.agents:
        return out, len(hist)
    days = len(hist)
    year = world.year_steps()
    gdp = comp = cons = inv = taxes = 0.0
    for h in hist:
        p = h["prices"]
        gdp += sum((h["produced"].get(g, 0) - h.get("used", {}).get(g, 0)) * p[g] for g in economy.GOODS)
        cons += sum(h["consumed"].get(g, 0) * p[g] for g in economy.GOODS)
        inv += sum(h.get("invested", {}).get(g, 0) * p[g] for g in economy.GOODS)
        comp += h.get("compensation", 0.0)
        taxes += h.get("tax_production", 0.0)
    prices = hist[-1]["prices"]
    capital = wear = 0.0
    for a in world.agents:
        for g, shares in a.assets.items():
            cost = world.build_cost_money(g, prices) or 0.0
            capital += shares * cost
            wear += shares * cost * world.depreciation_per_step(g)
    mean = lambda key: sum(h.get(key, 0.0) or 0.0 for h in hist) / days
    if gdp > 0:
        out["labour_share"] = comp / gdp
        out["capital_output"] = capital / (gdp * year / days)
        out["investment_share"] = inv / gdp
        out["consumption_share"] = cons / gdp
    if capital > 0:
        out["return_on_capital"] = (gdp - comp - taxes - wear * days) / capital * year / days
    out["unemployment"] = mean("lf_unemployment")
    out["deprivation"] = mean("in_need_core")
    out["real_wage"] = mean("real_wage_days")
    out["poverty"] = mean("poverty_relative")
    out["top10_wealth"] = hist[-1].get("top10_wealth")
    population = sum(h.get("population", 0) for h in hist) / days
    if population > 0:
        out["deaths"] = sum(h.get("deaths", 0) for h in hist) / population * 1000 * year / days
    last = hist[-1]
    if last.get("cpi_days", 0) >= 3 * world.rules.month_steps:
        out["inflation"] = last.get("inflation_policy")
    return out, days


def model_health(world, window=90):
    """Every stylized fact with its value, grade, ranges and source, plus counts per grade."""
    values, days = measure(world, window)
    rows = []
    for key, (label, unit, green, amber, why) in TARGETS.items():
        v = values[key]
        rows.append({"key": key, "label": label, "unit": unit, "value": v, "grade": grade(v, green, amber),
                     "green": green, "amber": amber, "why": why})
    counts = {g: sum(1 for r in rows if r["grade"] == g) for g in ("green", "amber", "red")}
    return {"days": days, "window": window, "rows": rows, "counts": counts,
            "ready": days >= MIN_DAYS}
