"""Game rules: every world-wide setting, chosen on the setup screen before a game starts.

A World owns one Rules object and keeps it for the whole game. Rules give the
defaults for new agents (each agent can still be edited individually) and the
world-wide mechanics (thresholds, prices, death, depression, meetings).

Per-agent values (marked "spread") are either a number or a distribution that
each new agent is drawn from; see distributions.py.
"""

import math
from dataclasses import asdict, dataclass, field, fields

from . import distributions
from .catalog import BY_ID, CAPITAL_GOODS, CATALOG, OWN_USE_GOODS, TECH_SERVICES, default_build_cost

GOODS = tuple(e["id"] for e in CATALOG)   # every good; each is made by its own industry (assets)
# Default split (a game's rules can change what each good does, see Rules.effects):
CONSUMABLES = tuple(e["id"] for e in CATALOG if any(f > 0 for f in e["effects"].values()))  # relieve a need
LABOR = "labor"                       # a capacity sold each step in the labour market; never held
RESOURCES = GOODS                     # what agents hold and trade face to face
PRICED = GOODS + (LABOR,)             # everything with a price (labour's price is the wage)
# Sleep is recovered by resting; every other need is relieved by consuming goods.
NEEDS = ("hunger", "sleep", "thirst", "boredom", "health", "energy", "shelter")
PRICE_MODES = ("cost", "scarcity", "fixed")
MAX_LAYERS = 10


def _catalog_layers(inputs):
    """{good: layer}: 1 for primary industries, else 1 + the deepest layer among its inputs.
    Raises ValueError on a cycle (a good that ends up being its own input)."""
    layers, visiting = {}, set()

    def layer(g):
        if g in layers:
            return layers[g]
        if g in visiting:
            raise ValueError(f"inputs form a loop through {g}")
        visiting.add(g)
        recipe = inputs.get(g, {})
        layers[g] = 1 + max((layer(i) for i in recipe), default=0)
        visiting.discard(g)
        return layers[g]

    for g in GOODS:
        layer(g)
    return layers


_DEFAULT_LAYERS = _catalog_layers({e["id"]: e["inputs"] for e in CATALOG if e["inputs"]})
RAW = tuple(g for g in GOODS if g not in CONSUMABLES)   # only used as industry inputs

# Labour per unit falls with depth: a layer-1 industry makes 4 units per unit of labour, each
# layer deeper 1 more (layer 6: 9), so deeper industries need less labour per unit on average.
# Labour-intensive exceptions set their own productivity in the catalog (housing, healthcare...).
BASE_PRODUCTIVITY = 4.0
PRODUCTIVITY_PER_LAYER = 1.0
# Labour intensity: every industry needs LABOUR_INTENSITY times the labour per unit of the catalog
# figures above, and each asset share employs LABOUR_INTENSITY times the catalog's jobs, so output
# per share (and so capital per unit of output) is unchanged. Calibrated (with CAPITAL_INTENSITY) so
# that wages are about half to two thirds of value added, firms have jobs for about the whole
# workforce, and a day's work buys more than a day of living (at 1, a day's work bought about 5 days
# of living and only 20% of people were needed; at 3, with the cost of capital in prices, it bought
# less than one and 10-30% of people went without; at 2, jobs ran short of workers).
LABOUR_INTENSITY = 2.5
# Capital intensity: building one asset share takes CAPITAL_INTENSITY times the catalog's capital
# goods (catalog.default_build_cost). Calibrated so that, at normal-cost prices, the capital stock is
# about three years of value added (K/Y about 3, as in real economies), so the cost of capital is a
# real part of prices and capital earns a realistic 5-10% a year (at 1, K/Y was 0.3 and capital
# earned 50-700% a year). See docs/calibration-2026-11-29/calibrate_capital.py.
CAPITAL_INTENSITY = 10.0


def default_productivity(good, layer):
    override = BY_ID[good].get("productivity")
    base = override if override is not None else BASE_PRODUCTIVITY + PRODUCTIVITY_PER_LAYER * (layer - 1)
    return base / LABOUR_INTENSITY


def default_asset_labor(good, layer):
    return BY_ID[good].get("asset_labor", 0.1 if layer == 1 else 0.2) * LABOUR_INTENSITY


def default_build_capital(good, layer):
    """Capital goods (units) needed to build one new asset share of ``good``'s industry."""
    return {k: v * CAPITAL_INTENSITY for k, v in default_build_cost(good, layer).items()}


def default_depreciation(good):
    """Yearly wear of an industry's plant (1-5%): buildings last longest, machines and technology
    wear out fastest."""
    if good in ("housing",):
        return 0.01
    if good in ("banking",) or good in CAPITAL_GOODS or good in TECH_SERVICES or good == "electronics":
        return 0.05 if good != "banking" else 0.02
    return 0.03 if _DEFAULT_LAYERS[good] == 1 else 0.04


def main_need(effects):
    """The need a good relieves most (its biggest positive effect), or None."""
    best = max(((f, n) for n, f in effects.items() if f > 0), default=None)
    return best[1] if best else None


@dataclass
class Rules:
    # Starting agents (spreads)
    agents: int = 3
    inventory: dict = field(default_factory=lambda: {e["id"]: e["stock"] for e in CATALOG})
    # Starting asset shares: for each good, 10% of the agents own all its assets, drawn separately
    # per good, so most agents own none and live by selling labour. The average per agent comes
    # from the catalog (bigger industries for goods many people need).
    assets: dict = field(default_factory=lambda: {e["id"]: {"dist": "tiered", "average": e["shares"], "tiers": [
        {"agents": 10, "share": 100}, {"agents": 90, "share": 0}]} for e in CATALOG})
    # Starting money per agent. With money_velocity on it only sets the scale of prices (a
    # day's wage is roughly 6% of it); what makes agents rich or poor is velocity and how
    # money is shared out (try a tiered spread).
    money: object = 3000.0
    movement: object = field(default_factory=lambda: {"dist": "uniform", "min": 5, "max": 25})
    start_needs: object = field(default_factory=lambda: {"dist": "uniform", "min": 0.0, "max": 0.5})

    # Labour (see labor.py): every agent can work up to labor_capacity units per step (spread),
    # scaled by its efficiency. Labour is never stored: it is sold each step in the labour
    # market and anything unsold is lost. Goods are only made by assets worked by labour.
    labor_capacity: object = 0.5
    # Labour market: base wage = labor_share x value one unit of labour produces; an agent's
    # general need = money_weight x (how far its money is below comfort_steps steps of cost of
    # living) + (1 - money_weight) x its most pressing need. It offers
    # participation_floor + (1 - participation_floor) x need of its free capacity and asks
    # wage x (1 + bargaining_spread x (wellbeing - need)).
    labor_share: float = 0.6
    # After the first day the wage moves symmetrically with the labour market (excess demand or
    # supply): starting at up to wage_adjust_speed per month (default 2%/month), doubling each
    # consecutive month the pressure persists in the same direction (2% -> 4% -> 8% ...) up to
    # wage_speed_max. 0 = the old rule (labor_share x value of output x the demand multiplier).
    wage_adjust_speed: float = 0.02      # base monthly max upward adjustment (2%/month)
    wage_down_speed: float = 0.02        # base monthly max downward adjustment (symmetric: 2%/month)
    wage_speed_max: float = 0.64         # cap on accelerated monthly wage adjustment (64%/month)
    # How wages move (wage_rule):
    # "phillips" (default): a wage Phillips curve. Yearly wage growth = indexation x expected
    #   inflation + phillips_slope x labour-market gap (gap = (wanted - offered) / the larger, -1..1),
    #   within +-wage_growth_cap a year. Wages fall more slowly than they rise: a negative gap
    #   counts only (1 - wage_down_rigidity) (in real data many workers get no nominal cut).
    # "accelerating": the older rule above (speed doubling each month of pressure, up to
    #   wage_speed_max a month), which can spiral without bound.
    wage_rule: str = "phillips"
    phillips_slope: float = 0.08
    # Job search and matching (Diamond-Mortensen-Pissarides). A worker hired by a firm keeps that job
    # (it works only for that employer) until the job ends: a share job_separation_month of jobs end
    # each month (quits, closures), and a worker its employer hasn't needed for layoff_days days in a
    # row is laid off (firms keep staff through short dips: labour hoarding). A job
    # seeker finds a job on a given day with the chance that makes job_finding_month x sqrt(tightness)
    # a month (at most job_finding_max_month), tightness = vacancies (labour employers can pay for beyond their own
    # workers) / labour job seekers offer: jobs take time to find, more so when vacancies are few.
    # Unemployment then settles near separations / (separations + job finding), and with the Phillips
    # curve the wage reads tightness: (vacancies - job seekers) / the larger. Off: a daily spot market
    # (whoever offers labour is hired the same day if anyone can pay).
    job_matching_enabled: bool = True
    job_separation_month: float = 0.02
    job_finding_month: float = 0.35
    job_finding_max_month: float = 0.5      # (even very tight markets: about 50% a month, US 2022)
    layoff_days: int = 30
    wage_down_rigidity: float = 0.7
    wage_growth_cap: float = 0.25
    # Specialization (labour module): working in an industry builds experience there. A worker's
    # time is worth skill = 1 + (skill_max - 1) x (1 - e^(-experience / skill_scale)) units of
    # labour in that industry (up to 2x by default; experience in units of labour worked),
    # employers hire the cheapest per unit of work, and its autonomous production in unrelated
    # goods falls toward auto_skill_floor (5%) of the start as its other experience grows.
    specialization_enabled: bool = True
    skill_max: float = 2.0
    skill_scale: float = 60.0
    auto_skill_floor: float = 0.05
    money_weight: float = 0.5
    comfort_steps: int = 50
    participation_floor: float = 0.2
    bargaining_spread: float = 0.5
    # Labour capacity module: efficiency = 1 - sum(weight x need) - depression penalty, at least
    # min_efficiency. Wellbeing uses the same weights.
    efficiency_weights: dict = field(default_factory=lambda: {"hunger": 0.3, "thirst": 0.3, "sleep": 0.2,
                                                              "boredom": 0.1, "health": 0.2, "energy": 0.1,
                                                              "shelter": 0.1})
    depression_penalty: float = 0.3
    min_efficiency: float = 0.2
    # Needs only start to cut efficiency above efficiency_onset: drag = weight x (level - onset) /
    # (1 - onset). A half-met need (a mild headache, a late lunch) costs nothing; a need near 1.0
    # costs its full weight. 0 = the old rule (every bit of every need drags).
    efficiency_onset: float = 0.5
    # Free leisure: most boredom is relieved for free (rest, friends, walks): boredom falls by
    # free_leisure_relief a day before any entertainment good. Depression needs boredom at 1.00 for
    # depression_days in a row, and lifts once boredom is back below the seek threshold.
    free_leisure_relief: float = 0.006
    depression_days: int = 60
    # Health holds up while basic needs are met: with hunger, thirst and shelter all below the seek
    # threshold, health need falls by health_recovery a day instead of growing (healthcare goods
    # relieve it faster); with any of them unmet it grows at its rate (penalties may double it).
    health_recovery: float = 0.003

    # Consumption: how fast needs grow (spreads), and what consuming does
    rates: dict = field(default_factory=lambda: {"hunger": 0.010, "sleep": 0.005, "thirst": 0.015,
                                                 "boredom": 0.008, "health": 0.003, "energy": 0.004,
                                                 "shelter": 0.002})
    # What consuming one unit of a good does to each need: effects[good] = {need: fit}, fit in
    # [-1, 1]. A positive fit relieves the need by
    #     relief_per_unit x fit x (1 + layer_bonus x (layer - 1))
    # so goods from deeper industry layers relieve more per unit (layer 1: x1, layer 3: x2 at 0.5);
    # a negative fit worsens it by relief_per_unit x |fit| (harm isn't scaled by layer). A good can
    # do several things at once: fast food relieves hunger and boredom but harms health. Goods
    # missing here do nothing to needs (pure industry inputs). Sleep can only be harmed (it is
    # recovered by resting). Sending this replaces the whole table.
    relief_per_unit: float = 0.1
    layer_bonus: float = 0.5
    effects: dict = field(default_factory=lambda: {e["id"]: dict(e["effects"]) for e in CATALOG if e["effects"]})
    seek_threshold: float = 0.5        # above this: consume / seek a trade / rest
    target_level: float = 0.3          # ... until the need is below this
    sleep_recovery: object = 0.05      # sleep recovered per step while resting (spread)
    # Personality: the share of its companies' profits an owner takes out as dividends; the rest
    # is retained by the company (company cash) to pay wages and build new capacity in its own
    # industries. Banks retain the rest as equity, which lets them lend more. (spread)
    payout_ratio: object = field(default_factory=lambda: {"dist": "uniform", "min": 0.2, "max": 0.8})
    # Personality: risk appetite (0 = cautious, 1 = entrepreneur): how big it builds and whether it
    # borrows to invest (from 0.3 up). (spread)
    risk_appetite: object = field(default_factory=lambda: {"dist": "uniform", "min": 0.0, "max": 1.0})
    # Personality module: frugal (0) - lavish (1). Lavish agents spend more of their spare money on
    # comfort (leisure_rate x lavishness a day, on leisure_needs) and adapt to entertainment (each
    # unit relieves 1 / (1 + adaptation_strength x lavishness x recent units)); frugal ones barely
    # spend and keep enjoying the same. risk_appetite and payout_ratio are traits too.
    personality_enabled: bool = True
    lavishness: object = field(default_factory=lambda: {"dist": "uniform", "min": 0.0, "max": 1.0})
    leisure_rate: float = 0.02
    # Consumption out of income (Keynes's consumption function): every day an agent also spends
    # lavishness x leisure_income_share of its disposable income above its living costs (wages,
    # dividends, rent, benefits; smoothed over a month) on comfort goods. With lavishness spread 0-1,
    # the average marginal propensity to consume out of surplus income is half of this (households
    # spend about half of a windfall within months: Parker et al. 2013). Without it, profits came back
    # as spending only once they had piled up as savings, and the economy ran short of demand.
    leisure_income_share: float = 1.0
    leisure_needs: list = field(default_factory=lambda: ["boredom", "health"])
    adaptation_needs: list = field(default_factory=lambda: ["boredom"])
    adaptation_strength: float = 0.5
    # Idle money is invested: what an agent can't put into businesses buys government bonds (up to
    # the debt limit); the rest stays in the bank to be lent out.
    savings_to_bonds: bool = True
    # Governments issue bonds to finance deficits, not to collect idle savings: savers may buy
    # new bonds only while the treasury holds less than bond_cash_buffer_days of its spending.
    bond_cash_buffer_days: float = 30.0
    # Saving channel of monetary policy: discretionary spending (stocking up beyond what is needed,
    # leisure purchases) is scaled by exp(-elasticity x (real rate - neutral rate)), the real rate
    # being the policy rate minus expected inflation (a year). Higher real rates: people save more.
    interest_saving_elasticity: float = 1.0

    # Trading: a buyer buys a random multiple of what it needs, in [purchase_min, purchase_max]
    purchase_min: float = 1.0
    purchase_max: float = 3.0

    # Market dynamics: stockpiling when a resource is becoming scarce. A resource is
    # "becoming scarce" when its average units per living agent fell by at least
    # scarcity_trigger over the last scarcity_window steps. Agents then want a reserve
    # of stockpile_steps steps of their own net use (more the faster it falls, up to 3x),
    # buy it with money only, spending at most stockpile_budget of their money per trade,
    # and don't sell into their reserve.
    # Modules (see MODULES below): switch whole parts of the economy on or off.
    commerce_enabled: bool = True      # agents trade goods with each other
    industries_enabled: bool = True    # assets make goods with labour (and the labour market)
    stockpiling_enabled: bool = True
    scarcity_window: int = 100
    scarcity_trigger: float = 0.1
    stockpile_steps: int = 100
    stockpile_budget: float = 0.5

    # Assets and production. Each good has its own asset type; the only assets are the
    # starting ones (``assets`` above) and they only change hands between agents.
    # One whole asset employs up to asset_labor[g] units of labour per step, and each unit of
    # labour makes productivity[g] units of the good, so
    #     output = productivity x min(labour available, shares x asset_labor).
    # Every productivity_growth_steps steps productivity grows by productivity_growth[g]
    # (0.05 = 5%) and the labour an asset needs falls by labor_saving[g] (0.03 = 3%), both
    # compounding a little each step: industries get less labour-intensive over time.
    # Asset price = profit per step at full capacity (output x price of g - labour x wage) /
    # (required return + depreciation per step), never below 0: a plant that wears out is worth
    # its profits discounted at the required return, shrinking as it wears (a decaying annuity).
    # Agents hold shares (fractions). They keep cash for their needs plus liquidity_units of
    # every resource at current prices, and once at least min_investment is spare they buy
    # shares from owners that are short of cash.
    investing_enabled: bool = True
    # Extraction (layer 1) takes half the labour per unit of the other layers: a layer-1 asset
    # employs 0.1 labour and each unit of it extracts 4 units; other assets employ 0.2 labour
    # making 2 units each. Every asset makes 0.4 units per step when fully staffed. (Seven needs
    # served by 33 industries need about twice the output per worker of the old 3-good economy.)
    asset_labor: dict = field(default_factory=lambda: {g: default_asset_labor(g, _DEFAULT_LAYERS[g]) for g in GOODS})
    productivity: dict = field(default_factory=lambda: {g: default_productivity(g, _DEFAULT_LAYERS[g]) for g in GOODS})
    productivity_growth: dict = field(default_factory=lambda: {g: 0.02 for g in GOODS})
    productivity_growth_steps: int = 360
    labor_saving: dict = field(default_factory=lambda: {g: 0.01 for g in GOODS})
    # Depreciation: every industry's plant wears out by depreciation[g] a year (a year is
    # 12 x month_steps steps), so asset shares shrink unless they are replaced by building.
    depreciation: dict = field(default_factory=lambda: {g: default_depreciation(g) for g in GOODS})
    # Idle plant is retired: an industry's plant beyond its demand at normal_utilisation (factories run at
    # about 80% of capacity on average: US Federal Reserve, G.17) wears out idle_scrap_rate a year faster
    # (unused plant isn't maintained; firms close what they can't use). Capacity then follows demand
    # down, as building makes it follow demand up. 0 = off (the default for now: with 0.5 a year, plus
    # perishables made to demand, overcapacity fell from 3x to 2x demand and waste from 22% to 11% of GDP,
    # but unemployment rose from ~4% to ~23%: the rotting output was paying wages and nothing else spends
    # in its place yet; docs/BACKLOG.md). Try 0.5 to see it.
    idle_scrap_rate: float = 0.0
    normal_utilisation: float = 0.8
    asset_return: dict = field(default_factory=lambda: {g: 0.0001 for g in GOODS})
    # What investors require from a business (to value it, and to build or buy one): the central
    # bank's rate + required_return_premium a year (the equity risk premium, about 4-6% in real
    # markets), or asset_return[g] a day if higher. Higher rates make firms worth less, so fewer are
    # built: how interest rates reach investment.
    required_return_premium: float = 0.06
    # Normal-cost pricing: prices cover inputs, labour, and the cost of the capital that makes the
    # good (its wear + the required return on it, per unit at full capacity). Firms plan on a
    # required return that follows the actual one slowly, halving the gap every
    # cost_of_capital_half_life_days (0 = at once): a rate rise cuts what firms are worth (and so
    # building) at once, and reaches prices only gradually (the "cost channel").
    cost_of_capital_half_life_days: float = 365.0

    # Industries. Every good is made by its own industry (its assets are the capital).
    #   primary (extraction):  capital + labour            -> output (no inputs)
    #   secondary:             capital + labour + inputs   -> output
    # inputs[g] = {input good: units used per unit of g made}; a good with no entry is primary.
    # Output is limited by whichever runs out first (fixed proportions, "Leontief"):
    #     output = min(productivity x labour used, input stock / units per output, ...)
    # Owners of secondary industries want input_buffer_steps steps of inputs at full capacity;
    # when their stock falls below input_reorder of that they go out and buy back up to it.
    inputs: dict = field(default_factory=lambda: {e["id"]: dict(e["inputs"]) for e in CATALOG if e["inputs"]})
    # Layers: primary industries are layer 1; an industry using layer-n goods is layer n + 1.
    # Industries deeper than industry_layers (1-10, chosen when the game starts) don't exist in
    # this game: nobody owns, holds or makes their goods.
    industry_layers: int = max(_DEFAULT_LAYERS.values())
    # Industries left out of this game by choice (a simpler game). Any industry whose recipe
    # needs a good that doesn't exist (excluded, or too deep) is left out too: see auto_excluded.
    excluded_industries: list = field(default_factory=list)
    # Building new capacity. New asset shares of industry g are built from capital goods:
    # build_cost[g] = {capital good: units per share} (machinery, construction, electronics).
    # An investor starts a project when an existing asset is worth at least build_min_q times
    # what building one costs (Tobin's q), buys the capital goods (activity "building"), and
    # turns them into new shares once it holds them all. Projects not finished within
    # project_steps are dropped (the goods bought so far stay with the agent).
    building_enabled: bool = True
    build_cost: dict = field(default_factory=lambda: {g: default_build_capital(g, _DEFAULT_LAYERS[g]) for g in GOODS})
    build_min_q: float = 1.0
    # Investment function (Tobin's q with adjustment costs, Hayashi 1982): each industry's capacity may
    # grow, a year, by its depreciation rate + (q - 1) / investment_adjustment (at most
    # investment_max_year), so the higher q, the faster it is built, and a rate rise that lowers q slows
    # building everywhere, not only where q falls below 1. The room accrues daily (at most a month's)
    # and projects draw on it. 0 = no limit (anyone with cash builds the best q at once): the default
    # for now, because investment here is limited by the capital goods made, not by the cost of
    # finance: with 10 and 12% a year, a 10% policy rate cut investment 4-24% vs 0% on two seeds
    # (docs/matching-2026-11-29), not yet a robust transmission.
    investment_adjustment: float = 0.0
    investment_max_year: float = 0.12
    project_steps: int = 300
    # Expiry: a unit of good g is thrown away shelf_life[g] steps after it was made (0 = never).
    expiry_enabled: bool = True
    shelf_life: dict = field(default_factory=lambda: {e["id"]: e["shelf_life"] for e in CATALOG})
    input_buffer_steps: int = 20
    input_reorder: float = 0.5
    # Cost floor (scarcity prices only): a secondary good never sells below the cost of the inputs
    # it is made from, at current prices. (Labour isn't included: the wage itself is set from the
    # value labour adds, so including it would let wages and prices push each other up.)
    cost_floor: bool = True
    # Margin over full cost (inputs + labour + the cost of capital, which already pays owners their
    # required return): 0 = no profit beyond that in competitive markets; market power adds the markup.
    cost_floor_margin: float = 0.0
    # An industry stops working while its owner holds this many units of what it makes, or more
    # than output_buffer_steps steps of its output (beyond its own input buffer): produce to demand
    # (0 = no limit).
    max_output_stock: int = 200
    output_buffer_steps: int = 30
    # Produce to demand (a scenario, off by default): the buffer above is output_buffer_steps days
    # of the owner's share of the market's recent sales (its plant's share of the industry's
    # capacity), not of its own full capacity, and input buffers follow the same plan. With no
    # mechanism that turns owners' profits back into spending, firms that only replace what sold
    # hire fewer people, who then buy less: employment fell to 40-50% and deprivation rose (a
    # Keynesian paradox-of-thrift spiral). Off: firms stock ahead by capacity, and some perishable
    # output goes to waste (about 10% of GDP).
    produce_to_demand: bool = False
    # Perishables made to demand: a maker of a perishable good holds at most what its share of the market's
    # demand clears in half the shelf life, instead of half the shelf life of its full capacity (which rots
    # where capacity is several times demand). Off by default for now: that rotting output pays wages,
    # and without it unemployment rose to 15-45% (docs/BACKLOG.md).
    perishables_to_demand: bool = False
    # Industries whose value added per unit of labour is below the wage stop hiring. Off by
    # default: while prices adjust, a high wage can stop cheap essentials (water) and starve agents.
    profit_check: bool = False
    # How labour is shared: "value" = employers and industries where labour creates the most value
    # (productivity x (price - inputs)) first; "even" = random employer order, and each owner
    # spreads its labour evenly over its industries.
    labor_priority: str = "even"
    liquidity_units: float = 3
    min_investment: float = 150
    # Capitalists keep cash to pay for the labour their assets need: a purchase must leave them
    # holding at least capital_cash_ratio x (value of all their assets, the new one included) in cash.
    capital_cash_ratio: float = 0.2

    # Stock band, per need: an agent keeps enough goods to cover stock_steps steps of that need's
    # own growth (e.g. 100 steps of hunger at 0.01/step = 1.0 of relief: about 7 food or 17 grain).
    # Below stock_steps x restock_below it goes out to buy back up to the cap (paid in money,
    # within stockpile_budget); goods above the cap are surplus it goes out to sell. It never
    # sells below the floor. Perishable goods are only stocked up to what it would use before
    # they expire.
    selling_enabled: bool = True
    stock_steps: int = 100
    restock_below: float = 0.5

    # Central government (see government.py): a minimum interest rate that no asset's return
    # may fall below, and units of labour bought every step with newly created money.
    # The central bank's Basel rule: a bank's equity >= capital_ratio x its loans (risk-weighted
    # assets). Off with the government.
    government_enabled: bool = True
    gov_min_rate: float = 0.0
    # Central bank rule (Taylor rule): once a month it sets the policy rate (per year) to
    # neutral real rate + inflation + 0.5 x (inflation - target) + 0.5 x output gap, the gap read
    # from unemployment (Okun's law: 2% of output per point above taylor_unemployment), within
    # 0-20% a year. Off: the policy rate stays where the player puts it (gov_min_rate).
    taylor_enabled: bool = True
    # Central banks move gradually: each month the rate keeps taylor_smoothing of last month's
    # rate and moves (1 - smoothing) of the way toward what the rule asks (0.93 a month is about 0.8 a quarter, the inertia estimated for real central banks),
    # never above taylor_max_rate.
    taylor_smoothing: float = 0.93
    taylor_max_rate: float = 0.20
    inflation_target: float = 0.02
    # Approval: how agents feel inflation away from the target, on a log scale. The excess is
    # d = |ln((1 + inflation) / (1 + target))| and the inflation score is 1 / (1 + d / d_half), with
    # d_half = ln(1 + approval_inflation_half): 10% too high (or too low) halves the score, and
    # every further multiplication of prices hurts again, but less than the one before.
    approval_inflation_half: float = 0.10
    neutral_rate: float = 0.02
    taylor_unemployment: float = 0.05
    # What the Taylor rule reads: "core" inflation (12-month trimmed mean: the biggest price rises and
    # falls left out, steadier) or "headline" (the whole CPI); unemployment of "people" (the ILO rate:
    # the unemployed / the labour force) or of "labour" (units of labour offered that nobody hired).
    taylor_inflation_measure: str = "core"
    taylor_unemployment_measure: str = "people"
    gov_labor_purchase: float = 0.0
    # Government bonds (bonds.py): when taxes can't pay for its policies and the benefit, the
    # government borrows, up to gov_debt_limit x a year's GDP, at the policy rate + gov_bond_spread
    # (per day; 1% a year), for gov_bond_days days.
    # Labour law: wages are paid "daily", "weekly" or "monthly" (earned every day, paid on payday,
    # salary tax withheld when paid). Can be changed during the game in the Government tab.
    pay_period: str = "daily"
    gov_bonds_enabled: bool = True
    gov_debt_limit: float = 0.6
    gov_bond_spread: float = (1.01 ** (1 / 360)) - 1
    gov_bond_days: int = 360
    # Risk premium: new bonds pay gov_bond_risk_max (a year) x (debt / debt limit)^2 more.
    gov_bond_risk_max: float = 0.10
    gov_min_wage: float = 0.0          # lowest wage per unit of labour (a day's work); 0 = none
    # Public spending policies (see policies.py): what the treasury pays for, to whom, how shared.
    # Default: a safety net paying hungry or thirsty agents what they lack for food and water.
    gov_policies: list = field(default_factory=lambda: [dict(p) for p in _default_policies()])
    capital_ratio: float = 0.12
    # Central bank: banks keep reserve_ratio x deposits in an account at the central bank, which
    # pays reserve_rate on it; as lender of last resort it lends to solvent banks that run out of
    # cash, at the policy rate + llr_penalty (per step).
    reserve_ratio: float = 0.1
    reserve_rate: float = 0.0
    lender_of_last_resort: bool = True
    llr_penalty: float = 0.00005501       # 2% a year
    # Taxes (shares) and spending. Production tax: of the money of every sale of goods (seller
    # pays). Salary tax: of every wage. Profit tax: of company and bank profits. The treasury pays
    # public works, then an unemployment benefit of benefit_rate x the wage for labour offered and
    # not hired, then the player's spending policies.
    tax_production: float = 0.05
    tax_wage: float = 0.10
    tax_profit: float = 0.15
    benefit_rate: float = 0.4
    # What happens to money left in the treasury after that, each day: the player decides. In this
    # order, each a share of the cash still there after the step before: repay debt early (soonest
    # due first), hire idle labour for public works, pay out equally to every agent (transfers).
    # The rest stays in the treasury (all 0 = everything is kept). Nothing is borrowed for this.
    # Funding strategy. Every expense is paid from cash the treasury already holds (taxes, bond
    # sales): nothing is paid with new money unless the player lets the central bank finance the
    # treasury (money_financing, off). Bonds (when gov_bonds_enabled) are issued by bond_issue_mode:
    #   "cover_spending": only when a planned expense lacks cash;
    #   "cash_buffer": also to keep bond_cash_buffer_days of spending in cash;
    #   "fixed": also bond_issue_month of new bonds every month (cash kept for later).
    # Money raised and not spent stays in the treasury for the future.
    bond_issue_mode: str = "cover_spending"
    bond_issue_month: float = 0.0
    money_financing: bool = False
    # Leftover cash is only used above a reserve of surplus_reserve_days of average spending (so the
    # benefit and "as needed" policies have a buffer when taxes dip).
    surplus_reserve_days: float = 30.0
    surplus_repay_debt: float = 1.0
    surplus_public_works: float = 1.0
    surplus_transfers: float = 0.0
    # What public works (labour the government hires: labour bought each day and leftover cash)
    # produce: "services" = public services that relieve the need people suffer from most (water,
    # health, ...), neediest first, as a public service policy would; "infrastructure" = public
    # capital (roads, grids, ports) that raises every industry's productivity; "nothing" = jobs only
    # (Keynes's "digging holes": income without output).
    public_works_output: str = "services"
    # Infrastructure: a stock of public works labour that wears out infrastructure_depreciation a
    # year; every industry's productivity is x (1 + stock / (agents x infrastructure_scale)) ^
    # infrastructure_elasticity (the output elasticity of public capital, about 0.1: Bom and
    # Ligthart 2014). With a scale of 30, 30 units of labour per person raise productivity 7%.
    infrastructure_elasticity: float = 0.1
    infrastructure_scale: float = 30.0
    infrastructure_depreciation: float = 0.03
    # More fiscal levers (live in the Government tab; 0 = off):
    # - wage subsidy: the treasury pays this share of the wages firms pay (so they can afford more labour);
    # - investment tax credit: the treasury refunds this share of what new plant costs (so more plants are
    #   worth building: Tobin's q on the cost after the credit);
    # - income floor: anyone whose cash would last fewer than this many days of their living costs is
    #   topped up to it (a minimum income guarantee), paid as needed and borrowed like planned spending.
    gov_wage_subsidy: float = 0.0
    gov_investment_credit: float = 0.0
    gov_income_floor_days: float = 0.0

    # Banking (see banking.py). Banks are an industry ("banking"): its plant is built from capital
    # goods, runs on labour and electricity and makes the banking services that loans use up
    # (one unit per loan_per_service lent). A bank also needs its founder's own money: at least
    # bank_min_capital (Basel-style minimum capital) goes in as its equity before it can open.
    # Rates are per step; the deposit rate is never below the government's minimum rate.
    banking_enabled: bool = True
    starting_banks: int = 3            # agents that start with a banking plant (and open a bank)
    starting_bank_shares: float = 1.0  # banking shares each of them starts with
    bank_min_capital: float = 1000.0   # founder's own money a bank needs to open (and to lend)
    bank_liquidity: float = 0.05       # vault cash each bank keeps itself (x deposits) before lending
    deposit_rate: float = (1.01 ** (1 / 360)) - 1   # 1% a year base deposit rate (cost on all deposits)
    bank_rate_competition: bool = True # banks adjust their deposit rates to compete for deposits
    loan_spread: float = 0.00013554       # 5% a year: loan rate = deposit rate + this
    loan_steps: int = 300              # loans are repaid over this many steps
    max_loan_to_value: float = 0.6     # debt <= this x the borrower's asset shares (+ what it builds)
    loan_per_service: float = 250.0    # money lent per unit of banking services used
    default_steps: int = 30            # unpaid steps in a row before a loan defaults
    # Mortgages (housing market + banks): a bank lends up to mortgage_ltv of a house's price over
    # mortgage_years, at its loan rate + mortgage_premium (per day), only if the installment plus the
    # borrower's other loan payments are at most mortgage_dti of its income; after
    # mortgage_default_days of missed payments the bank forecloses. Changeable in the Banks tab.
    mortgage_years: float = 30
    mortgage_dti: float = 0.35
    mortgage_ltv: float = 0.9
    mortgage_premium: float = 0.0
    mortgage_default_days: int = 90
    deposit_share: float = 0.5         # share of spare cash agents deposit each step
    # Budget: every agent knows what living costs it (the cheapest goods for each need, housing
    # included) plus what its loans cost per step, and keeps budget_steps steps of that (a
    # "month") before it invests or builds with anything left over.
    budget_steps: int = 30
    # Consumer credit: an agent that can't pay for what it needs now may borrow the gap.
    consumer_credit: bool = True
    # Steps are days: a month is month_steps steps. Banks lend an agent at most loan_income_share
    # of its monthly income (income per step x month_steps) in total, for any purpose; loans for
    # building also need collateral (max_loan_to_value). Can be changed in the game.
    month_steps: int = 30
    # Starting stock of each good is at most this many months of an average agent's use of it
    # (0 = no cap): scarce goods then get dearer, which makes their industries worth building.
    max_stock_months: float = 6
    loan_income_share: float = 0.4

    # Prices
    # "cost" (default): base price = (inputs + labour + the cost of capital) x (1 + cost_floor_margin),
    # x the markup (market power: markup_rule) x an inventory factor (see World.update_stock_factors),
    # never below the variable cost (variable_cost_floor); "scarcity": the older money / units x
    # (1 - share) x the price level (M x V = P x Y); "fixed": fixed_prices.
    price_mode: str = "cost"
    # Price level (quantity theory of money, M x V = P x Y): the scarcity formula sets relative
    # prices; all of them are then scaled so that a year of what people consume costs
    # money supply x money_velocity. With velocity 4, money changes hands 4 times a year and an
    # average agent's cash lasts about a quarter of a year. 0 = off (the plain scarcity formula,
    # where money is valued against every unit held, so agents hold years of living in cash).
    money_velocity: float = 4.0
    price_level_speed: float = 0.02    # share of the gap to the target level closed each day
    fixed_prices: dict = field(default_factory=lambda: {r: 50.0 for r in PRICED})

    # Market adjustment on top of the base price, per resource:
    #   demand pressure = ((buyers + 1) / (sellers + 1)) ** price_elasticity[r]
    #     buyers = agents that want it (need, reserve, below the stock floor);
    #     sellers = agents with some to spare.
    #   concentration  = 1 + concentration_weight[r] x C, where C is 0 when the available
    #     (sellable) supply is spread evenly over its holders and 1 when one agent holds it all.
    #   buying power  = 1 / (1 + buyer_power_weight[r] x B), where B is 0 when the money of the
    #     agents that want it is spread evenly over them and 1 when one buyer has it all: a few
    #     big buyers (monopsony) push prices down, as many sellers chase few customers.
    # Target multiplier = pressure x concentration x buying power, within [price_floor, price_cap]; the
    # multiplier moves price_adjust_speed of the way to the target each step. When buyers
    # outnumber sellers, each extra unit in the same deal costs unit_markup more (compounding).
    demand_pricing_enabled: bool = True
    # How market power sets the markup (cost prices): "cournot" (default): firms in an industry with
    # n equal-sized producers facing demand elasticity e charge 1 / (1 - 1 / (n x e)) times cost
    # (Cournot oligopoly: a monopoly at e = 3 charges 1.5x, 3 firms 1.13x, 10 firms 1.03x); n is the
    # effective number of producers, 1 / HHI of how the industry's capacity is split among owners.
    # Shortages and gluts still move prices through the inventory factor. "headcount": the older
    # rule above (buyers vs sellers counted by heads x concentration), which pushed most prices to
    # the 4x cap.
    markup_rule: str = "cournot"
    market_elasticity: float = 3.0
    price_elasticity: dict = field(default_factory=lambda: {r: 0.5 for r in PRICED})
    concentration_weight: dict = field(default_factory=lambda: {r: 1.0 for r in PRICED})
    buyer_power_weight: dict = field(default_factory=lambda: {r: 1.0 for r in PRICED})
    price_adjust_speed: float = 0.2
    # Sticky prices: 0 = perfectly flexible (default); 0.9 = posted prices close only 10% of the gap
    # to the market price each day (menu costs: why real inflation is slow). Changeable in game.
    price_stickiness: float = 0.0
    # Inventory factor (cost prices): sellers' unsold stock of a good vs stock_target_days of its
    # flow (recent use, or stock_min_flow_share of its industry's capacity if more). Over the target
    # its price falls, under it rises, at most stock_adjust_speed a day (1%: shop prices change slowly), within stock_factor_min/max.
    stock_target_days: float = 30.0
    stock_min_flow_share: float = 0.05
    stock_adjust_speed: float = 0.01
    # How strongly a good's unsold stock moves its price: price x (stock / normal stock) ^ -elasticity.
    # Prices respond to inventories far less than one-for-one in the data (markups move modestly with
    # inventories: Kryvtsov and Midrigan 2013); at 1, twice the normal stock halved a price and the price
    # index swung 4-5% a month as stocks cycled. 0.5 cut that to about 3.4% with jobs unchanged.
    stock_elasticity: float = 0.5
    stock_factor_min: float = 0.2
    stock_factor_max: float = 3.0
    price_factor_cap: float = 4.0         # demand x inventory move a price at most this many times
    # Shutdown rule (cost prices): a posted price never falls below the good's variable cost (its
    # inputs + the labour per unit at the wage, with production tax). A firm with unsold stock
    # stops making more rather than sell below what each unit costs to make; clearance sales of
    # goods about to expire and distressed sellers short of cash still go below it.
    variable_cost_floor: bool = True
    # Cash flow: an owner whose cash can't cover distress_days of wages and loan payments sells at
    # up to distress_max off (in proportion to how short it is), even below cost, to keep running.
    distress_enabled: bool = True
    distress_days: float = 7.0
    distress_max: float = 0.3
    # Cost prices start from a wage of start_wage_share x the average starting money.
    start_wage_share: float = 0.06
    # Clearance sales: goods about to expire sell at a discount, even below cost. A list of
    # [days before expiry, discount]: [[5, 0.8]] = 80% off in the last 5 days; gradual, e.g.
    # [[30, 0.05], [20, 0.1], [15, 0.2], [1, 0.8]]. Changeable in game (Products tab).
    clearance_enabled: bool = True
    clearance_schedule: list = field(default_factory=lambda: [[5, 0.8]])
    price_floor: float = 0.25
    price_cap: float = 4.0
    unit_markup: float = 0.05

    # Life
    death_enabled: bool = True         # hunger or thirst at 1.00 kills (and 180 days at health 1.00)
    # Unmet needs have consequences (penalties.py): slower walking, less labour, needs that make
    # others worse, illness that can kill.
    need_penalties_enabled: bool = True
    # How much each need counts when an agent decides what to see to first (Maslow: water and
    # food, then sleep, shelter, health, energy and boredom): urgency = level x priority.
    need_priority: dict = field(default_factory=lambda: {"thirst": 3.0, "hunger": 2.5, "sleep": 2.0, "shelter": 1.5,
                                                         "health": 1.3, "energy": 1.2, "boredom": 1.0})
    # Share of agents that start owning assets (industry shares, houses); the rest own nothing but
    # their labour (and their starting money and goods). 1 = everyone gets a draw. Only the start:
    # ownership then moves with the market.
    asset_owner_share: float = 0.1
    # How each industry's starting capital is split among the starting owners: industry_owners
    # owners each (equal stakes), spread so every owner gets about the same number of industries.
    # The seed then only decides *who* the owners are, not how concentrated each market is.
    # 0 = the old lottery: each industry's shares go to whichever owners drew them (from 1 owner,
    # a monopoly, to all of them), which made seeds differ wildly.
    industry_owners: int = 3
    # Starting companies hold working capital: company cash for this many days of their full wage
    # bill at the starting wage, so owners can hire before their first sales come in. 0 = none.
    working_capital_days: int = 30
    # Lucky businesses: each month every business (an agent's industry) has luck_chance_year / 12
    # chance to strike lucky (a hit product, an invention): for luck_days its output is
    # luck_multiplier times bigger from the same labour and inputs (luck_big_multiplier in
    # luck_big_share of the cases). Small owners too: a way up.
    luck_enabled: bool = True
    luck_chance_year: float = 0.03
    luck_days: int = 90
    luck_multiplier: float = 10.0
    luck_big_multiplier: float = 100.0
    luck_big_share: float = 0.1
    # Agents offer all the labour they can spare once their money and the goods they hold for
    # their needs would cover fewer than labor_offer_months of living costs. At the start, agents
    # without assets hold at most start_months_cap months of them (money and goods cut in proportion).
    labor_offer_months: float = 6.0
    start_months_cap: float = 4.0
    # Housing market (housing.py): houses are whole assets; each houses one agent (its shelter
    # need is met every day); the homeless' shelter grows at homeless_shelter_rate. Homebuilders
    # (the housing industry) turn every house_units units of housing into a new house. A house is
    # worth a year's rent / rent_yield (6% a year), the rent being rent_income_share of the median
    # income x demand; never below house_min_multiple x the price of food. A tenant who can't pay for eviction_days is evicted.
    housing_enabled: bool = True
    starting_houses: float = 0.95          # houses per agent at the start
    house_units: int = 20
    house_min_multiple: float = 100.0     # minimum house price: x the price of food
    rent_income_share: float = 0.3        # rent people can pay: share of the median income
    rent_yield: float = (1.06 ** (1 / 360)) - 1
    eviction_days: int = 30
    homeless_shelter_rate: float = 0.01
    house_relief: float = 0.02             # shelter relieved per day by living in a house
    # Autonomous production (subsistence): every agent can put the labour it has left (after its own
    # industries and any job) into making water or food on its own, at these units per unit of
    # labour: about enough to live on working at nothing else (an industry worker makes about 4).
    # Each day it makes whichever its most urgent need calls for. See labor.py.
    subsistence_enabled: bool = True
    # However weak (penalties, low efficiency), an agent short of food or water can still put this
    # share of its base labour capacity into making its own (1 = all of it: enough for thirst and
    # hunger; at 0.6 only thirst was covered and 80% of a game starved).
    survival_effort: float = 1.0
    # Autonomous production stays meagre: practice raises it at most to subsistence_skill_cap x the
    # base rate (1 = no better with practice), so fetching water and hunting only just keep an agent
    # alive. Workers compare: a unit of labour sold at the wage (after salary tax) buys
    # wage / price x relief of their most urgent need; made at home it gives rate x relief. They
    # only stay out of the job market when making it themselves is better (job_choice_enabled).
    subsistence_skill_cap: float = 1.0
    job_choice_enabled: bool = True
    subsistence_rates: dict = field(default_factory=lambda: {"water": 0.5, "food": 0.35})
    depression_enabled: bool = True    # boredom at 1.00 depresses
    depression_factor: float = 0.5     # depressed speed and sleep recovery are multiplied by this

    # Meetings
    contact_distance: float = 12       # px between centres to count as touching
    # Buyers trade with sellers up to this far away (px) without walking to them (like shops and
    # deliveries; the map is 1024 px wide). 0 = only when they touch.
    trade_radius: float = 600
    # Beyond the trade radius goods are still delivered, at a transport premium of delivery_cost
    # per 100 px beyond it (5%: a customer 400 px past the radius pays 20% more; the seller keeps it
    # for the transport). Real shops and deliveries reach everyone; remote places pay more. 0 = no
    # delivery beyond the radius (buyers walk to the seller).
    delivery_cost: float = 0.05
    # Purchasing departments: each day a business orders up to procurement_per_day inputs it is short
    # of from sellers anywhere (World.procure_inputs), apart from its owner's personal shopping.
    procurement_enabled: bool = True
    procurement_per_day: int = 4
    # (Steps are days: walking apart for weeks after every deal, or ignoring the only water
    # seller nearby for two months, let agents die of thirst next to plenty of water.)
    depart_steps: int = 2              # days two traders walk apart
    cooldown_steps: int = 7            # days a pair ignores each other after a deal
    retry_steps: int = 2               # ... and after a meeting where nothing could be traded

    # Inheritance: when on, a dead agent's money, deposits, inventory, assets and houses pass to an
    # heir (currently "nearest" living agent) instead of being liquidated/destroyed.
    inheritance_enabled: bool = False
    inheritance_rule: str = "nearest"

    # Shocks, disasters & epidemics (simulation/shocks.py): manual triggers always work via API/UI;
    # when shocks_enabled is on, random shocks also occur at shock_chance_year events per year.
    shocks_enabled: bool = False
    shock_chance_year: float = 0.5
    # Epidemics (defaults for a new outbreak; each can be set when triggering one). An infected
    # agent stays ill epidemic_duration days, its health need rising epidemic_health_impact a day;
    # each day it infects each agent within epidemic_radius with chance epidemic_contagion. Of
    # those infected, epidemic_fatality die over the illness on average (an infection fatality
    # rate: COVID-19 about 0.5-1%, the 1918 flu about 2-3%, the Black Death 30-50%). Frail agents
    # are more at risk: an agent's risk is x (1 + epidemic_frailty x (health need - 0.5)), so health
    # care (health goods, a public health service) saves lives.
    epidemic_initial_infected: int = 3
    epidemic_contagion: float = 0.05
    epidemic_fatality: float = 0.007
    epidemic_duration: int = 14
    epidemic_radius: float = 120.0
    epidemic_health_impact: float = 0.03
    epidemic_frailty: float = 1.0

    # Inflation expectations: when on, expected inflation feeds into wage demands and nominal loan
    # rates (Fisher effect). Expected inflation = credibility x the central bank's target +
    # (1 - credibility) x an adaptive estimate that closes half its gap to measured inflation every
    # expectations_half_life_days (each day by 1 - 0.5^(1 / half-life) of the gap). Real-world
    # expectations move over months, and partly stay anchored to a credible target. Wages pass on
    # wage_indexation of expected inflation (1 = full indexation, 0 = none).
    expectations_enabled: bool = False
    expectations_half_life_days: float = 180.0
    expectations_credibility: float = 0.5
    wage_indexation: float = 1.0
    # Price index (CPI): the first cpi_warmup_days are price discovery (markets finding their
    # level from the starting prices), not inflation: the index starts at 100 at the end of them.
    cpi_warmup_days: int = 30
    # A settled start: a new game first runs settle_days days (the economy before the players take
    # over: markets find their prices, stocks run down, the first plants are built), then the price
    # index starts again at 100 and inflation expectations are anchored at the target. 0 = start at
    # day 1 (prices then move 30-50% in the first months, whatever the players do).
    settle_days: int = 150
    # ... then on until the price index moved less than settle_tolerance in each of the last two months
    # (markets have found their prices), at most settle_max_days in all.
    settle_tolerance: float = 0.04
    settle_max_days: int = 300
    # Who counts as an owner (reports only): rank agents by the value of their assets, largest
    # first; the smallest group that together holds owner_cohort_share of all asset value are the
    # (big) owners, everyone else holding some assets is an SME (small business or saver).
    owner_cohort_share: float = 0.8

    # Labour law: minimum employment contract length (0 = gig economy, 360 = annual) and early
    # termination severance fee (share of remaining contracted wages). Factored into investment yield.
    min_contract_days: int = 0
    severance_rate: float = 0.0

    # Firm Entity module: when off, assets act as simplified local stores on agents; when on, each
    # business tracks Income Statement, Balance Sheet, Cash Flow Statement, and Market Cap.
    firms_enabled: bool = False
    firm_overhead_rate: float = 0.0    # optional yearly fixed overhead as share of plant value

    # ---- derived tables (layers, relief per unit, which goods relieve which need) ----
    # Cached; assigning any field clears the cache. Change dicts by assigning a new dict.

    def __post_init__(self):
        object.__setattr__(self, "_cache", None)

    def __setattr__(self, name, value):
        object.__setattr__(self, name, value)
        if name != "_cache":
            object.__setattr__(self, "_cache", None)

    def _derived(self):
        cache = getattr(self, "_cache", None)
        if cache is None:
            layers = _catalog_layers(self.inputs)
            excluded = set(self.excluded_industries)
            exists = set()
            # Shallow layers first, so an industry's inputs are already decided.
            for g in sorted(GOODS, key=lambda g: layers[g]):
                if (layers[g] <= self.industry_layers and g not in excluded
                        and all(item in exists for item in self.inputs.get(g, {}))):
                    exists.add(g)
            active = tuple(g for g in GOODS if g in exists)
            effect, need_of, goods_for = {}, {}, {}
            for g in active:
                signed = {}
                # With the housing market on, houses (housing.py) meet shelter: the housing good is
                # only what homebuilders make houses from, not something people consume.
                effects = {} if (g == "housing" and self.housing_enabled) else self.effects.get(g, {})
                for need, fit in effects.items():
                    if fit > 0:
                        signed[need] = self.relief_per_unit * fit * (1 + self.layer_bonus * (layers[g] - 1))
                        goods_for.setdefault(need, []).append(g)
                    elif fit < 0:
                        signed[need] = self.relief_per_unit * fit
                if signed:
                    effect[g] = signed
                main = main_need(effects)
                if main:
                    need_of[g] = main
            for need, goods in goods_for.items():
                goods.sort(key=lambda g: effect[g][need], reverse=True)   # most effective first
            cache = {"layers": layers, "active": active, "active_set": frozenset(active),
                     "effect": effect, "need_of": need_of, "goods_for": goods_for}
            object.__setattr__(self, "_cache", cache)
        return cache

    def layer(self, good):
        return self._derived()["layers"][good]

    @property
    def active_goods(self):
        """Goods whose industry exists in this game: layer <= industry_layers, not excluded, and
        every input of its recipe exists too."""
        return (self._cache or self._derived())["active"]

    @property
    def auto_excluded(self):
        """Industries within the game's layers, not excluded by choice, that are still left out
        because their recipe needs a good that doesn't exist in this game."""
        cache = self._cache or self._derived()
        if "auto_excluded" not in cache:
            chosen = set(self.excluded_industries)
            cache["auto_excluded"] = tuple(g for g in GOODS if cache["layers"][g] <= self.industry_layers
                                           and g not in chosen and g not in cache["active_set"])
        return cache["auto_excluded"]

    def is_active(self, good):
        return good in (self._cache or self._derived())["active_set"]

    def relief(self, good, need=None):
        """How much one unit of ``good`` lowers ``need`` (default: its main need); negative when it
        makes the need worse, 0 when it doesn't touch it."""
        cache = self._cache or self._derived()
        need = need or cache["need_of"].get(good)
        return cache["effect"].get(good, {}).get(need, 0.0)

    def effects_of(self, good):
        """{need: change per unit}: positive relieves, negative worsens (active goods only)."""
        return (self._cache or self._derived())["effect"].get(good, {})

    def need_of(self, good):
        """The need ``good`` relieves most (its main need), or None."""
        return (self._cache or self._derived())["need_of"].get(good)

    def goods_for(self, need):
        """Active goods that relieve ``need`` (as a main need or a side benefit), most effective first."""
        return (self._cache or self._derived())["goods_for"].get(need, [])

    def main_goods_for(self, need):
        """Active goods whose main need is ``need``."""
        cache = self._cache or self._derived()
        if "main_goods" not in cache:
            main = {}
            for g in cache["active"]:
                if g in cache["need_of"]:
                    main.setdefault(cache["need_of"][g], []).append(g)
            cache["main_goods"] = main
        return cache["main_goods"].get(need, ())

    @property
    def consumer_needs(self):
        """Needs some good in this game can relieve."""
        cache = self._cache or self._derived()
        if "consumer_needs" not in cache:
            cache["consumer_needs"] = tuple(n for n in NEEDS if cache["goods_for"].get(n))
        return cache["consumer_needs"]

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        """Build Rules from (possibly partial) JSON, validating every value.

        Missing keys keep their default. Raises ValueError with a readable message.
        """
        if not isinstance(data, dict):
            raise ValueError("rules must be an object")
        if "expectations_speed" in data:
            # Older scenarios gave a daily speed; it is now a half-life in days.
            import math as _m
            data = dict(data)
            speed = float(data.pop("expectations_speed"))
            if 0 < speed < 1:
                data.setdefault("expectations_half_life_days", round(_m.log(0.5) / _m.log(1 - speed), 1))
        if "balanced_budget" in data:
            # Older scenarios: "balanced budget" spent everything (repay over the limit, then
            # public works, then transfers). It is now three explicit choices.
            data = dict(data)
            on = bool(data.pop("balanced_budget"))
            for k in ("surplus_repay_debt", "surplus_public_works", "surplus_transfers"):
                data.setdefault(k, 1.0 if on and k != "surplus_repay_debt" else 0.0)
        known = {f.name for f in fields(cls)}
        unknown = set(data) - known
        if unknown:
            raise ValueError(f"unknown rule(s): {', '.join(sorted(unknown))}")
        rules = cls()
        for key, value in data.items():
            if key in SPREADS:
                names, low, high, whole, tiered = SPREADS[key]
                if names is None:
                    setattr(rules, key, distributions.normalize(value, key, low, high, whole, tiered))
                    continue
                if not isinstance(value, dict) or set(value) - set(names):
                    raise ValueError(f"{key} must map {', '.join(names)} to values")
                setattr(rules, key, {**getattr(rules, key), **{
                    n: distributions.normalize(v, f"{key}.{n}", low, high, whole, tiered) for n, v in value.items()}})
                continue
            low, high, kind = LIMITS[key]
            if kind == "recipes":
                setattr(rules, key, _recipes(value))
            elif kind == "build_cost":
                setattr(rules, key, {**rules.build_cost, **_build_costs(value)})
            elif kind == "effects":
                setattr(rules, key, _effects(value))
            elif kind == "map":
                names, low, high, whole = low
                setattr(rules, key, {**getattr(rules, key), **_number_map(value, key, names, low, high, whole)})
            elif kind == "goods":
                if not isinstance(value, list) or any(g not in GOODS for g in value):
                    raise ValueError(f"{key} must be a list of industries ({', '.join(GOODS)})")
                setattr(rules, key, sorted(set(value), key=GOODS.index))
            elif kind == "needs":
                if not isinstance(value, list) or any(n not in NEEDS for n in value):
                    raise ValueError(f"{key} must be a list of needs ({', '.join(NEEDS)})")
                setattr(rules, key, list(dict.fromkeys(value)))
            elif kind == "schedule":
                setattr(rules, key, clean_schedule(value))
            elif kind == "policies":
                from .policies import clean
                if not isinstance(value, list) or len(value) > 50:
                    raise ValueError(f"{key} must be a list of at most 50 policies")
                setattr(rules, key, [clean(p) for p in value])
            elif kind == "bool":
                if not isinstance(value, bool):
                    raise ValueError(f"{key} must be true or false")
                setattr(rules, key, value)
            elif kind == "choice":
                if value not in low:
                    raise ValueError(f"{key} must be one of {', '.join(low)}")
                setattr(rules, key, value)
            else:
                setattr(rules, key, _number(value, key, low, high, whole=kind == "int"))
        # Starting stock of goods that don't exist in this game (fewer layers, or left out)
        # becomes the same relief in the most effective good that does exist for that need.
        stock = dict(rules.inventory)
        for g, spec in rules.inventory.items():
            need = main_need(BY_ID[g]["effects"])
            if rules.is_active(g) or not need or not isinstance(spec, (int, float)) or not spec:
                continue
            best = next(iter(rules.goods_for(need)), None)
            if best and isinstance(stock.get(best), (int, float)):
                fit = BY_ID[g]["effects"][need]
                default_relief = rules.relief_per_unit * fit * (1 + rules.layer_bonus * (_DEFAULT_LAYERS[g] - 1))
                stock[best] += round(spec * default_relief / rules.relief(best, need))
            stock[g] = 0
        rules.inventory = stock
        if rules.max_stock_months > 0:
            # Nobody starts with more than max_stock_months of what an average agent uses of each
            # good (needs + industry inputs), so stocks run down and production matters early.
            use = daily_use(rules)
            days = rules.max_stock_months * rules.month_steps
            rules.inventory = {g: (min(spec, math.ceil(use.get(g, 0.0) * days))
                                   if isinstance(spec, (int, float)) else spec)
                               for g, spec in rules.inventory.items()}
        if "assets" not in data:
            # No starting industries given: size them for this game (its layers, recipes, rates).
            sized = demand_sized_shares(rules)
            rules.assets = {g: {**spec, "average": sized[g]} if isinstance(spec, dict) and spec.get("dist") == "tiered"
                            else spec for g, spec in rules.assets.items()}
        layers = _catalog_layers(rules.inputs)   # raises on loops
        deepest = max(layers.values())
        if deepest > MAX_LAYERS:
            raise ValueError(f"recipes are {deepest} layers deep; at most {MAX_LAYERS} are allowed")
        if rules.target_level >= rules.seek_threshold:
            raise ValueError("target_level must be below seek_threshold")
        if rules.purchase_min > rules.purchase_max:
            raise ValueError("purchase_min can't be larger than purchase_max")
        rules.module_notes = apply_module_dependencies(rules)
        return rules


# Modules: the parts of the economy a game can switch on or off. Each is a boolean rule;
# a module only works when the modules it needs are on too (switching one off switches off
# what depends on it, and the setup screen says so).
#   key: (rule, label, needs, what it does)
MODULES = {
    "commerce": ("commerce_enabled", "Commerce", (),
                 "Agents trade goods with each other (money or barter). Off: they live on what they own and make."),
    "industries": ("industries_enabled", "Industries & labour", (),
                   "Asset shares make goods with labour, bought in the labour market. Off: no production, no jobs."),
    "selling": ("selling_enabled", "Selling surplus", ("commerce",),
                "Agents keep a stock band and go out to sell what is above it."),
    "pricing": ("demand_pricing_enabled", "Supply & demand pricing", ("commerce",),
                "Market power marks prices up: the fewer the producers, the higher the markup (Cournot). Off: no markup."),
    "stockpiling": ("stockpiling_enabled", "Stockpiling", ("commerce",),
                    "Agents hoard goods that are becoming scarce."),
    "investing": ("investing_enabled", "Investing", ("industries",),
                  "Agents buy and sell asset shares with spare money."),
    "building": ("building_enabled", "Building new capacity", ("industries", "investing"),
                 "Investors and companies build new asset shares from capital goods."),
    "banking": ("banking_enabled", "Commercial banks", ("industries", "commerce"),
                "Banks take deposits and lend (banking is an industry)."),
    "consumer_credit": ("consumer_credit", "Consumer credit", ("banking",),
                        "Agents may borrow for what they need now."),
    "government": ("government_enabled", "Government & central bank", (),
                   "Taxes, public spending and bonds; the central bank's policy rate and the Basel capital rule for banks."),
    "expiry": ("expiry_enabled", "Expiry", (), "Goods go off after their shelf life."),
    "death": ("death_enabled", "Death", (), "Hunger or thirst at 1.00 kills (and six months too ill to work)."),
    "penalties": ("need_penalties_enabled", "Unmet needs hurt", (),
                  "Thirst slows walking; hunger, tiredness, illness and cold cut labour; no shelter makes illness worse."),
    "housing": ("housing_enabled", "Housing market", ("commerce",),
                "Houses are whole assets: owned, rented or empty; homebuilders add houses; the homeless suffer."),
    "personality": ("personality_enabled", "Personality", (),
                    "Traits per agent: frugal-lavish (spending and enjoyment), risk appetite, payout ratio."),
    "specialization": ("specialization_enabled", "Specialization", (),
                       "Working in an industry makes a worker up to twice as productive there, and worse at fending for itself."),
    "subsistence": ("subsistence_enabled", "Subsistence", (),
                    "Labour nobody hired (and the effort of anyone short of food or water) makes a little water or food at home: just enough to survive."),
    "depression": ("depression_enabled", "Depression", (), "Boredom at 1.00 depresses (slower, less efficient)."),
    "inheritance": ("inheritance_enabled", "Inheritance", ("death",),
                    "A dead agent's money, goods, shares and houses pass to its heir (nearest living agent) instead of vanishing."),
    "shocks": ("shocks_enabled", "Shocks, disasters & epidemics", (),
               "Random resource shortages, housing disasters and contagious epidemics (manual triggers always available)."),
    "expectations": ("expectations_enabled", "Inflation expectations", (),
                     "Expected inflation (anchored to the target by credibility, otherwise following past inflation) feeds into wages and the real interest rate."),
    "firms": ("firms_enabled", "Firm entities & financials", ("industries",),
              "Tracks each business as a corporate entity with Income Statement, Balance Sheet, Cash Flow and Market Cap (off = simplified local stores)."),
}


def apply_module_dependencies(rules):
    """Switch off modules whose required modules are off. Returns notes saying what was switched
    off and why (for the setup screen)."""
    notes = []
    changed = True
    while changed:
        changed = False
        for key, (rule, label, needs, _) in MODULES.items():
            if not getattr(rules, rule):
                continue
            missing = [MODULES[n][1] for n in needs if not getattr(rules, MODULES[n][0])]
            if missing:
                setattr(rules, rule, False)
                notes.append(f"{label} is off because it needs {' and '.join(missing)}.")
                changed = True
    return notes


# Per-agent values ("spreads"): key -> (sub-keys or None, low, high, whole number, tiered allowed).
# Only amounts that can be shared out between agents (inventory, money) may be tiered.
SPREADS = {
    "inventory": (GOODS, 0, 1e9, True, True),
    "assets": (GOODS, 0, 1e9, False, True),   # shares of assets: fractions allowed
    "money": (None, 0, 1e12, False, True),
    "movement": (None, 1, 200, True, False),
    "start_needs": (None, 0, 1, False, False),
    "labor_capacity": (None, 0, 1e6, False, False),
    "rates": (NEEDS, 0, 1, False, False),
    "sleep_recovery": (None, 0, 1, False, False),
    "payout_ratio": (None, 0, 1, False, False),
    "risk_appetite": (None, 0, 1, False, False),
    "lavishness": (None, 0, 1, False, False),
}


# Other rules: key -> (low, high, kind). For "map": ((names, low, high, whole), None, "map").
LIMITS = {
    "agents": (1, 5000, "int"),
    "relief_per_unit": (0.001, 1, "float"),
    "seek_threshold": (0, 1, "float"),
    "target_level": (0, 1, "float"),
    "stockpiling_enabled": (None, None, "bool"),
    "scarcity_window": (10, 500, "int"),
    "scarcity_trigger": (0.01, 0.9, "float"),
    "stockpile_steps": (0, 5000, "int"),
    "stockpile_budget": (0, 1, "float"),
    "demand_pricing_enabled": (None, None, "bool"),
    "price_elasticity": ((PRICED, 0, 3, False), None, "map"),
    "markup_rule": (("cournot", "headcount"), None, "choice"),
    "market_elasticity": (1.01, 100, "float"),
    "required_return_premium": (0, 1, "float"),
    "cost_of_capital_half_life_days": (0, 100000, "float"),
    "concentration_weight": ((PRICED, 0, 10, False), None, "map"),
    "buyer_power_weight": ((PRICED, 0, 10, False), None, "map"),
    "money_velocity": (0, 1000, "float"),
    "price_level_speed": (0.001, 1, "float"),
    "price_adjust_speed": (0.01, 1, "float"),
    "price_stickiness": (0, 0.99, "float"),
    "stock_target_days": (0.1, 10000, "float"),
    "stock_min_flow_share": (0, 10, "float"),
    "stock_adjust_speed": (0, 1, "float"),
    "stock_elasticity": (0, 10, "float"),
    "stock_factor_min": (0.01, 1, "float"),
    "stock_factor_max": (1, 100, "float"),
    "price_factor_cap": (1, 1000, "float"),
    "variable_cost_floor": (None, None, "bool"),
    "distress_enabled": (None, None, "bool"),
    "distress_days": (0, 10000, "float"),
    "distress_max": (0, 1, "float"),
    "start_wage_share": (0, 10, "float"),
    "clearance_enabled": (None, None, "bool"),
    "clearance_schedule": (None, None, "schedule"),
    "price_floor": (0.01, 1, "float"),
    "price_cap": (1, 100, "float"),
    "unit_markup": (0, 1, "float"),
    "investing_enabled": (None, None, "bool"),
    "asset_labor": ((GOODS, 0, 1e6, False), None, "map"),
    "productivity": ((GOODS, 0, 1e6, False), None, "map"),
    "asset_return": ((GOODS, 0.0001, 10, False), None, "map"),
    "productivity_growth": ((GOODS, -0.99, 100, False), None, "map"),
    "depreciation": ((GOODS, 0, 1, False), None, "map"),
    "labor_saving": ((GOODS, -1, 0.99, False), None, "map"),
    "labor_share": (0, 1, "float"),
    "wage_adjust_speed": (0, 1, "float"),
    "wage_down_speed": (0, 1, "float"),
    "wage_speed_max": (0, 10, "float"),
    "wage_rule": (("phillips", "accelerating"), None, "choice"),
    "job_matching_enabled": (None, None, "bool"),
    "job_separation_month": (0, 1, "float"),
    "job_finding_month": (0.01, 5, "float"),
    "layoff_days": (1, 3600, "int"),
    "job_finding_max_month": (0.01, 1, "float"),
    "phillips_slope": (0, 5, "float"),
    "wage_down_rigidity": (0, 1, "float"),
    "wage_growth_cap": (0, 10, "float"),
    "efficiency_onset": (0, 0.99, "float"),
    "free_leisure_relief": (0, 1, "float"),
    "depression_days": (0, 3600, "int"),
    "health_recovery": (0, 1, "float"),
    "surplus_reserve_days": (0, 3600, "float"),
    "interest_saving_elasticity": (0, 50, "float"),
    "bond_cash_buffer_days": (0, 3600, "float"),
    "bond_issue_mode": (("cover_spending", "cash_buffer", "fixed"), None, "choice"),
    "bond_issue_month": (0, 1e12, "float"),
    "money_financing": (None, None, "bool"),
    "specialization_enabled": (None, None, "bool"),
    "skill_max": (1, 1000, "float"),
    "skill_scale": (0.01, 1e6, "float"),
    "auto_skill_floor": (0, 1, "float"),
    "money_weight": (0, 1, "float"),
    "comfort_steps": (0, 100000, "int"),
    "participation_floor": (0, 1, "float"),
    "bargaining_spread": (0, 2, "float"),
    "efficiency_weights": ((NEEDS, 0, 5, False), None, "map"),
    "depression_penalty": (0, 1, "float"),
    "leisure_income_share": (0, 1, "float"),
    "min_efficiency": (0, 1, "float"),
    "productivity_growth_steps": (1, 100000, "int"),
    "min_investment": (0.01, 1e9, "float"),
    "liquidity_units": (0, 1e6, "float"),
    "capital_cash_ratio": (0, 100, "float"),
    "selling_enabled": (None, None, "bool"),
    "stock_steps": (1, 1e6, "int"),
    "restock_below": (0, 1, "float"),
    "inputs": (None, None, "recipes"),
    "input_buffer_steps": (1, 10000, "int"),
    "industry_layers": (1, MAX_LAYERS, "int"),
    "banking_enabled": (None, None, "bool"),
    "starting_banks": (0, 1000, "int"),
    "starting_bank_shares": (0.05, 1000, "float"),
    "bank_min_capital": (0, 1e12, "float"),
    "capital_ratio": (0, 1, "float"),
    "government_enabled": (None, None, "bool"),
    "bank_liquidity": (0, 1, "float"),
    "reserve_rate": (0, 1, "float"),
    "lender_of_last_resort": (None, None, "bool"),
    "llr_penalty": (0, 1, "float"),
    "tax_production": (0, 1, "float"),
    "tax_wage": (0, 1, "float"),
    "tax_profit": (0, 1, "float"),
    "benefit_rate": (0, 10, "float"),
    "surplus_repay_debt": (0, 1, "float"),
    "surplus_public_works": (0, 1, "float"),
    "public_works_output": (("services", "infrastructure", "nothing"), None, "choice"),
    "infrastructure_elasticity": (0, 1, "float"),
    "infrastructure_scale": (0.01, 1e6, "float"),
    "infrastructure_depreciation": (0, 1, "float"),
    "gov_wage_subsidy": (0, 0.9, "float"),
    "gov_investment_credit": (0, 0.9, "float"),
    "gov_income_floor_days": (0, 360, "float"),
    "surplus_transfers": (0, 1, "float"),
    "commerce_enabled": (None, None, "bool"),
    "industries_enabled": (None, None, "bool"),
    "reserve_ratio": (0, 1, "float"),
    "deposit_rate": (0, 1, "float"),
    "bank_rate_competition": (None, None, "bool"),
    "loan_spread": (0, 1, "float"),
    "loan_steps": (1, 100000, "int"),
    "mortgage_years": (0, 100, "float"),
    "mortgage_dti": (0, 1, "float"),
    "mortgage_ltv": (0, 1, "float"),
    "mortgage_premium": (0, 0.01, "float"),
    "mortgage_default_days": (1, 3600, "int"),
    "max_loan_to_value": (0, 10, "float"),
    "loan_per_service": (0.01, 1e9, "float"),
    "default_steps": (1, 100000, "int"),
    "deposit_share": (0, 1, "float"),
    "budget_steps": (0, 100000, "int"),
    "consumer_credit": (None, None, "bool"),
    "month_steps": (1, 100000, "int"),
    "max_stock_months": (0, 1200, "float"),
    "loan_income_share": (0, 100, "float"),
    "excluded_industries": (None, None, "goods"),
    "building_enabled": (None, None, "bool"),
    "build_cost": (None, None, "build_cost"),
    "build_min_q": (0, 100, "float"),
    "investment_adjustment": (0, 1000, "float"),
    "investment_max_year": (0, 10, "float"),
    "project_steps": (1, 100000, "int"),
    "layer_bonus": (0, 10, "float"),
    "effects": (None, None, "effects"),
    "expiry_enabled": (None, None, "bool"),
    "shelf_life": ((GOODS, 0, 1e6, True), None, "map"),
    "input_reorder": (0, 1, "float"),
    "cost_floor": (None, None, "bool"),
    "max_output_stock": (0, 1e9, "int"),
    "output_buffer_steps": (0, 100000, "int"),
    "produce_to_demand": (None, None, "bool"),
    "perishables_to_demand": (None, None, "bool"),
    "profit_check": (None, None, "bool"),
    "labor_priority": (("value", "even"), None, "choice"),
    "gov_min_rate": (0, 10, "float"),
    "taylor_enabled": (None, None, "bool"),
    "inflation_target": (-0.5, 1, "float"),
    "approval_inflation_half": (0.001, 10, "float"),
    "neutral_rate": (-0.5, 1, "float"),
    "taylor_unemployment": (0, 1, "float"),
    "taylor_inflation_measure": (("core", "headline"), None, "choice"),
    "taylor_unemployment_measure": (("people", "labour"), None, "choice"),
    "gov_labor_purchase": (0, 1e6, "float"),
    "gov_bonds_enabled": (None, None, "bool"),
    "pay_period": (("daily", "weekly", "monthly"), None, "choice"),
    "gov_debt_limit": (0, 10, "float"),
    "gov_bond_spread": (0, 0.01, "float"),
    "gov_bond_days": (1, 3600, "int"),
    "gov_bond_risk_max": (0, 10, "float"),
    "gov_min_wage": (0, 1e9, "float"),
    "gov_policies": (None, None, "policies"),
    "cost_floor_margin": (0, 10, "float"),
    "purchase_min": (1, 10, "float"),
    "purchase_max": (1, 10, "float"),
    "price_mode": (PRICE_MODES, None, "choice"),
    "fixed_prices": ((PRICED, 0, 1e9, False), None, "map"),
    "death_enabled": (None, None, "bool"),
    "need_penalties_enabled": (None, None, "bool"),
    "need_priority": ((NEEDS, 0.1, 10, False), None, "map"),
    "subsistence_enabled": (None, None, "bool"),
    "personality_enabled": (None, None, "bool"),
    "leisure_rate": (0, 1, "float"),
    "leisure_needs": (None, None, "needs"),
    "adaptation_needs": (None, None, "needs"),
    "adaptation_strength": (0, 100, "float"),
    "savings_to_bonds": (None, None, "bool"),
    "survival_effort": (0, 1, "float"),
    "subsistence_skill_cap": (0, 10, "float"),
    "job_choice_enabled": (None, None, "bool"),
    "asset_owner_share": (0.001, 1, "float"),
    "industry_owners": (0, 10000, "int"),
    "working_capital_days": (0, 3600, "int"),
    "luck_enabled": (None, None, "bool"),
    "luck_chance_year": (0, 1, "float"),
    "luck_days": (1, 3600, "int"),
    "luck_multiplier": (1, 1000, "float"),
    "luck_big_multiplier": (1, 10000, "float"),
    "luck_big_share": (0, 1, "float"),
    "labor_offer_months": (0, 1000, "float"),
    "start_months_cap": (0, 1000, "float"),
    "housing_enabled": (None, None, "bool"),
    "starting_houses": (0, 5, "float"),
    "house_units": (1, 10000, "int"),
    "house_min_multiple": (0, 1e6, "float"),
    "rent_income_share": (0, 1, "float"),
    "rent_yield": (0, 0.01, "float"),
    "eviction_days": (1, 3600, "int"),
    "homeless_shelter_rate": (0, 1, "float"),
    "house_relief": (0, 1, "float"),
    "subsistence_rates": ((GOODS, 0, 10, False), None, "map"),
    "depression_enabled": (None, None, "bool"),
    "depression_factor": (0, 1, "float"),
    "contact_distance": (1, 200, "float"),
    "trade_radius": (0, 5000, "float"),
    "delivery_cost": (0, 10, "float"),
    "procurement_enabled": (None, None, "bool"),
    "procurement_per_day": (1, 100, "int"),
    "depart_steps": (0, 1000, "int"),
    "cooldown_steps": (0, 10000, "int"),
    "retry_steps": (0, 10000, "int"),
    "inheritance_enabled": (None, None, "bool"),
    "inheritance_rule": (("nearest",), None, "choice"),
    "shocks_enabled": (None, None, "bool"),
    "shock_chance_year": (0, 50, "float"),
    "epidemic_initial_infected": (1, 5000, "int"),
    "epidemic_contagion": (0, 1, "float"),
    "epidemic_fatality": (0, 1, "float"),
    "epidemic_duration": (1, 3600, "int"),
    "epidemic_radius": (1, 5000, "float"),
    "epidemic_health_impact": (0, 1, "float"),
    "epidemic_frailty": (0, 10, "float"),
    "expectations_enabled": (None, None, "bool"),
    "expectations_half_life_days": (1, 3600, "float"),
    "expectations_credibility": (0, 1, "float"),
    "wage_indexation": (0, 2, "float"),
    "cpi_warmup_days": (0, 360, "int"),
    "settle_days": (0, 3600, "int"),
    "idle_scrap_rate": (0, 1, "float"),
    "normal_utilisation": (0.05, 1, "float"),
    "settle_tolerance": (0.001, 1, "float"),
    "settle_max_days": (0, 3600, "int"),
    "owner_cohort_share": (0.01, 1, "float"),
    "taylor_smoothing": (0, 0.99, "float"),
    "taylor_max_rate": (0, 2, "float"),
    "min_contract_days": (0, 3600, "int"),
    "severance_rate": (0, 2, "float"),
    "firms_enabled": (None, None, "bool"),
    "firm_overhead_rate": (0, 1, "float"),
}


def _number(value, name, low, high, whole=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} must be a number")
    if not low <= value <= high:
        raise ValueError(f"{name} must be between {low:g} and {high:g}")
    if whole:
        if value != int(value):
            raise ValueError(f"{name} must be a whole number")
        return int(value)
    return float(value)


def _recipes(value):
    """Validate {good: {input good: units per unit of output}}. Replaces the whole table, so
    sending {} makes every industry primary. A good can't be its own input."""
    if not isinstance(value, dict) or set(value) - set(GOODS):
        raise ValueError(f"inputs must map goods ({', '.join(GOODS)}) to their inputs")
    recipes = {}
    for good, recipe in value.items():
        if isinstance(recipe, dict) and good in recipe:
            raise ValueError(f"inputs.{good}: {good} can't be an input of itself")
        allowed = [g for g in GOODS if g != good]
        parsed = {k: v for k, v in _number_map(recipe, f"inputs.{good}", allowed, 0, 1e6, False).items() if v > 0}
        if parsed:
            recipes[good] = parsed
    return recipes


# Default industries get this many times the capacity an average agent's needs take.
SIZING_HEADROOM = 2.0
MIN_DEFAULT_SHARES = 0.02
CAPITAL_DEFAULT_SHARES = 0.1
# Inputs that also relieve a need get this many times the capacity their industries' use takes.
INPUT_LEAKAGE = 2.0   # capital industries: no consumers, but new capacity is built from them


def clean_schedule(value):
    """A validated clearance schedule: [[days before expiry, discount 0-1], ...] (at most 20 steps)."""
    if not isinstance(value, list) or len(value) > 20:
        raise ValueError("clearance_schedule must be a list of at most 20 [days, discount] steps")
    out = []
    for step in value:
        if (not isinstance(step, (list, tuple)) or len(step) != 2
                or any(isinstance(x, bool) or not isinstance(x, (int, float)) for x in step)
                or not 0 <= step[0] <= 10000 or not 0 <= step[1] <= 1):
            raise ValueError("each clearance step is [days before expiry (0-10000), discount (0-1)]")
        out.append([int(step[0]), float(step[1])])
    return sorted(out, key=lambda s: -s[0])


def _default_policies():
    from .policies import DEFAULTS
    return DEFAULTS


def daily_use(rules, leak=1.0, extra=None):
    """Units per agent per day of each good in this game: what needs call for (each need split
    over its goods by the catalog's plan), plus ``extra`` ({good: units}, e.g. capital goods that
    replace worn plant), plus the inputs all those goods take, down the layers.
    ``leak``: extra weight on inputs people can also consume (see INPUT_LEAKAGE)."""
    active = rules.active_goods
    units = {g: (extra or {}).get(g, 0.0) for g in active}
    for need in rules.consumer_needs:
        goods = rules.goods_for(need)
        plan = {g: BY_ID[g]["plan"] for g in goods if BY_ID[g]["plan"] > 0 and rules.need_of(g) == need}
        if not plan:
            plan = {g: 1.0 for g in goods}
        total = sum(plan.values())
        rate = distributions.mean(rules.rates[need])
        for g, p in plan.items():
            units[g] += rate * p / total / rules.relief(g, need)
    for g in sorted(active, key=rules.layer, reverse=True):   # deepest first: inputs flow down
        for item, per_unit in rules.inputs.get(g, {}).items():
            if item in units:
                units[item] += units[g] * per_unit * (leak if rules.need_of(item) else 1.0)
    return units


def demand_sized_shares(rules):
    """Asset shares per agent for each industry in this game, sized to what agents consume.

    Each need's growth (average of its spread) is split over the goods that exist in this game
    by the catalog's plan (renormalised); a need whose planned goods are all missing (e.g. a game
    with fewer layers) is split evenly over the goods that can still relieve it. The inputs those
    goods take are added down the layers, and every industry gets SIZING_HEADROOM times the
    capacity that takes (at least MIN_DEFAULT_SHARES). Inactive industries get 0."""
    # An input people can also consume (grain, livestock, water) gets eaten directly too, which
    # would starve the industries made from it: it gets INPUT_LEAKAGE x the capacity they use.
    # Plant wears out, so the capital goods that replace it (build_cost x depreciation of every
    # industry's shares) are demand too, with the inputs they take; the industries this sizes need
    # replacing in turn, so it is worked out a few times (it settles fast: capital industries are small).
    year = 12 * rules.month_steps
    replacement = {}
    for _ in range(4):
        units = daily_use(rules, INPUT_LEAKAGE, replacement)
        shares = {}
        for g in GOODS:
            per_share = rules.asset_labor[g] * rules.productivity[g]
            if g not in units or per_share <= 0 or g in OWN_USE_GOODS:
                shares[g] = 0.0   # (banks come from starting_banks instead)
            else:
                least = CAPITAL_DEFAULT_SHARES if g in CAPITAL_GOODS else MIN_DEFAULT_SHARES
                shares[g] = round(max(least, units[g] * SIZING_HEADROOM / per_share), 2)
        replacement = {}
        for g, held in shares.items():
            for k, per in rules.build_cost.get(g, {}).items():
                if rules.is_active(k):
                    replacement[k] = replacement.get(k, 0.0) + held * rules.depreciation.get(g, 0.0) / year * per
    return shares


def _build_costs(value):
    """Validate {good: {capital good: units per share}}. Goods sent replace their own cost."""
    if not isinstance(value, dict) or set(value) - set(GOODS):
        raise ValueError("build_cost must map goods to {capital good: units per share}")
    return {good: {k: v for k, v in _number_map(cost, f"build_cost.{good}", GOODS, 0, 1e6, False).items() if v > 0}
            for good, cost in value.items()}


def _effects(value):
    """Validate {good: {need: fit}} with fit in [-1, 1]; replaces the whole table. Zero fits are
    dropped. Sleep can only be harmed (fit <= 0): it is recovered by resting."""
    if not isinstance(value, dict) or set(value) - set(GOODS):
        raise ValueError(f"effects must map goods to {{need: fit}}")
    out = {}
    for good, spec in value.items():
        if spec in (None, {}):
            continue
        if not isinstance(spec, dict) or set(spec) - set(NEEDS):
            raise ValueError(f"effects.{good} must map needs ({', '.join(NEEDS)}) to a fit between -1 and 1")
        parsed = {}
        for need, fit in spec.items():
            if fit is None or fit == "":
                continue
            fit = _number(fit, f"effects.{good}.{need}", -1, 1)
            if need == "sleep" and fit > 0:
                raise ValueError(f"effects.{good}.sleep can only be negative: sleep is recovered by resting")
            if fit:
                parsed[need] = fit
        if parsed:
            out[good] = parsed
    return out


def is_primary(good, rules):
    return not rules.inputs.get(good)


def _number_map(values, name, names, low, high, whole):
    if not isinstance(values, dict) or set(values) - set(names):
        raise ValueError(f"{name} must map {', '.join(names)} to numbers")
    return {k: _number(v, f"{name}.{k}", low, high, whole) for k, v in values.items()}


DEFAULT_RULES = Rules()
