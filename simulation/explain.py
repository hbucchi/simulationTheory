"""Why did this number change? Breakdowns of the headline numbers into their causes.

``explain(world, metric)`` returns
    {"metric", "title", "value", "summary", "parts": [{"label", "value", "share", "note"}],
     "notes": [...]}
where ``parts`` add up to the headline (or, for rates, show its drivers), so the UI can draw them
as a bar list. Metrics: inflation, labour, need, wage, approval, debt, mortgages.
"""
import math

from . import economy
from .labor import LOSS_CAUSES

LABELS = {"hunger": "Hunger", "thirst": "Thirst", "sleep": "Tiredness (sleep)", "health": "Sickness (health)",
          "energy": "No energy (power, heat)", "shelter": "No shelter", "boredom": "Boredom",
          "depression": "Depression"}
METRICS = ("inflation", "labour", "need", "wage", "approval", "debt", "mortgages")


def _part(label, value, total=None, note=""):
    share = (value / total) if total else None
    return {"label": label, "value": round(value, 4), "share": round(share, 4) if share is not None else None,
            "note": note}


def explain(world, metric):
    if metric not in METRICS:
        raise ValueError(f"metric must be one of: {', '.join(METRICS)}")
    return globals()[f"_{metric}"](world)


# ---------- inflation: which goods pushed the price index ----------

def _inflation(world):
    """CPI change split by good: each good's weight in the basket (its share of the basket's cost
    at the starting prices) x its own price change. The contributions add up to the CPI change."""
    nat = world.recorder.national
    h = world.recorder.history[-1] if world.recorder.history else {}
    if not nat.price_log or not h.get("cpi_days"):
        return {"metric": "inflation", "title": "Inflation", "value": 0.0,
                "summary": f"No reading yet: the first {world.rules.cpi_warmup_days} days are price discovery "
                           "(markets finding their level), not inflation. The index starts after them.",
                "parts": [], "notes": []}
    then, now = nat.price_log[0], world.current_prices()
    basket = {g: q for g, q in nat.used.items() if q > 0}
    cost_then = sum(q * then[g] for g, q in basket.items())
    parts = []
    for g, q in basket.items():
        if cost_then <= 0 or then[g] <= 0:
            continue
        weight = q * then[g] / cost_then
        parts.append((g, weight, now[g] / then[g] - 1))
    total = sum(w * c for _, w, c in parts)
    parts.sort(key=lambda t: abs(t[1] * t[2]), reverse=True)
    span = "the last 12 months" if h["cpi_days"] >= world.year_steps() else f"the {h['cpi_days']} days since the base day"
    out = [_part(g.replace("_", " ").capitalize(), w * c, None,
                 f"{w:.0%} of the basket; its price {'+' if c >= 0 else ''}{c:.0%}") for g, w, c in parts[:12]]
    rest = sum(w * c for _, w, c in parts[12:])
    if parts[12:]:
        out.append(_part(f"{len(parts) - 12} other goods", rest))
    ann = h.get("inflation_annualised")
    return {"metric": "inflation", "title": "Inflation", "value": h.get("inflation", 0.0),
            "summary": f"Consumer prices changed {total:+.1%} over {span}. Each bar is a good's contribution: its "
                       "weight in what people buy times its own price change.",
            "parts": out,
            "notes": [f"At a yearly pace over the last 3 months: {ann:+.1%}." if ann is not None else
                      "Too early for a 3-month yearly pace.",
                      "The bars use one fixed basket (today's), so their sum can differ a little from the headline, "
                      "which chains a new basket each month as statistics offices do.",
                      "The central bank and price expectations read the 12-month rate (or, in the first year, "
                      "the yearly pace since the base day once there are 3 months of index)."]}


# ---------- labour: where it went and what reduced it ----------

def _labour(world):
    s = world.labor.stats
    b, lost = s.get("breakdown", {}), s.get("lost_by", {})
    full = b.get("full_capacity", 0.0) or 1.0
    parts = [_part(f"Lost: {LABELS[c].lower()}", lost.get(c, 0.0), full) for c in LOSS_CAUSES if lost.get(c, 0.0) > 1e-6]
    if b.get("survival_extra", 0.0) > 1e-6:
        parts.append(_part("Extra survival effort (beyond what penalties leave)", b["survival_extra"], full))
    for key, label in (("own_business", "Own business"), ("hired_private", "Hired by firms"),
                       ("hired_public", "Hired by the government"), ("autonomous", "Autonomous production (own food, water)"),
                       ("looking", "Looking for work (offered, not hired)"), ("not_offered", "Not offered")):
        parts.append(_part(label, b.get(key, 0.0), full))
    h = world.recorder.history[-1] if world.recorder.history else {}
    lf = h.get("lf", {})
    return {"metric": "labour", "title": "Where labour goes", "value": b.get("lost", 0.0) / full,
            "summary": f"Of {full:,.1f} units agents could work at full health today, {b.get('lost', 0.0):,.1f} "
                       f"({b.get('lost', 0.0) / full:.0%}) were lost to unmet needs. Bars are units of labour.",
            "parts": parts,
            "notes": [f"People (ILO-style): {lf.get('employee', 0)} employees, {lf.get('public', 0)} public employees, "
                      f"{lf.get('self_employed', 0)} self-employed, {lf.get('own_use', 0)} own-use producers, "
                      f"{lf.get('unemployed', 0)} unemployed, {lf.get('unable', 0)} too ill, {lf.get('outside', 0)} not looking.",
                      f"Unemployment rate {h.get('lf_unemployment', 0):.0%} of the labour force; "
                      f"participation {h.get('lf_participation', 0):.0%}.",
                      "Lost labour: every unmet need lowers efficiency in proportion to its weight; needs past "
                      "0.8 add penalties (penalties.py). Shares of a multiplied penalty are split by its log."]}


# ---------- need: which needs, how serious ----------

def _need(world):
    h = world.recorder.history[-1] if world.recorder.history else {}
    n = len(world.agents) or 1
    by = h.get("need_by", {})
    parts = [_part(LABELS.get(k, k), v / n, None, f"{v} agents") for k, v in sorted(by.items(), key=lambda t: -t[1])]
    return {"metric": "need", "title": "People in need", "value": h.get("in_need_core", 0.0),
            "summary": f"{h.get('in_need_core', 0):.0%} lack a survival or security need (thirst, hunger, health, "
                       f"shelter, sleep); {h.get('need_wellbeing', 0):.0%} lack a wellbeing need (energy, boredom). "
                       "Bars: share of people above the seek threshold for each need (one person can have several).",
            "parts": parts,
            "notes": [f"Survival tier: {h.get('need_survival', 0):.0%} · security: {h.get('need_security', 0):.0%} · "
                      f"wellbeing: {h.get('need_wellbeing', 0):.0%} · any need: {h.get('in_need', 0):.0%}."]}


# ---------- wage: what moved it ----------

def _wage(world):
    L, s, r = world.labor, world.labor.stats, world.rules
    wanted, offered = s.get("wanted", 0.0), s.get("offered", 0.0)
    gap = (wanted - offered) / max(wanted, offered) if max(wanted, offered) > 0 else 0.0
    parts = [_part("Labour employers can pay for (units)", wanted), _part("Labour offered (units)", offered),
             _part("Hired by firms (units)", s.get("hired", 0.0)), _part("Hired by the government (units)", s.get("gov_hired", 0.0))]
    notes = [f"Excess demand for labour: {gap:+.0%} (positive pushes the wage up, negative down).",
             f"Wages move up to {r.wage_adjust_speed:.0%} a month up / {r.wage_down_speed:.0%} down at first, "
             f"faster while the pressure lasts ({L.wage_streak_days} days so far)." if hasattr(L, "wage_streak_days") else ""]
    if r.expectations_enabled:
        notes.append(f"Indexation: wages also rise with {r.wage_indexation:.0%} of expected inflation "
                     f"({world.expected_inflation:.1%} a year).")
    if world.government.min_wage:
        notes.append(f"Minimum wage: {world.government.min_wage:,.2f}.")
    return {"metric": "wage", "title": "Wage", "value": L.wage,
            "summary": "The wage follows the labour market: it rises when employers can pay for more labour than is "
                       "offered, and falls when more is offered than they can pay for.",
            "parts": parts, "notes": [x for x in notes if x]}


# ---------- approval ----------

def _approval(world):
    from .government import APPROVAL_DEATHS_HALF, APPROVAL_WEIGHTS
    g = world.government
    bd = g.approval_breakdown
    names = {"wellbeing": "Wellbeing", "employment": "Employment (people in work)", "safety": "Safety (core needs met)",
             "inflation": "Price stability", "taxes": "Low taxes"}
    parts = [_part(f"{names[k]} (weight {w:.0%}, score {bd.get(k, 0):.2f})", w * bd.get(k, 0))
             for k, w in APPROVAL_WEIGHTS.items()]
    lives = bd.get("lives", 1.0)
    parts.append(_part(f"Lives lost: {bd.get('deaths_month', 0)} deaths in 30 days (× {lives:.2f})",
                       -(1 - lives) * sum(APPROVAL_WEIGHTS[k] * bd.get(k, 0) for k in APPROVAL_WEIGHTS)))
    return {"metric": "approval", "title": "Government approval", "value": g.approval,
            "summary": "Approval moves 10% a day toward " + " + ".join(f"{w:.0%} {names[k].split(' (')[0].lower()}"
                                                                      for k, w in APPROVAL_WEIGHTS.items())
                       + f", times a lives factor: {APPROVAL_DEATHS_HALF:g} deaths per 1,000 people in a month take a "
                         "quarter off, more deaths up to half. Bars: each part's points toward the target.",
            "parts": parts,
            "notes": [f"Price stability uses a log scale: an excess of {world.rules.approval_inflation_half:.0%} over "
                      "the target halves its score, and every further multiplication of prices costs less again."]}


# ---------- public debt ----------

def _debt(world):
    gov, debt = world.government, world.government.debt
    total = debt.total
    year = world.year_steps()
    banks = sum(b.principal for b in debt.bonds if hasattr(b.holder, "deposits") and hasattr(b.holder, "cb_reserves"))
    parts = [_part("Held by banks", banks, total), _part("Held by savers", total - banks, total)]
    pol = (1 + gov.min_rate) ** year - 1
    spread = (1 + gov.bond_spread) ** year - 1
    risk = (1 + debt.risk_premium(world)) ** year - 1
    sus = debt.sustainability(world)
    notes = [f"New bonds pay {debt.rate_year(world):.1%} a year = policy rate {pol:.1%} + spread {spread:.1%} + risk "
             f"premium {risk:.1%} (grows with debt / limit, squared)."]
    if sus.get("r") is not None and sus.get("g") is not None:
        notes.append(f"r (average rate on the debt) {sus['r']:.1%} vs g (nominal GDP growth) {sus['g']:.1%}: "
                     + ("debt grows faster than the economy unless the budget runs a primary surplus."
                        if sus["r"] > sus["g"] else "the economy outgrows the debt's interest."))
    if sus.get("interest_burden") is not None:
        notes.append(f"Interest takes {sus['interest_burden']:.0%} of tax revenue.")
    notes.append(f"Treasury cash held: {gov.treasury:,.0f} (what you don't allocate stays there).")
    return {"metric": "debt", "title": "Public debt", "value": total,
            "summary": f"The government owes {total:,.0f} in bonds, {debt.to_dict(world)['debt_to_gdp']:.0%} of a "
                       "year's real GDP.", "parts": parts, "notes": notes}


# ---------- mortgages: why are there none? ----------

def _mortgages(world):
    bank = world.banking
    loans = [l for b in bank.banks for l in b.loans if getattr(l, "house", None) is not None]
    if not world.rules.housing_enabled:
        return {"metric": "mortgages", "title": "Mortgages", "value": 0, "summary": "The housing market is off.",
                "parts": [], "notes": []}
    price = world.housing.price(world)
    deposit = price * (1 - bank.mortgage_ltv)
    renters = [a for a in world.agents if not (a.home is not None and a.home.owner is a)]
    from .modules.invest import budget_needed
    prices = world.current_prices()
    steps = round(bank.mortgage_years * world.year_steps())
    from .banking import annuity
    installment = annuity(price * bank.mortgage_ltv, bank.mortgage_rate(world), steps) if price > 0 else 0.0
    has_deposit = [a for a in renters if economy.money_of(a) - budget_needed(a, prices, world) >= deposit]
    passes_income = [a for a in has_deposit if installment <= bank.mortgage_dti * a.income_avg]
    for_sale = sum(1 for h in world.housing.houses if h.for_sale and h.occupant is None)
    n = len(renters) or 1
    parts = [_part("Without a home of their own", len(renters), n),
             _part(f"... with the deposit ({deposit:,.0f}) on top of their budget", len(has_deposit), n),
             _part(f"... and income for the installment ({installment * world.rules.month_steps:,.0f} a month "
                   f"≤ {bank.mortgage_dti:.0%} of income)", len(passes_income), n)]
    notes = [f"A house costs {price:,.0f}; banks lend up to {bank.mortgage_ltv:.0%} over {bank.mortgage_years:g} years "
             f"at {(1 + bank.mortgage_rate(world)) ** world.year_steps() - 1:.1%} a year.",
             f"{for_sale} vacant houses for sale.",
             f"{len(bank.open_banks()) if hasattr(bank, 'open_banks') else 0} banks open."]
    why = ("Nobody without a home can put down the deposit." if not has_deposit else
           "Those with a deposit don't earn enough for the installment." if not passes_income else
           "No vacant house is for sale." if not for_sale else
           "Some can buy: watch the next days.")
    return {"metric": "mortgages", "title": "Mortgages", "value": len(loans),
            "summary": f"{len(loans)} mortgages. {why if not loans else ''}".strip(),
            "parts": parts, "notes": notes}


# ---------- Why a rule exists: short explanations shown on click ----------

RULES = {
    "investment_function": {
        "title": "How fast industries can grow (an investment function)",
        "what": "With an adjustment cost φ, an industry's plant may grow a year by its depreciation rate + (q − 1) ÷ φ "
                "(at most a cap): the further a share's value is above its cost, the faster it is built. Off by default.",
        "why": "Real firms invest gradually (Tobin 1969, Hayashi 1982): building takes planning, and doing it faster "
               "costs more. It is how interest rates reach investment: a higher rate lowers q in every industry. In this "
               "economy investment is still limited mainly by the capital goods made, so the effect of rates is weak "
               "(a 10% rate cut investment 4–24% vs 0% on two seeds); it is a setting to explore, not yet the default.",
        "setting": "Setup → Industries and layers: investment adjustment, fastest growth a year.",
    },
    "matching": {
        "title": "Job search and matching",
        "what": "A worker hired by a firm keeps the job: about 2% of jobs end each month, and a worker the employer has "
                "had no work for in 30 days is laid off. A job seeker finds a job with a chance that rises with tightness "
                "(vacancies per job seeker): 35% a month × √tightness, at most 50%. A worker whose employer has no work "
                "today can work elsewhere (and move there); public jobs go through the same search. The wage follows "
                "tightness: (vacancies − job seekers) ÷ the larger.",
        "why": "Unemployment exists even when jobs are plentiful, because finding one takes time (Diamond, Mortensen "
               "and Pissarides, Nobel 2010). Unemployment settles near separations ÷ (separations + job finding): 2% ÷ "
               "(2% + 50%) ≈ 4%. Without it the labour market cleared every day, unemployment read 0% and the central "
               "bank's output gap was wrong by construction. Vacancies against job seekers is the Beveridge curve.",
        "setting": "Setup → Labour market: job search and matching.",
    },
    "phillips": {
        "title": "Wages follow a Phillips curve",
        "what": "Each day the wage moves toward: indexation × expected inflation + slope × the labour-market gap, "
                "where the gap is (labour employers can pay for − labour offered) ÷ the larger of the two. Wages fall "
                "more slowly than they rise (downward rigidity) and never move more than the yearly cap.",
        "why": "In real economies wages rise when labour is scarce and fall when it is plentiful, but slowly: a fifth "
               "of US hourly workers see no nominal change in a year, and wage growth rarely passes 5–10% a year "
               "without money printing. The earlier rule (speed doubling every month of shortage) let wages rise "
               "16-fold in eight months and starved the economy.",
        "setting": "Setup → Labour market: wage rule, Phillips slope, downward rigidity, yearly cap.",
    },
    "taylor": {
        "title": "The Taylor rule",
        "what": "Each month the central bank aims its rate at: neutral real rate + inflation + 0.5 × (inflation − "
                "target) + 0.5 × output gap (the gap read from unemployment by Okun's law: −2 × (unemployment − "
                "normal)), and moves gradually toward it (it keeps the smoothing share of last month's rate). It reads "
                "core inflation (12-month trimmed mean: the biggest price rises and falls left out) or headline, and "
                "the unemployment of people (ILO) or of labour units, as you choose. The panel shows each decision's "
                "calculation.",
        "why": "It describes how real central banks have set rates since the 1990s. The coefficient on inflation "
               "is above 1 (the Taylor principle): when inflation rises 1 point the rate rises 1.5, so the real "
               "rate goes up and cools demand. Real central banks also move in small steps, which is the smoothing, "
               "and watch core inflation so that one good's shortage (an oil shock) doesn't swing the rate.",
        "setting": "Government → Central bank (measures, target, neutral rate); Products → pricing (smoothing, highest rate).",
    },
    "transmission": {
        "title": "How interest rates reach the economy",
        "what": "Two channels are modelled. Saving: discretionary spending (stocking up, leisure) is multiplied by "
                "exp(−elasticity × (real rate − neutral rate)), so high real rates make people save. Investment: "
                "a business is only bought or built when it earns more than the safe rate (bonds or bank deposits), "
                "the cost of capital.",
        "why": "Without them the rate only changed what savers earned, so higher rates *raised* spending and prices, "
               "the opposite of real economies, where higher rates lower inflation after about 12–18 months.",
        "setting": "Setup → Central government: saving elasticity.",
    },
    "funding": {
        "title": "Every expense needs cash first",
        "what": "The government pays only with cash already in the treasury: taxes collected, or money raised by "
                "selling bonds under your issue rule. Raising money doesn't force spending: unspent cash stays in "
                "the treasury for later.",
        "why": "Treasuries can't print money; when they spend more than they have, they borrow first. The earlier "
               "model quietly created new money whenever the treasury was short, which hid the cost of spending.",
        "setting": "Government → Funding strategy.",
    },
    "bond_issue": {
        "title": "When the government issues bonds",
        "what": "Only when an expense lacks cash (the default); also to keep a cash buffer of N days of spending; or "
                "also a fixed amount every month (the cash is kept for later). Banks buy first, then savers if you "
                "allow it. The rate is the central bank's rate + a spread + a risk premium that grows with debt.",
        "why": "Real governments plan their borrowing (an issuance calendar) to cover deficits and refinance old "
               "debt. Letting savers lend whenever they liked drained money out of circulation into an idle treasury.",
        "setting": "Government → Funding strategy.",
    },
    "money_financing": {
        "title": "Monetisation: the central bank pays the treasury's bills",
        "what": "When on, whatever the treasury can't pay is paid with newly created money.",
        "why": "It's how hyperinflations start (Weimar Germany 1923, Zimbabwe 2008): money grows faster than "
               "output, so prices do too. Most countries forbid it by law (the EU treaty bans the ECB from financing "
               "governments directly). It's off by default; switch it on to show why.",
        "setting": "Government → Funding strategy.",
    },
    "spending": {
        "title": "Spending strategy",
        "what": "Interest first, then public works, the unemployment benefit, your policies in order, then a share "
                "of leftover cash to repay debt, hire idle labour or pay everyone equally; the rest is kept.",
        "why": "A budget is a list of priorities. Showing the order and the funding of each item makes visible "
               "what gets cut when money runs short, as in a real budget law.",
        "setting": "Government → Spending strategy; policy cards.",
    },
    "job_choice": {
        "title": "Job or working for yourself?",
        "what": "Each day a worker compares what one unit of labour gets it: at the wage (after salary tax) it buys "
                "wage ÷ price × relief of its most urgent need; fetching water or hunting gives rate × relief. "
                "It only stays out of the job market when working alone is better.",
        "why": "People take jobs because a wage buys more than they could make alone (specialisation and trade). "
               "Self-production (subsistence farming, foraging) is a fallback that barely keeps people alive.",
        "setting": "Setup → Labour: job choice, autonomous rates, practice cap.",
    },
    "efficiency": {
        "title": "Needs only hurt work when they're serious",
        "what": "A need only lowers how much an agent can work above the onset (0.5): drag = weight × (level − "
                "onset) ÷ (1 − onset). Past 0.8, penalties add on (hunger −30%, sickness −50%, ...), and they apply to "
                "every use of time, paid work or not.",
        "why": "A mild headache or a late lunch doesn't cost a third of a working day, but real malnutrition and "
               "illness do cut productivity. Before, 33% of all labour was lost on day 1.",
        "setting": "Setup → Efficiency and wellbeing: onset, weights.",
    },
    "expectations": {
        "title": "Inflation expectations",
        "what": "Expected inflation = credibility × target + (1 − credibility) × an adaptive estimate that closes "
                "half its gap to measured inflation every half-life. Wages and loan rates pass it on (Fisher effect).",
        "why": "When people expect prices to rise they ask for higher wages and lenders charge more, which makes "
               "inflation persistent. A credible central bank anchors expectations near its target.",
        "setting": "Products → pricing: half-life, credibility, wage indexation.",
    },
    "cost_of_capital": {
        "title": "Prices include the cost of capital",
        "what": "A firm's normal price covers its inputs, the labour per unit at the wage, and the cost of the plant "
                "that makes it: what a share of plant costs to build × (its yearly wear + the return owners require) "
                "÷ a year of that share's output at full capacity. The required return is the central bank's rate "
                "+ an equity premium (6% a year). Firms plan on a rate that follows the actual one slowly (half the "
                "gap closes in a year), then add a normal margin and the production tax.",
        "why": "In real economies capital is about three years of output, and its owners expect a return (the "
               "'user cost of capital', Hall and Jorgenson 1967). Without it in prices, factories cost almost nothing "
               "next to what they made and earned 50–700% a year. A rate rise lowers what firms are worth (and so "
               "building) at once, and reaches prices only slowly, as with real 'normal-cost' pricing.",
        "setting": "Setup → Assets, productivity and investment: equity premium, cost-of-capital half-life.",
    },
    "asset_value": {
        "title": "What a business is worth (Tobin's q)",
        "what": "One asset share is worth its yearly profit at full capacity (output × (price − inputs) − wages) "
                "÷ (required return + its depreciation rate). Investors build new capacity where q = value ÷ "
                "build cost is above 1, and buy existing firms when they earn more than the safe rate.",
        "why": "A plant that wears out is a shrinking stream of profits, so it is discounted at the required return "
               "plus its wear. Where competition is fierce, q is near 1 and building stops; market power, scarcity "
               "or lower rates push q up and capital flows in (Tobin 1969).",
        "setting": "Setup → Assets, productivity and investment: equity premium, smallest q to build.",
    },
    "markup": {
        "title": "Market power sets the markup",
        "what": "Each day an industry's price over cost moves toward the Cournot markup 1 ÷ (1 − 1 ÷ (n × e)), where n "
                "is the effective number of producers (1 ÷ the Herfindahl index of who owns its capacity) and e the "
                "price elasticity of demand (3). One producer: × 1.5; five equal ones: × 1.07; many: × 1.",
        "why": "Markups in real markets rise with concentration (antitrust agencies use the same Herfindahl index). "
               "The earlier rule counted buyers against sellers in the shop, which pushed every price to its cap.",
        "setting": "Setup → Market dynamics: markup rule, market elasticity.",
    },
    "shutdown": {
        "title": "No sales below variable cost",
        "what": "However much stock is unsold, a posted price never falls below the good's variable cost: its inputs "
                "+ the labour per unit at the wage (with production tax). Clearance sales of goods about to expire and "
                "owners short of cash still sell below it.",
        "why": "In the short run a firm keeps selling as long as the price covers its variable costs; below that it "
               "stops producing and holds its stock instead (the textbook shutdown rule). Without it machinery sold at "
               "a fifth of what it cost to make, which made capital look almost worthless.",
        "setting": "Setup → Prices: shutdown rule.",
    },
    "calibration": {
        "title": "How much labour and capital each industry uses",
        "what": "Each unit of output takes 3× the catalog's labour and each share of plant employs 3× its jobs, so "
                "output per share is unchanged (labour intensity 3). Building a share takes 10× the catalog's capital "
                "goods (capital intensity 10). Starting industries are sized for twice what people consume plus the "
                "capital goods that replace worn plant.",
        "why": "Set so the economy looks like a real one: meeting everyone's needs takes most of the workforce, wages "
               "are about 55–70% of value added, and capital is about three years of output (K/Y ≈ 3), earning about "
               "5–10% a year.",
        "setting": "Setup → Industry catalog (jobs per asset, units per labour, new asset share costs).",
    },
    "public_works": {
        "title": "What public works produce",
        "what": "Labour the government hires (labour bought each day, and public works paid from leftover cash) "
                "produces public services: each unit relieves the need people suffer from most (by urgency: thirst, "
                "then hunger, health, ...), most in need first, at half what the same labour makes in that industry "
                "(no plant or inputs behind it), like a public service policy. Or infrastructure: a stock that wears "
                "out 3% a year and raises every industry's productivity by (1 + stock ÷ (people × 30)) ^ 0.1. Or "
                "nothing: jobs only.",
        "why": "Governments in real crises hire people to run water, clinics and kitchens: the New Deal's Works "
               "Progress Administration built water systems; India's job guarantee builds wells. Keynes's "
               "'digging holes' shows that income alone lifts demand, but output that reaches people does more. "
               "In the 2026 policy game, 69 people were paid to produce nothing while others died of thirst.",
        "setting": "Government → Spending strategy: public works produce.",
    },
    "levers": {
        "title": "Wage subsidies, investment credits and an income floor",
        "what": "Wage subsidy: the treasury pays that share of every wage firms pay, so they can afford more "
                "labour. Investment tax credit: the treasury refunds that share of what a new plant costs, so plants "
                "are worth building at a lower q. Minimum income guarantee: anyone whose cash would last fewer than "
                "N days of their living costs is topped up to it. All are paid from the treasury, with bonds by your "
                "funding strategy, and shown as subsidies or transfers in the budget.",
        "why": "Each is a standard tool: wage subsidies kept workers employed in the 2020 pandemic (Germany's "
               "Kurzarbeit, the UK furlough scheme); investment tax credits are used to pull investment forward "
               "(the US Inflation Reduction Act); minimum income schemes are the safety net in most of Europe. "
               "Each has a cost and side effects to discover: who gains, what it does to wages and prices.",
        "setting": "Government → Spending strategy.",
    },
    "lab": {
        "title": "The lab: what each module does",
        "what": "The lab runs the current game's rules on several seeds, once as they are (the baseline) and once per "
                "variant (one module switched off, or on). Each run settles first, then plays the days you chose. A cell "
                "is the variant minus the baseline on the same seed, averaged over the seeds, with the lowest and highest "
                "in brackets: if the range crosses zero, the effect is within the noise. Green: better for people "
                "(more GDP, fewer in need, ...) on every seed; red: worse on every seed; uncoloured: neither, too "
                "small, or the seeds disagree.",
        "why": "Economists judge a policy or an institution by comparing the world with and without it: the "
               "counterfactual. Several seeds separate the effect from luck (one run is an anecdote). Switching a "
               "module off shows what that part of the economy does for everyone else, and what depends on it.",
        "setting": "Lab tab: days, seeds, agents; which module.",
    },
    "settle": {
        "title": "A settled start",
        "what": "A new game first runs the economy for at least 150 days, and then on until the price index has "
                "moved less than 4% in each of two months running (at most 300 days): markets find their prices, the "
                "starting stock runs down, the first plants are built. Then the price index starts again at 100 and inflation "
                "expectations are anchored at the target, and you take over. The days already run stay in the charts.",
        "why": "A new economy needs months to find its prices: in the first months they rose 30–50% and fell back, "
               "whatever the players did, and teams blamed their own policies for it (2026 policy game). Real "
               "policymakers inherit a running economy.",
        "setting": "Setup → World: settled start (days).",
    },
    "produce_to_demand": {
        "title": "Producing to demand (a scenario)",
        "what": "Off (the default): a firm makes stock ahead until it holds a month of its full capacity (half the "
                "shelf life of a perishable good); its perishable inputs are kept for at most half their shelf life. "
                "On: it stops once it holds a month of its share of what the market recently bought, and buys inputs "
                "for that plan only.",
        "why": "Switch it on to see the paradox of thrift (Keynes 1936). Owners here spend little of their profits, "
               "so when firms only replace what sold, they hire fewer people, who then buy less, and so on: "
               "employment fell to half and deprivation rose within six months. Real economies avoid the spiral "
               "because profits are spent or invested, credit and government spending fill gaps, and firms plan "
               "on expected, not past, sales. Off, firms keep everyone busy but about a tenth of output (mostly "
               "perishables) goes to waste.",
        "setting": "Setup → Industries and layers: production buffer, produce to demand.",
    },
    "delivery": {
        "title": "Delivery beyond the trading radius",
        "what": "A buyer can order from a seller beyond the trading radius; the price rises by the delivery cost (5%) "
                "for every 100 px beyond it. Within the radius, the shop price.",
        "why": "Real goods travel: distant buyers pay transport, so remote places pay more but are not cut off. "
               "Before, workers far from any well died of thirst with money in their pockets.",
        "setting": "Setup → World: trading radius; Trading: delivery cost.",
    },
    "health": {
        "title": "Model health: measured like a statistics office",
        "what": "Over the last 90 days: GDP is value added (goods made − goods used up as inputs, so steel inside "
                "a machine counts once); the labour share is pay before salary tax ÷ GDP; capital is every asset share "
                "× what building one costs today; the net return is (GDP − pay − production taxes − depreciation) ÷ "
                "capital, a year; investment is capital goods built into new plant ÷ GDP. Unemployment (ILO), "
                "deprivation and the real wage are the report's indicators; inflation is over 12 months.",
        "why": "A simulation that explains real life has to reproduce the facts every real economy shows (Kaldor's "
               "stylized facts): wages about 55–65% of GDP, capital about three years of output earning 5–10%, "
               "investment about a fifth of GDP. When a fact turns red, the economy (or a policy) has gone somewhere "
               "no real economy goes: a lesson in itself, or a sign the setup needs changing.",
        "setting": "Dashboard → Model health (hover a row for its source).",
    },
    "cpi": {
        "title": "Measuring inflation",
        "what": "The first weeks are price discovery and don't count. After that a chained monthly index (100 = the "
                "base day) compares the cost of the basket people actually buy.",
        "why": "Statistics offices chain-link price indexes monthly. Measuring from day 1 counted the market finding "
               "its level as inflation (+316%).",
        "setting": "Setup → Central government: price-index warm-up.",
    },
}


def explain_rule(key):
    if key not in RULES:
        raise ValueError(f"rule must be one of: {', '.join(RULES)}")
    r = RULES[key]
    return {"metric": key, "title": r["title"], "value": None, "summary": r["what"],
            "parts": [], "notes": [f"Why it matters: {r['why']}", f"Where to change it: {r['setting']}"]}
