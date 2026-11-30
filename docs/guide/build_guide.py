"""Build the EconSim guide (docs/EconSim_Guide.pdf): how the economy works, its rules, modules and calculations.

    python docs/guide/build_guide.py

Defaults, the industry catalogue, the modules and the model-health targets are read from the code, so the
guide stays true to the simulation when it is rebuilt. The worked examples quote a settled default game
(200 people, seed 11) on the day players take over; rebuild them with docs/guide/worked_example.py.
"""
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)

from reportlab.graphics.shapes import Drawing, Line, Polygon, Rect, String
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)
from reportlab.platypus.tableofcontents import TableOfContents

from simulation import distributions
from simulation.catalog import BY_ID, CATALOG
from simulation.health import TARGETS
from simulation.penalties import HEALTH_DEATH_DAYS
from simulation.policies import SERVICE_EFFICIENCY
from simulation.rules import CAPITAL_INTENSITY, LABOUR_INTENSITY, MODULES, Rules

OUT = os.path.join(ROOT, "docs", "EconSim_Guide.pdf")

# ---------- fonts and styles ----------
F = "/usr/share/fonts/truetype"
pdfmetrics.registerFont(TTFont("Body", f"{F}/dejavu/DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("Body-Bold", f"{F}/dejavu/DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("Body-Italic", f"{F}/liberation/LiberationSans-Italic.ttf"))
pdfmetrics.registerFont(TTFont("Serif", f"{F}/dejavu/DejaVuSerif.ttf"))
pdfmetrics.registerFont(TTFont("Serif-Bold", f"{F}/dejavu/DejaVuSerif-Bold.ttf"))
registerFontFamily("Body", normal="Body", bold="Body-Bold", italic="Body-Italic", boldItalic="Body-Bold")
registerFontFamily("Serif", normal="Serif", bold="Serif-Bold", italic="Serif", boldItalic="Serif-Bold")

RED = colors.HexColor("#c82502")
INK = colors.HexColor("#1b1b1b")
MUTED = colors.HexColor("#5a6472")
SOFT = colors.HexColor("#f6f3ee")
RULE = colors.HexColor("#d9d4cb")
GREEN = colors.HexColor("#2e7d4f")
BLUE = colors.HexColor("#2f5d8a")

S = {
    "title": ParagraphStyle("title", fontName="Serif-Bold", fontSize=34, leading=40, textColor=INK),
    "subtitle": ParagraphStyle("subtitle", fontName="Serif", fontSize=15, leading=21, textColor=MUTED),
    "kicker": ParagraphStyle("kicker", fontName="Body-Bold", fontSize=9, leading=12, textColor=RED),
    "toctitle": ParagraphStyle("toctitle", fontName="Serif-Bold", fontSize=22, leading=27, textColor=INK, spaceAfter=10),
    "h1": ParagraphStyle("h1", fontName="Serif-Bold", fontSize=22, leading=27, textColor=INK, spaceBefore=4, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="Serif-Bold", fontSize=14, leading=18, textColor=INK, spaceBefore=12, spaceAfter=5),
    "h3": ParagraphStyle("h3", fontName="Body-Bold", fontSize=10.5, leading=14, textColor=RED, spaceBefore=8, spaceAfter=3),
    "body": ParagraphStyle("body", fontName="Body", fontSize=9.6, leading=14.2, textColor=INK, spaceAfter=6),
    "lead": ParagraphStyle("lead", fontName="Serif", fontSize=11.5, leading=17, textColor=INK, spaceAfter=8),
    "small": ParagraphStyle("small", fontName="Body", fontSize=8, leading=11, textColor=MUTED, spaceAfter=4),
    "cell": ParagraphStyle("cell", fontName="Body", fontSize=8.1, leading=10.6, textColor=INK),
    "cellb": ParagraphStyle("cellb", fontName="Body-Bold", fontSize=8.1, leading=10.6, textColor=INK),
    "tiny": ParagraphStyle("tiny", fontName="Body", fontSize=7.2, leading=9.2, textColor=INK),
    "tinyb": ParagraphStyle("tinyb", fontName="Body-Bold", fontSize=7.2, leading=9.2, textColor=INK),
    "head": ParagraphStyle("head", fontName="Body-Bold", fontSize=8.1, leading=10.6, textColor=colors.white),
    "formula": ParagraphStyle("formula", fontName="Body", fontSize=9.8, leading=15, textColor=INK),
    "box": ParagraphStyle("box", fontName="Body", fontSize=9, leading=13, textColor=INK),
    "bullet": ParagraphStyle("bullet", fontName="Body", fontSize=9.6, leading=14, textColor=INK, leftIndent=12,
                             bulletIndent=2, spaceAfter=2),
    "toc1": ParagraphStyle("toc1", fontName="Serif-Bold", fontSize=11, leading=17),
    "toc2": ParagraphStyle("toc2", fontName="Body", fontSize=9, leading=13, leftIndent=14, textColor=MUTED),
}

story = []
R = Rules()
YEAR = 12 * R.month_steps


def yearly(daily):
    return (1 + daily) ** YEAR - 1


def pct(v, d=0):
    return f"{v * 100:.{d}f}%"


def label(g):
    return BY_ID[g]["label"]


class Doc(SimpleDocTemplate):
    def afterFlowable(self, f):
        if isinstance(f, Paragraph) and f.style.name in ("h1", "h2"):
            level = 0 if f.style.name == "h1" else 1
            text = f.getPlainText()
            key = f"h{id(f)}"
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(text, key, level=level, closed=level > 0)
            self.notify("TOCEntry", (level, text, self.page, key))


def P(text, style="body"):
    story.append(Paragraph(text, S[style]))


def H1(text, kicker=None):
    story.append(PageBreak())
    if kicker:
        story.append(Paragraph(kicker.upper(), S["kicker"]))
    story.append(Paragraph(text, S["h1"]))
    story.append(Table([[""]], colWidths=[170 * mm], rowHeights=[2],
                       style=[("LINEABOVE", (0, 0), (-1, 0), 1.2, INK)]))
    story.append(Spacer(1, 6))


def H2(text):
    story.append(Paragraph(text, S["h2"]))


def H3(text):
    story.append(Paragraph(text, S["h3"]))


def bullets(items):
    for it in items:
        story.append(Paragraph(it, S["bullet"], bulletText="•"))
    story.append(Spacer(1, 4))


def formula(*lines, note=None):
    rows = [[Paragraph(l, S["formula"])] for l in lines]
    if note:
        rows.append([Paragraph(note, S["small"])])
    t = Table(rows, colWidths=[170 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), SOFT), ("LINEBEFORE", (0, 0), (0, -1), 3, RED),
                           ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story.append(KeepTogether([t, Spacer(1, 7)]))


def callout(title, text, color=BLUE):
    t = Table([[Paragraph(f"<b>{title}</b>", ParagraphStyle("ct", parent=S["box"], textColor=color))],
               [Paragraph(text, S["box"])]], colWidths=[170 * mm])
    t.setStyle(TableStyle([("BOX", (0, 0), (-1, -1), 0.8, color), ("LEFTPADDING", (0, 0), (-1, -1), 9),
                           ("RIGHTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (0, 0), 6),
                           ("BOTTOMPADDING", (0, -1), (-1, -1), 7)]))
    story.append(KeepTogether([t, Spacer(1, 8)]))


def example(text):
    callout("Worked example", text, GREEN)


def why(text):
    callout("Why it works this way", text, BLUE)


def basics(title, text):
    callout(f"The fundamentals: {title}", text, RED)


def table(header, rows, widths, bold_first=False, small=False):
    cs, cb = (S["tiny"], S["tinyb"]) if small else (S["cell"], S["cellb"])
    hs = ParagraphStyle("hs", parent=S["head"], fontSize=7.2, leading=9.2) if small else S["head"]
    data = [[Paragraph(h, hs) for h in header]]
    for r in rows:
        data.append([Paragraph(str(c), cb if (bold_first and i == 0) else cs) for i, c in enumerate(r)])
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), INK), ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, SOFT]),
        ("LINEBELOW", (0, 0), (-1, -1), 0.3, RULE), ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story.append(t)
    story.append(Spacer(1, 8))


def caption(text):
    story.append(Paragraph(text, S["small"]))


# ---------- diagrams ----------

def box(d, x, y, w, h, title, sub=None):
    d.add(Rect(x, y, w, h, fillColor=SOFT, strokeColor=INK, strokeWidth=0.8))
    d.add(String(x + w / 2, y + h / 2 + (3 if sub else -3), title, fontName="Body-Bold", fontSize=9,
                 textAnchor="middle", fillColor=INK))
    if sub:
        d.add(String(x + w / 2, y + h / 2 - 9, sub, fontName="Body", fontSize=7, textAnchor="middle", fillColor=MUTED))


def head(d, x1, y1, x2, y2, color):
    a = math.atan2(y2 - y1, x2 - x1)
    s = 5.5
    d.add(Polygon([x2, y2, x2 - s * math.cos(a - 0.4), y2 - s * math.sin(a - 0.4),
                   x2 - s * math.cos(a + 0.4), y2 - s * math.sin(a + 0.4)], fillColor=color, strokeColor=color))


def path(d, points, color, text=None, at=None, anchor="middle"):
    """A polyline with an arrowhead at its end, and a label at ``at`` (x, y)."""
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        d.add(Line(x1, y1, x2, y2, strokeColor=color, strokeWidth=1.1))
    head(d, *points[-2], *points[-1], color)
    if text:
        d.add(String(at[0], at[1], text, fontName="Body", fontSize=7.2, textAnchor=anchor, fillColor=color))


def circular_flow():
    d = Drawing(480, 300)
    box(d, 0, 140, 125, 56, "Households", "200 people with needs")
    box(d, 355, 140, 125, 56, "Firms", "37 industries")
    box(d, 177, 248, 126, 44, "Banks", "deposits and loans")
    box(d, 177, 10, 126, 44, "Government", "taxes, spending, bonds")
    box(d, 380, 10, 100, 44, "Central bank", "policy rate")
    # Households <-> firms: four parallel flows.
    path(d, [(125, 188), (355, 188)], BLUE, "labour", (240, 191))
    path(d, [(355, 176), (125, 176)], GREEN, "wages, profits and dividends", (240, 179))
    path(d, [(125, 160), (355, 160)], BLUE, "spending on goods and services", (240, 163))
    path(d, [(355, 148), (125, 148)], GREEN, "goods and services", (240, 151))
    # Banks.
    path(d, [(40, 196), (40, 270), (177, 270)], MUTED, "savings deposited", (45, 274), "start")
    path(d, [(303, 270), (440, 270), (440, 196)], MUTED, "loans to build and to buy", (435, 274), "end")
    # Government.
    path(d, [(85, 140), (85, 40), (177, 40)], RED, "taxes", (90, 92), "start")
    path(d, [(400, 140), (400, 100), (260, 100), (260, 54)], RED, "taxes", (330, 103))
    path(d, [(177, 24), (30, 24), (30, 140)], GREEN, "benefits, public wages and services", (104, 14))
    path(d, [(380, 32), (303, 32)], MUTED, "rate", (341, 35))
    # Investment loop inside the firms.
    path(d, [(480, 168), (474, 168), (474, 130), (430, 130), (430, 140)], RED, "investment", (476, 120), "end")
    return d


def day_flow():
    steps = ["Needs grow,\nplant wears out", "Prices set\n(cost, markup,\nstock)", "Labour market\n(matching,\nhiring, wages)",
             "Government pays\n(benefits,\npolicies, works)", "People act:\nconsume, trade,\ninvest, build",
             "Banks, housing,\naccounts"]
    d = Drawing(480, 80)
    w, gap = 70, 12
    for i, s in enumerate(steps):
        x = i * (w + gap)
        d.add(Rect(x, 10, w, 60, fillColor=SOFT if i % 2 else colors.white, strokeColor=INK, strokeWidth=0.7))
        d.add(String(x + 5, 58, f"{i + 1}", fontName="Serif-Bold", fontSize=11, fillColor=RED))
        for j, line in enumerate(s.split("\n")):
            d.add(String(x + w / 2, 46 - j * 9, line, fontName="Body", fontSize=6.8, textAnchor="middle", fillColor=INK))
        if i < len(steps) - 1:
            path(d, [(x + w, 40), (x + w + gap, 40)], RED)
    return d


# ---------- worked example numbers (a settled default game: 200 people, seed 11, takeover day) ----------
EX = dict(wage=184.55, prod=1.6133, jobs=0.249, out=0.402, labour=114.39, build=47570, machinery=1552.30,
          construction=1652.36, rate=0.0887, capital=29.19, markup=1.125, stock=1.416, price=240.80)
EX["cost"] = EX["labour"] + EX["capital"]
EX["taxed"] = EX["cost"] / (1 - R.tax_production)


# ---------- cover and contents ----------

story.append(Spacer(1, 50 * mm))
story.append(Paragraph("ECONSIM · EXECUTIVE MACRO LAB", S["kicker"]))
story.append(Spacer(1, 6))
story.append(Paragraph("How the economy works", S["title"]))
story.append(Spacer(1, 8))
story.append(Paragraph("The rules, the modules and the calculations behind every number, explained for instructors, "
                       "students and anyone who wants to know why the economy does what it does.", S["subtitle"]))
story.append(Spacer(1, 18 * mm))
story.append(Table([[""]], colWidths=[60 * mm], rowHeights=[3], style=[("BACKGROUND", (0, 0), (-1, -1), RED)]))
story.append(Spacer(1, 6))
story.append(Paragraph("Edition of 30 November 2026 · the default rules of the current version", S["small"]))
story.append(Paragraph("Every default value, the industry catalogue, the module list and the model-health targets are "
                       "read from the simulation's code when this guide is built.", S["small"]))

story.append(PageBreak())
story.append(Paragraph("Contents", S["toctitle"]))
toc = TableOfContents()
toc.levelStyles = [S["toc1"], S["toc2"]]
story.append(toc)

# ---------- 1. The big picture ----------
H1("The big picture", "Part 1")
P("EconSim is an <b>agent-based economy</b>. Instead of solving equations for an 'average household' and an "
  "'average firm', it simulates a few hundred individual people, one day at a time. Each person has needs that grow "
  "(hunger, thirst, health...), money, possessions and a personality. Some own businesses. They work, buy, sell, save, "
  "borrow, invest and build. A government taxes and spends, a central bank sets the interest rate, and banks take "
  "deposits and lend. What you see on the dashboard (GDP, prices, unemployment, inequality) <i>emerges</i> from all "
  "those individual decisions.", "lead")
P("A real economy works the same way: nobody decides the price of bread or the unemployment rate; they result from "
  "millions of choices made under rules (laws, contracts, habits). Here every rule is visible and can be changed, and "
  "most come with a <b>Why?</b> button in the app that explains the real-world reason behind it.")
H2("The circular flow")
P("Money and goods flow in a circle. Households sell their labour to firms and are paid wages; they spend them on "
  "what firms make. Firms pay what they earn back out as wages and profits, and build new plant from capital goods "
  "(investment). The government taxes incomes and sales and pays benefits, public wages and public services. Banks "
  "turn savings into loans. The central bank sets the rate that all borrowing and saving is priced from.")
story.append(circular_flow())
caption("Figure 1. The circular flow of the simulated economy. Blue: what households give; green: what they get; "
        "red: taxes, and investment (firms buying machinery and construction from other firms to build new plant).")
basics("three ideas used everywhere in this guide",
       "<b>Stocks and flows.</b> A stock is an amount at a moment (money in a bank, plant owned); a flow is an amount "
       "per period (wages a day, GDP a year). Most indicators compare a flow with a flow or a stock with a flow "
       "(capital ÷ a year of GDP).<br/><br/>"
       "<b>Daily and yearly rates.</b> One step is a day; a year is 360 days. Rates compound, so a yearly rate R is a "
       "daily rate r = (1 + R)<super>1/360</super> − 1, and back: R = (1 + r)<super>360</super> − 1. A 6% yearly rate "
       "is 0.0162% a day, not 6% ÷ 360 exactly (close, but the difference adds up).<br/><br/>"
       "<b>Present value.</b> Money tomorrow is worth less than money today, because today's money could earn the rate "
       "r in the meantime: $1 in t years is worth 1 ÷ (1 + r)<super>t</super> today. Summing a stream of profits this way "
       "gives what a business is worth (Part 6).")
H2("A day in the economy")
P(f"One step of the simulation is <b>one day</b>; a month is {R.month_steps} days and a year {YEAR}. Every day happens in "
  "the same order:")
story.append(day_flow())
caption("Figure 2. The order of events in each day (one simulation step).")
table(["#", "What happens", "Read more"], [
    ["1", "Needs grow. Productivity grows a little and plant wears out. Shocks strike (if on). Inflation expectations "
          "update, and the rate firms plan on moves toward the central bank's rate.", "Parts 2, 3, 9"],
    ["2", "Prices are set: each good's normal cost (inputs, labour, the cost of capital), the markup its market power "
          "allows, and an inventory signal. On the first day of a month the central bank also resets its rate (the "
          "Taylor rule) and some businesses strike lucky.", "Parts 4, 9"],
    ["3", "Government bonds pay interest. The labour market clears: some jobs end, job seekers find jobs, firms "
          "hire, and the wage moves.", "Part 5"],
    ["4", "The government pays: wage subsidies, unemployment benefits, the minimum income, its spending policies "
          "and, with leftover cash, public works.", "Part 8"],
    ["5", "Firms order inputs. Then each person in turn eats and drinks from its stock, moves (to a seller, a buyer "
          "or home), trades with whoever it meets, invests or builds, and rests. Anyone whose hunger or thirst "
          "reaches 1.0 dies.", "Parts 2, 4, 6"],
    ["6", "Companies retain earnings; the housing market, banks (interest, loans, defaults) and approval update; "
          "the day's national accounts are recorded.", "Parts 7, 10, 11"],
], [8, 135, 27])

# ---------- 2. People ----------
H1("People: needs, work and wellbeing", "Part 2")
P(f"Every person has seven needs. A need is a number from 0 (fully met) to 1 (critical). Needs grow every day at a "
  f"personal rate, and goods relieve them. When a need passes the <b>seek threshold</b> ({R.seek_threshold:g}), the "
  f"person consumes or goes out to buy what relieves it, until the need is back at the <b>target</b> "
  f"({R.target_level:g}). It sees to the most <b>urgent</b> need first: urgency = level × priority.")
rows = []
info = {
    "thirst": ("water, beverages", "walks 30% slower", "<b>death</b>"),
    "hunger": ("grain, food, meat, meals, fast food", "labour −30%", "<b>death</b>"),
    "sleep": ("resting (not a good)", "labour −30%", "(people rest from 0.5)"),
    "shelter": ("a house, lumber, apparel, textiles", "health worsens twice as fast", "sleep recovers 30% slower"),
    "health": ("herbs, pharmaceuticals, healthcare", "labour −50%",
               f"can't work; <b>death</b> after {HEALTH_DEATH_DAYS} days"),
    "energy": ("electricity, fuel, gas, coal, timber", "labour −20%", "shelter worsens twice as fast"),
    "boredom": ("games, media, telecom, software, spirits", "—", "depression (after 60 days)"),
}
for need in sorted(info, key=lambda n: -R.need_priority[n]):
    rows.append([need.capitalize(), f"{distributions.mean(R.rates[need]):.3f}", f"{R.need_priority[need]:g}",
                 *info[need]])
table(["Need", "Grows a day", "Priority", "Relieved by (examples)", "At 0.8 (warning)", "At 1.0 (critical)"],
      rows, [18, 18, 15, 50, 33, 36])
P("Two needs also recover on their own. Boredom falls by "
  f"{R.free_leisure_relief:g} a day for free (rest, friends, walks), before any entertainment is bought. Health "
  f"improves by {R.health_recovery:g} a day while hunger, thirst and shelter are all met; it worsens when any of them "
  "is not. These penalties are the 'Unmet needs hurt' module.")
H3("What a unit of a good relieves")
formula(f"relief = {R.relief_per_unit:g} × fit × (1 + {R.layer_bonus:g} × (layer − 1))",
        note="Fit is between −1 and 1: how well the good suits the need (water 1.0 for thirst; grain 0.6 for hunger). "
             "Goods further down the supply chain relieve more: a layer-3 packaged meal relieves twice what layer-1 "
             "grain does for the same fit. Harm (a negative fit) is not scaled by the layer.")
example("A packaged meal (layer 3, hunger fit 1.0) relieves 0.1 × 1.0 × (1 + 0.5 × 2) = 0.2 of hunger. Grain "
        "(layer 1, fit 0.6) relieves 0.1 × 0.6 × 1 = 0.06. Hunger grows about 0.01 a day, so one meal covers about "
        "20 days of hunger and one unit of grain about 6.")
P("A good can do several things at once. Spirits relieve boredom (0.7) and a little thirst (0.2), but harm health "
  "(−0.5) and sleep. A person picks the goods that do it most good: the relief of the need it is serving plus every "
  "side effect, each weighted by how pressing that other need is. So a sick person won't drink spirits for thirst, "
  "and doesn't count the bottles it holds as water.")
H2("Efficiency, wellbeing and labour")
P(f"Each person can give up to <b>{R.labor_capacity:g} units of labour a day</b>. Needs reduce that, but only when they "
  f"are serious: below the onset ({R.efficiency_onset:g}) a need costs nothing (a late lunch doesn't make anyone a "
  "worse worker).")
formula(f"efficiency = 1 − Σ weight × max(0, need − {R.efficiency_onset:g}) ÷ (1 − {R.efficiency_onset:g})   "
        f"(− {R.depression_penalty:g} if depressed; at least {pct(R.min_efficiency)})",
        "labour today = capacity × efficiency × the penalties above (× skill in its own industry)",
        note="Weights: hunger and thirst 0.3; sleep and health 0.2; boredom, energy and shelter 0.1. Wellbeing uses "
             "the same weights.")
H2("Working for a wage or for yourself")
P("Each day a person compares what one unit of its labour gets it. Sold at the wage (after salary tax), it buys "
  "wage ÷ price × relief of its most urgent need, counting only goods actually on sale within reach (delivery "
  "included). Working alone (fetching water, growing food) gives only "
  f"{R.subsistence_rates['water']:g} water or {R.subsistence_rates['food']:g} food per unit of labour. It stays out of "
  "the job market only when working alone is better.")
why("People take jobs because a wage buys more than they could make alone: Adam Smith's division of labour. Working "
    "alone is the fallback that barely keeps people alive, as it did before markets.")
H2("Personality, skills and life")
bullets([
    "<b>Personality</b> (module): <i>lavishness</i> (how much goes on comfort, and how fast the pleasure of each "
    "entertainment good wears off), <i>risk appetite</i> (how big an entrepreneur builds, and whether it borrows: from 0.3 "
    "up) and <i>payout ratio</i> (the share of profits an owner takes out; the company keeps the rest).",
    "<b>Comfort spending</b> (a consumption function): every day lavishness × (2% of savings above a month's budget "
    f"+ {R.leisure_income_share:g} × disposable income above living costs) goes on entertainment and health goods, "
    "best relief per dollar first. Each good pleases less the more of it one had lately (that good, not "
    "entertainment in general), so spending spreads over many goods: a taste for variety.",
    "<b>Specialisation</b> (module): working in an industry builds experience. A worker's time there is worth "
    f"skill = 1 + ({R.skill_max:g} − 1) × (1 − e<super>−experience ÷ {R.skill_scale:g}</super>) units of labour, so up "
    f"to {R.skill_max:g}× with diminishing returns. Employers hire whoever is cheapest per unit of work done.",
    f"<b>Depression</b> (module): boredom at 1.0 for {R.depression_days} days in a row. A depressed person moves and "
    f"recovers sleep at half speed and works less, until boredom is back below {R.seek_threshold:g}.",
    "<b>Death</b> (module): hunger or thirst at 1.0 kills, and so do six months too ill to work. "
    "<b>Inheritance</b> (off by default) passes a dead person's wealth to an heir instead of letting it vanish.",
])

# ---------- 3. Production ----------
H1("Production: industries, labour and capital", "Part 3")
P("Every good has its own industry. An industry's capacity is held as <b>asset shares</b> (think of a share as a plant "
  "or a business): each share employs a number of workers and, with their labour, makes the good. Layer-1 industries "
  "extract raw materials using only plant and labour. Every other industry also uses inputs from the layers above it "
  "(its recipe). The full catalogue is in the appendix.")
layers = {}
for e in CATALOG:
    layers.setdefault(R.layer(e["id"]), []).append(e["label"])
table(["Layer", "Industries", "Made from (examples)"], [
    [f"{k}", ", ".join(v), {1: "plant and labour only (extraction)", 2: "grain → food; ore + coal → steel",
                             3: "food + meat → meals; steel + coal → machinery", 4: "steel + plastics → electronics",
                             5: "electronics + electricity → telecom", 6: "electronics + telecom → software"}[k]]
    for k, v in sorted(layers.items())], [14, 104, 52], bold_first=True)
formula("output a day = productivity × labour used   (labour used ≤ shares × jobs per share)",
        f"productivity (units per unit of labour) = (4 + (layer − 1)) ÷ labour intensity ({LABOUR_INTENSITY:g})",
        f"a new share takes capital intensity ({CAPITAL_INTENSITY:g}) × the catalogue's capital goods",
        note="Fast food, housing and healthcare set their own productivity. Every year productivity grows "
             f"{pct(R.productivity_growth['water'])} and the labour a share needs falls {pct(R.labor_saving['water'])} "
             "(technical progress). Output is also limited by inputs: no steel, no machinery (fixed proportions).")
P(f"<b>Labour intensity ({LABOUR_INTENSITY:g})</b> and <b>capital intensity ({CAPITAL_INTENSITY:g})</b> are the two "
  "calibration constants. They set how much labour a unit of output takes, and how many capital goods it takes to "
  f"build a share (a layer-1 share: {2 * CAPITAL_INTENSITY:g} machinery and {CAPITAL_INTENSITY:g} construction). They "
  "were chosen so that, as in real economies, wages are about half to two thirds of GDP, firms have jobs for about "
  "the whole workforce, a day's work buys more than a day of living, and plant is worth about three years of output.")
H2("Inputs, stocks and wear")
bullets([
    f"Firms keep {R.input_buffer_steps} days of the inputs their plant uses at full capacity and reorder when they fall "
    "below half; an input that would go off sooner is kept for what the plant expects to sell. A purchasing department "
    f"orders up to {R.procurement_per_day} inputs a day from sellers anywhere on the map, trying up to three sellers (a "
    "supply contract: no waiting between deals). A good nobody had in stock is recorded as demand turned away, so its "
    "makers hear of it.",
    f"Firms make stock ahead until they hold {R.output_buffer_steps} days of their output (at most half the shelf life "
    f"of a perishable good, and at most {R.max_output_stock} units of a perishable one; a good that keeps may always "
    "reach the maker's share of a month of the market's demand). 'Produce to demand' (a scenario, off by default) counts "
    "those days in recent sales instead.",
    "Goods go off after their shelf life (the Expiry module); goods about to go off are sold at a discount.",
    "Plant wears out 1–5% a year: buildings least (housing 1%), machines and technology most (5%).",
])
H2("Starting industries and owners")
P("A new game sizes each industry for its people: twice the capacity an average person's needs take, plus the inputs "
  "those goods use down the layers, plus the capital goods that replace worn plant. "
  f"{pct(R.asset_owner_share)} of people start as owners. Each industry is split equally among {R.industry_owners} "
  f"owners, so the random seed only decides <i>who</i> owns, not how concentrated each market is. Companies start with "
  f"{R.working_capital_days} days of wages in cash, so they can hire before their first sales.")
why("Real economies need capital to make labour productive, and capital wears out. Calibrating the two intensities "
    "against real ratios (labour share, capital ÷ GDP, return on capital) is what makes prices, wages and profits "
    "come out in realistic proportions.")

# ---------- 4. Markets and prices ----------
H1("Markets and prices", "Part 4")
H2("How trade happens")
P(f"People move on a map and trade with whoever they meet. Like a shop, they also buy without walking from any seller "
  f"within the <b>trading radius</b> ({R.trade_radius:g} px). Beyond it goods are delivered, at a premium of "
  f"{pct(R.delivery_cost)} per 100 px. A buyer in need buys what brings the need down to the target, times a random "
  f"stock-up factor between {R.purchase_min:g} and {R.purchase_max:g}. It buys less when real interest rates are high "
  f"(the saving channel). People keep a stock band of {R.stock_steps} days of each need and sell what is above it.")
H2("The price of a good")
P("Sellers set prices the way real firms do. They start from their costs, mark them up by what the market lets them "
  "charge, and nudge the price when stock piles up or runs short.")
formula("normal cost = inputs + labour per unit (wage ÷ productivity) + cost of capital per unit",
        "cost of capital per unit = what a share costs to build × (wear + required return) ÷ a share's output",
        f"required return = policy rate + {pct(R.required_return_premium)} equity premium",
        "price = normal cost × (1 + margin) ÷ (1 − production tax) × markup × inventory factor",
        note=f"The default margin is {R.cost_floor_margin:g}: the required return already pays owners. Firms plan on a "
             f"rate, and on capital-goods prices, that close half their gap to today's every "
             f"{R.cost_of_capital_half_life_days:g} days (normal costs, not spot ones), so a rate change or a run on "
             "machinery reaches prices slowly. Markup × inventory factor moves a price at most "
             f"{R.price_factor_cap:g}× up or down.")
H3("Market power: the Cournot markup")
formula(f"markup = 1 ÷ (1 − 1 ÷ (n × e))   with n = 1 ÷ HHI and e = {R.market_elasticity:g}",
        note="HHI (the Herfindahl index) is the sum of the squared shares of the industry's capacity each owner holds; "
             "1 ÷ HHI is the 'effective number' of producers. One producer: ×1.5; three equal ones: ×1.125; ten: ×1.03. "
             f"The markup moves {pct(R.price_adjust_speed)} of the way to that target each day.")
basics("where the markup formula comes from",
       "A firm raises its price until the extra revenue from one more unit sold (marginal revenue) equals the extra "
       "cost of making it (marginal cost, MC). With demand elasticity e (a 1% higher price loses e% of sales) and a "
       "market share s, profit is highest where (P − MC) ÷ P = s ÷ e (the Lerner index). Rearranged: "
       "P = MC ÷ (1 − s ÷ e). With n equal firms s = 1 ÷ n, which gives the formula above. A monopoly (s = 1) facing "
       "e = 3 charges 1 ÷ (1 − 1/3) = 1.5 × cost; more competitors, smaller markup.")
H3("The inventory signal")
formula(f"target factor = (sellers' unsold stock ÷ ({R.stock_target_days:g} days × recent daily sales))"
        "<super>−1</super>",
        note=f"Stock is averaged over about a month. The factor closes 1/30 of its gap to the target each day, never "
             f"more than {pct(R.stock_adjust_speed)}, and stays between {R.stock_factor_min:g} and "
             f"{R.stock_factor_max:g}. A perishable good is judged against half its shelf life of sales instead of 30 "
             "days. Twice the target stock: the price heads for half; half the target: double.")
H3("The shutdown rule")
P("A posted price never falls below the variable cost (inputs + labour, with production tax). A firm with unsold "
  "stock stops making more rather than sell each unit at a loss, as real firms do when price falls below average "
  "variable cost. Clearance sales and sellers in distress can still go below it.")
example(f"Water (layer 1) on the day players took over a settled default game (an earlier edition of the rules: the "
        f"method is unchanged). The wage is ${EX['wage']:.2f} and "
        f"productivity {EX['prod']:.4f}, so labour costs {EX['wage']:.2f} ÷ {EX['prod']:.4f} = <b>${EX['labour']:.2f}</b> "
        f"a unit. A share of water plant takes 20 machinery (${EX['machinery']:,.0f} each) and 10 construction "
        f"(${EX['construction']:,.0f}) = <b>${EX['build']:,.0f}</b>. It employs {EX['jobs']:.2f} workers and makes "
        f"{EX['out']:.3f} units a day. With 3% wear and a planned return of 5.87% (8.87% a year), capital costs "
        f"{EX['build']:,.0f} × 8.87% ÷ 360 ÷ {EX['out']:.3f} = <b>${EX['capital']:.2f}</b> a unit. Normal cost "
        f"= ${EX['cost']:.2f}; with the 5% production tax ${EX['taxed']:.2f}. Three equal owners: markup ×1.125. Stock "
        f"was short, so the inventory factor stood at ×{EX['stock']:.3f}. Price: {EX['taxed']:.2f} × 1.125 × "
        f"{EX['stock']:.3f} ≈ <b>${EX['price']:.2f}</b>.")
why("This is normal-cost pricing (Hall and Hitch, 1939) with the user cost of capital (Jorgenson, 1963): prices must "
    "cover the wear of plant and the return its owners could earn elsewhere. Competition authorities measure "
    "concentration with the same Herfindahl index.")
H2("Other price rules")
bullets([
    "<b>Sticky prices</b> (optional, off): posted prices close only part of the gap each day (menu costs).",
    "<b>Clearance</b>: goods in their last 5 days sell at 80% off.",
    f"<b>Distress</b>: an owner whose cash can't cover {R.distress_days:g} days of wages and loan payments sells at up "
    f"to {pct(R.distress_max)} off to raise cash.",
])

# ---------- 5. Labour ----------
H1("The labour market", "Part 5")
H2("Jobs, job search and unemployment")
P(f"Jobs last. A hired worker keeps working for that employer until the job ends. About "
  f"{pct(R.job_separation_month)} of jobs end each month (quits, closures), and a worker its employer has had no "
  f"work for in {R.layoff_days} days is laid off (firms keep staff through short dips). A person without a job "
  "searches, and finds one with a chance that rises with labour-market <b>tightness</b>: vacancies per job seeker.")
formula("tightness θ = vacancies ÷ labour offered by job seekers",
        f"chance of finding a job in a month = min({pct(R.job_finding_max_month)}, {pct(R.job_finding_month)} × √θ)",
        "unemployment settles near   s ÷ (s + f)   (s: jobs ending a month; f: job finding a month)",
        note="Vacancies are the labour firms still want, and can pay for, after using their own workers. A worker whose "
             "employer has no work today may work elsewhere and move there (job-to-job). Public jobs are found "
             "through the same search.")
basics("why unemployment settles at s ÷ (s + f)",
       "Each month, s × (employed) people lose their jobs and f × (unemployed) find one. Unemployment stops changing "
       "when the two flows are equal: s × (1 − u) = f × u. Solving for u: u = s ÷ (s + f). It is a balance of flows, "
       "like a bathtub whose level settles where the tap and the drain match.")
example(f"With {pct(R.job_separation_month)} of jobs ending a month and one vacancy per job seeker (θ = 1), a job seeker "
        f"finds a job with a {pct(R.job_finding_month)} chance a month: unemployment ≈ 2 ÷ (2 + 35) ≈ 5.4%. In a "
        "tight market (θ = 4) the chance reaches its 50% cap and unemployment falls to about 2 ÷ 52 ≈ 3.8%.")
why("Unemployment exists even when jobs are plentiful because finding one takes time: the search-and-matching theory "
    "of Diamond, Mortensen and Pissarides (Nobel prize, 2010). Vacancies against job seekers is the Beveridge curve.")
H2("The wage: a Phillips curve")
formula("wage growth a year = indexation × expected inflation + slope × gap",
        "gap = (vacancies − job seekers) ÷ the larger of the two   (between −1 and 1)",
        note=f"Slope {R.phillips_slope:g}. A negative gap counts only {pct(1 - R.wage_down_rigidity)} (wages fall more "
             f"slowly than they rise), and growth is capped at ±{pct(R.wage_growth_cap)} a year. Expected inflation "
             "counts only with the Inflation expectations module (off by default). The minimum wage (none by default) "
             "is a floor.")
example("Twice as many vacancies as job seekers: gap = (2 − 1) ÷ 2 = 0.5, so wages grow 0.08 × 0.5 = 4% a year. "
        "Twice as many job seekers as vacancies: gap = −0.5, which counts 30%: wages fall 0.08 × 0.5 × 0.3 = 1.2% a year.")
P("Each worker asks a wage per unit of work around the market wage: more when it is comfortable, less when it badly "
  "needs work (asked wage = wage × (1 + 0.5 × (wellbeing − need for work))). It is paid per unit of work it does: an "
  "experienced worker doing twice the work in a day earns twice as much. Employers hire the cheapest per unit of work "
  "first and, at the same price, the more experienced.")
H2("Labour statistics (ILO definitions)")
P("Each day every person is classified: employee, public employee, self-employed (working its own business), "
  "own-use production (fetching its own water), unemployed (offered labour that nobody hired), unable to work, or "
  "outside the labour force. Unemployment = unemployed ÷ (employed + unemployed).")

# ---------- 6. Capital ----------
H1("Capital, value and investment", "Part 6")
H2("What a business is worth")
formula("profit a day = output × (price − inputs) − jobs × wage   (at full capacity)",
        "value of a share = profit a day ÷ (required return + wear, per day)",
        "Tobin's q = value of a share ÷ what building one costs",
        note="Valuations use the central bank's current rate (unlike prices, which use the slowly moving planned rate), "
             "so a rate change moves values at once.")
basics("why value = profit ÷ (r + δ)",
       "A share earning a profit π today wears out at rate δ, so next year it earns π(1 − δ), the year after "
       "π(1 − δ)<super>2</super>, and so on. Each year's profit is discounted by (1 + r)<super>t</super> (present "
       "value, Part 1). Adding up the shrinking, discounted stream: value = π ÷ (1 − (1 − δ) ÷ (1 + r)) ≈ π ÷ (r + δ). "
       "A higher interest rate or faster wear makes the business worth less.")
example(f"A water share costs ${EX['build']:,.0f} to build. Suppose it earns $12 a day of profit. With the policy rate "
        "at 2%, the required return is 8%; add 3% wear: value = 12 × 360 ÷ 0.11 ≈ $39,300, q ≈ 0.83. Buying an "
        "existing share is cheaper than building one, so nobody builds. If the central bank cuts to 0% (required "
        "return 6%), the value rises to 12 × 360 ÷ 0.09 = $48,000 and q to 1.01: building now pays.")
H2("Building new capacity")
bullets([
    "People with cash to spare (beyond a month of living costs and loan payments) and companies with retained "
    "earnings start a <b>project</b> in the industry with the highest q, if q is at least 1. The project is sized "
    "to their cash (risk takers build up to 5× bigger and borrow) and to the capital goods on offer. They buy the "
    f"machinery and construction; when they hold it all, the new shares appear. Projects not finished in "
    f"{R.project_steps} days are dropped.",
    "Capital goods built into plant are <b>investment</b> (gross fixed capital formation) in the national accounts.",
    "An <b>investment tax credit</b> (a lever) refunds part of the cost, so q is computed on the cost after the credit.",
    "An <b>investment function</b> (off by default) limits each industry's growth to wear + (q − 1) ÷ φ a year "
    f"(at most {pct(R.investment_max_year)}), so the higher q, the faster it is built (Hayashi, 1982).",
])
H2("Buying and selling existing businesses")
P("People with money beyond what they need buy shares from owners who are short of cash. They must keep cash of at "
  f"least {pct(R.capital_cash_ratio)} of their assets' value, to pay wages. Owners take a share of profits as dividends "
  "(their payout ratio); the company retains the rest.")

# ---------- 7. Banks ----------
H1("Money and banks", "Part 7")
P(f"Banks are an industry. A bank needs banking plant (built like any other) and its founder's own capital (at least "
  f"${R.bank_min_capital:,.0f}, which becomes its equity). {R.starting_banks} banks exist at the start. People deposit "
  "spare cash in the nearest bank and withdraw when they need it.")
table(["Rule", "Default", "What it does"], [
    ["Deposit rate", f"{pct(yearly(R.deposit_rate))} a year, or the policy rate if higher",
     "paid on the share of deposits the bank has lent out (idle cash earns nothing); banks compete for deposits"],
    ["Loan rate", f"deposit rate + {pct(yearly(R.loan_spread))}", f"repaid over {R.loan_steps} days"],
    ["Reserve requirement", pct(R.reserve_ratio), "cash kept against deposits"],
    ["Capital ratio (Basel)", pct(R.capital_ratio), "a bank's equity must be at least 12% of its loans"],
    ["Loan to value", pct(R.max_loan_to_value), "business loans are limited by the borrower's plant"],
    ["Debt to income", pct(R.loan_income_share), "nobody may owe more than 40% of a month's income in all"],
    ["Mortgages", f"{pct(R.mortgage_ltv)} of the price, {R.mortgage_years:g} years",
     f"payments at most {pct(R.mortgage_dti)} of income; foreclosure after {R.mortgage_default_days} days unpaid"],
    ["Lender of last resort", "on", "the central bank lends to solvent banks short of cash, at the policy rate + 2%"],
], [38, 50, 82])
basics("how lending creates money",
       "When a bank lends $100, the borrower spends it and the seller deposits it, often in a bank. That bank keeps "
       "10% in reserve and can lend the other $90, which is deposited again, and so on: 100 + 90 + 81 + ... = "
       "100 ÷ 0.1 = $1,000 of deposits from $100 of cash (the money multiplier, 1 ÷ reserve ratio). The capital "
       "ratio limits it too: every loan needs 12% of it in the bank's own equity.")
P(f"A borrower that misses payments for {R.default_steps} days in a row defaults: the bank's owner takes plant worth "
  "the debt and the rest is written off. A bank whose equity falls below zero fails: it stops lending and pays "
  "depositors back pro rata. Consumer credit (a module) lets people borrow, unsecured, for what they need now.")

# ---------- 8. Government ----------
H1("The government", "Part 8")
H2("Taxes")
table(["Tax", "Default", "Base"], [
    ["Production tax", pct(R.tax_production), "every sale of goods (paid by the seller)"],
    ["Salary tax", pct(R.tax_wage), "wages (withheld when paid)"],
    ["Profit tax", pct(R.tax_profit), "net profit: sales minus wages, inputs bought and the wear of plant (a capital allowance)"],
], [50, 30, 90])
H2("Funding: every expense needs cash first")
P("The treasury pays only with cash it holds: taxes, or money raised by selling bonds. By default bonds are sold only "
  "when an expense lacks cash (other strategies: keep a cash buffer, or issue a fixed amount each month). Banks buy "
  "first, then savers with money beyond their monthly budget. Bonds last a year and pay a fixed rate.")
formula("bond rate = policy rate + 1% spread + risk premium",
        f"risk premium = {pct(R.gov_bond_risk_max)} × (debt ÷ debt limit)<super>2</super>     "
        f"debt limit = {pct(R.gov_debt_limit)} of a year's GDP",
        note="Monetisation (off by default) lets the central bank pay with new money what the treasury can't: the road "
             "to hyperinflation, and why most countries forbid it.")
H2("Spending, in order of priority")
bullets([
    "<b>1. Interest</b> on the debt, and bonds that fall due (repaid, or rolled over at today's rate).",
    "<b>2. Labour-market spending:</b> the wage subsidy (if set) with the wages; public works bought each day (none "
    f"by default); the unemployment benefit ({pct(R.benefit_rate)} of the wage per unit of labour offered and not "
    "hired); the minimum income guarantee (if set).",
    "<b>3. The spending policies</b> the player designs, in list order. The default is a <i>food and water safety "
    "net</i>: cash, as needed, to people who can't afford food and water, neediest first.",
    f"<b>4. Leftover cash</b> above a reserve ({R.surplus_reserve_days:g} days of committed spending, averaged over a "
    "year so the reserve is drawn in a slump rather than growing with the benefit): first repay debt "
    f"early ({pct(R.surplus_repay_debt)} by default), then hire idle labour for public works "
    f"({pct(R.surplus_public_works)}), then pay out equally to everyone ({pct(R.surplus_transfers)}). The player sets "
    "each share.",
])
H2("Spending policies")
P("A policy has a kind (cash, a good given away, a public service), an audience (everyone, low income, unemployed, "
  "in need, can't afford food and water, no assets), a monthly budget or 'as needed' (an entitlement: it pays what "
  "covering everyone eligible costs today, and may borrow), and a distribution (equal shares, or neediest first). "
  "Each card shows how many eligible people it reached and the funding gap it left.")
H2("Public works and the fiscal levers")
bullets([
    "<b>Public works</b> produce public services for those most in need (the default), infrastructure, or nothing "
    f"(Keynes's 'digging holes'). A public service delivers {pct(SERVICE_EFFICIENCY)} of what the same labour makes "
    "in that industry, because there is no plant behind it.",
    f"<b>Infrastructure</b> is a stock of public works that wears out {pct(R.infrastructure_depreciation)} a year. "
    "Every industry's productivity is × (1 + stock ÷ (people × 30))<super>0.1</super>: 30 units of public labour per "
    "person raise productivity 7%.",
    "<b>Wage subsidy</b>: the treasury pays a share of private wages. <b>Investment tax credit</b>: a share of the "
    "cost of new plant. <b>Minimum income guarantee</b>: anyone whose cash would last fewer than N days of living "
    "costs is topped up to N days.",
])
H2("Debt sustainability and approval")
formula("change in debt ÷ GDP = (r − g) ÷ (1 + g) × debt ÷ GDP − primary balance ÷ GDP",
        note="r: the interest rate on the debt; g: nominal GDP growth; primary balance: taxes minus spending before "
             "interest. When r > g, debt grows on its own unless the government runs a primary surplus.")
formula("approval target = (35% wellbeing + 20% employment + 15% safety + 15% price stability + 15% low taxes) × lives",
        "lives = 0.5 + 0.5 ÷ (1 + deaths per 1,000 people in the last 30 days ÷ 2)",
        note="Employment: 1 − unemployment. Safety: 1 − the share with a survival or security need unmet. Low taxes: "
             "1 − (the three rates together) ÷ 120%. Price stability is scored on a log scale: 12% inflation with a 2% "
             "target scores half. Approval moves 10% of the way to its target each day.")

# ---------- 9. Central bank ----------
H1("The central bank", "Part 9")
H2("The Taylor rule")
formula("rule rate = neutral real rate + inflation + 0.5 × (inflation − target) + 0.5 × output gap",
        "output gap = −2 × (unemployment − normal unemployment)   (Okun's law)",
        f"each month: new rate = {R.taylor_smoothing:g} × last month's + {1 - R.taylor_smoothing:.2f} × rule rate   "
        f"(between 0 and {pct(R.taylor_max_rate)})",
        note=f"Neutral real rate {pct(R.neutral_rate)}, target {pct(R.inflation_target)}, normal unemployment "
             f"{pct(R.taylor_unemployment)}. By default it reads core inflation and the ILO unemployment rate of the "
             "last month (both can be changed). It waits for three months of data. The central bank panel shows each "
             "decision's calculation.")
example("Inflation 3%, unemployment 6%: output gap = −2 × (6% − 5%) = −2%. Rule rate = 2% + 3% + 0.5 × 1% + "
        "0.5 × (−2%) = 4.5%. From last month's 3%: 0.93 × 3% + 0.07 × 4.5% ≈ 3.1%. The bank moves gradually "
        "toward 4.5%.")
why("Since the 1990s central banks have behaved roughly like this (Taylor, 1993). Raising the rate by 1.5 points for "
    "each point of inflation raises the <i>real</i> rate (the rate minus inflation) and cools demand: the Taylor "
    "principle. Moving in small steps is what real central banks do.")
H2("How the rate reaches the economy")
bullets([
    "<b>Saving</b>: discretionary buying is scaled by e<super>−(real rate − neutral rate)</super> (between 0.2 and 1.5), "
    "so people stock up less when real rates are high. The real rate is the policy rate minus expected inflation "
    "(the target, unless the expectations module is on).",
    "<b>Business values</b>: the required return includes the rate, so a higher rate lowers q at once and fewer "
    "plants are worth building.",
    "<b>Costs</b>: prices include the cost of capital, at the slowly moving planned rate (a one-year half-life).",
    "<b>Borrowing</b>: deposit, loan and bond rates are priced from the policy rate.",
])
H2("Inflation expectations (module, off by default)")
formula("expected inflation = credibility × target + (1 − credibility) × adaptive estimate",
        note=f"Credibility {pct(R.expectations_credibility)}. The adaptive estimate closes half its gap to measured "
             f"inflation every {R.expectations_half_life_days:g} days. With the module on, wages pass on expected "
             "inflation (indexation 1) and the saving channel's real rate uses it.")

# ---------- 10. Housing ----------
H1("Housing", "Part 10")
P("Houses are whole assets: each shelters one person and meets its shelter need every day. Homebuilders (the housing "
  f"industry) turn every {R.house_units} units of housing into a house and sell it. People start with "
  f"{R.starting_houses:g} houses per person.")
formula(f"rent a year = {pct(R.rent_income_share)} of the median income × demand pressure",
        f"house price = a year's rent ÷ {pct(yearly(R.rent_yield))}   (never below {R.house_min_multiple:g} × the price of food)",
        note="Demand pressure compares people without a home of their own with the houses free to move into. A price "
             "of a year's rent ÷ 6% is about five years of the median income.")
bullets([
    "<b>Buying</b>: someone without a home buys a vacant house once its savings cover the price on top of its "
    f"monthly budget, or with a mortgage of up to {pct(R.mortgage_ltv)} of the price.",
    f"<b>Renting</b>: a homeless person rents a vacant house if it can pay a month's rent. A tenant who can't pay for "
    f"{R.eviction_days} days is evicted.",
    "<b>Buying to let</b>: only someone living in its own house may buy more, when the rent beats the deposit rate.",
    "<b>Homelessness</b>: the shelter need grows, then health worsens twice as fast.",
])

# ---------- 11. Measurement ----------
H1("Measuring the economy", "Part 11")
P("The simulation measures itself the way a statistics office would.")
table(["Indicator", "How it is calculated"], [
    ["GDP (value added)", "goods produced minus goods used up as inputs, over the last year, at today's prices (steel "
                          "inside a machine counts once). Real GDP: the same quantities at the prices of a year ago."],
    ["Consumer price index", "a chained monthly index. Each month compares the cost of the basket people buy (a year "
                             "of consumption) at today's prices with its cost at the start of the month; the monthly "
                             "links multiply. 100 = the day players take over."],
    ["Inflation (headline)", "the change in the CPI over 12 months (since the base day while there is less than a year)."],
    ["Core inflation", "the same period, as a trimmed mean: each good's price change weighted by its share of spending, "
                       "leaving out the 20% of spending with the biggest rises and the 20% with the biggest falls "
                       "(as the Dallas Fed's trimmed mean). Before a year, annualised since the base day."],
    ["Unemployment (ILO)", "people out of work and looking ÷ the labour force."],
    ["People in serious need", "share with a survival (thirst, hunger) or security (health, shelter, sleep) need above 0.5."],
    ["Real wage", "how many days of an average person's living costs a day's full work buys."],
    ["Labour share", "pay before salary tax (private and public) ÷ GDP."],
    ["Capital ÷ GDP", "all plant, valued at what building it would cost today, ÷ a year of GDP."],
    ["Relative poverty", "share with income below 60% of the median (the EU definition)."],
    ["Absolute poverty", "share whose income doesn't cover their own living costs."],
    ["Scarring", "share deprived on 30 or more of the last 90 days."],
], [40, 130])
basics("why a chained index and a trimmed mean",
       "A price index answers 'how much more does the same basket cost?'. Chaining (re-basing the comparison every "
       "month) lets the basket follow what people actually buy. A trimmed mean ignores the few goods with extreme "
       "moves (one shortage can double one price) so it shows the broad trend, which is what a central bank should "
       "react to.")
H2("Model health: is this economy realistic?")
P("The dashboard grades twelve stylised facts against the ranges real economies show, over the last 90 days: green "
  "inside the range, amber unusual but seen, red outside anything real.")


def _range(unit, lo_hi):
    lo, hi = lo_hi
    return f"{lo:g}–{hi:g}" if unit in ("x", "num") else f"{lo * 100:g}–{hi * 100:g}%"


table(["Fact", "Green", "Amber", "Real-world source"],
      [[lab, _range(unit, g), _range(unit, a), src] for _k, (lab, unit, g, a, src) in TARGETS.items()],
      [44, 18, 18, 90])

# ---------- 12. Modules ----------
H1("Modules: switching parts of the economy on and off", "Part 12")
P("Each module is a part of the economy that can be switched off, to see what it does. A module only works when the "
  "modules it needs are on. The <b>Lab</b> tab runs the same economy with and without each module, on several seeds.")
rows = [[lab, "on" if getattr(R, rule) else "off", ", ".join(MODULES[n][1] for n in needs) or "—", about]
        for _key, (rule, lab, needs, about) in MODULES.items()]
table(["Module", "Default", "Needs", "What it does"], rows, [36, 16, 34, 84], bold_first=True)
H2("What each module does to the default economy")
P("From the Lab (rules of 29 November 2026): 200 people, settled start, 180 days, seeds 11–13. Each change is "
  "against the full economy; rerun the Lab for the current rules.")
table(["Switched off", "Effect", "Why"], [
    ["Commerce", "GDP −92%, 181 deaths", "without trade nobody can buy what they don't make"],
    ["Industries and labour", "GDP −100%", "nothing is made; people live on starting stocks"],
    ["Government and central bank", "GDP +39%, serious need +21 pts, 133 deaths",
     "public works employ about 38% of labour; without them it goes to firms, but there is no safety net. GDP is "
     "not welfare"],
    ["Investing and building", "GDP −13%, unemployment +12 pts", "no new plant: capital-goods workers lose their jobs"],
    ["Specialisation", "GDP −19%", "workers don't learn on the job"],
    ["Expiry", "GDP −18%", "nothing goes off, so less needs replacing"],
    ["Banks, credit, pricing, stockpiling, death, subsistence", "small (within ±7% of GDP)", ""],
    ["Penalties, depression, inheritance, shocks, firm accounts, personality", "none in 180 days",
     "they matter in a crisis, not in a healthy economy"],
], [48, 47, 75])

# ---------- 13. Starting a game ----------
H1("Starting a game and the tools", "Part 13")
bullets([
    f"<b>People</b> start with money (${distributions.mean(R.money):,.0f} on average), up to "
    f"{R.max_stock_months:g} months of goods (people without assets at most {R.start_months_cap:g} months of living "
    f"costs in all) and needs between 0 and 0.5. The first wage is {pct(R.start_wage_share)} of average starting money.",
    "<b>Randomness</b> comes from separate streams (money, positions, personalities, jobs, the day-to-day), so the "
    "same seed and rules give the same game, and changing one part doesn't reshuffle the rest.",
    f"<b>A settled start</b>: a new game first runs at least {R.settle_days} days, then on until the price index moved "
    f"less than {pct(R.settle_tolerance)} in each of two months running (at most {R.settle_max_days} days), so markets "
    "find their prices. Then the price index starts at 100 and inflation expectations are anchored at the target. "
    "(Without it, prices move 30–50% in the first months whatever the players do.)",
])
H2("The tools")
bullets([
    "<b>Why?</b> buttons explain each rule and headline number, with the real-world reason.",
    "<b>Essentials</b> setup view: the key decisions with what each does; <b>All settings</b>: every rule, each with "
    "its default.",
    "<b>Model health</b> card: the twelve stylised facts, graded live.",
    "<b>Lab</b> tab: each module's effect on several seeds.",
    "<b>Government</b> and <b>Banks</b> tabs: taxes, policies, levers, the Taylor rule's calculation, bank rules; "
    "most can be changed during the game.",
])

# ---------- 14. Limitations ----------
H1("What the model does not (yet) do", "Part 14")
P("A model is a simplification. These are its known gaps, so lessons can be framed honestly:")
bullets([
    "<b>Interest rates move investment only weakly.</b> Investment is limited by the capital goods made, not by the "
    "cost of finance. Teach monetary transmission with this caveat.",
    "<b>Public employment is large</b>: about 38% of labour, against about 18% in real economies, because leftover "
    "taxes hire idle workers by default.",
    "<b>Profits are not fully spent.</b> If firms only produce to demand, a paradox-of-thrift spiral sets in (a good "
    "demonstration, available as a scenario). By default firms stock ahead and about a tenth of output goes to waste.",
    "<b>Workers are alike</b> (same capacity), so income inequality is low while wealth is extremely concentrated: "
    "owners hold all plant, and there are no pension funds.",
    "<b>Prices cycle</b> ±5–10% over a few months, so monthly inflation is noisier than real data.",
    "<b>Scale</b>: a few hundred people, so one death is 0.5% of the population and each industry has few owners.",
])
P("The full ranked list of improvements is in docs/BACKLOG.md, the instructor summary in docs/MODEL_CARD.md, and the "
  "calibration evidence in docs/calibration-2026-11-29/.", "small")

# ---------- Appendix ----------
H1("Appendix: catalogue, defaults and glossary", "Appendix")
H2("The 37 industries")
P("L: layer. Life: shelf life in days (— never goes off). Output: units per unit of labour. Jobs: units of labour a "
  "share employs. These and the capital goods a share is built from already include the labour and capital "
  "intensities. Wear: depreciation a year.", "small")


def effects_text(eff):
    out = []
    for n, f in sorted(eff.items(), key=lambda kv: -kv[1]):
        out.append(f"{n} {'+' if f > 0 else '−'}{abs(f):g}")
    return ", ".join(out) or "— (input only)"


def build_text(g):
    return ", ".join(f"{v:g} {label(k).lower()}" for k, v in R.build_cost[g].items())


cat_rows = []
for e in sorted(CATALOG, key=lambda e: (R.layer(e["id"]), e["label"])):
    g = e["id"]
    made = ", ".join(f"{v:g} {label(k).lower()}" for k, v in e["inputs"].items()) or "—"
    cat_rows.append([e["label"], R.layer(g), made, effects_text(e["effects"]), e["shelf_life"] or "—",
                     f"{R.productivity[g]:.2f}", f"{R.asset_labor[g]:.3g}", build_text(g), pct(R.depreciation[g])])
table(["Industry", "L", "Made from (per unit)", "Needs (fit)", "Life", "Output", "Jobs", "A share is built from",
       "Wear"], cat_rows, [22, 6, 28, 29, 10, 13, 11, 33, 11], bold_first=True, small=True)
H2("Key defaults")
table(["Setting", "Default", "Setting", "Default"], [
    ["Days per month / year", f"{R.month_steps} / {YEAR}", "Labour capacity a day", f"{R.labor_capacity:g}"],
    ["Seek / target need level", f"{R.seek_threshold:g} / {R.target_level:g}", "Efficiency onset", f"{R.efficiency_onset:g}"],
    ["Labour intensity", f"{LABOUR_INTENSITY:g}", "Capital intensity", f"{CAPITAL_INTENSITY:g}"],
    ["Equity premium", pct(R.required_return_premium), "Market elasticity (Cournot)", f"{R.market_elasticity:g}"],
    ["Inventory target", f"{R.stock_target_days:g} days", "Delivery premium", f"{pct(R.delivery_cost)} per 100 px"],
    ["Jobs ending a month", pct(R.job_separation_month), "Job finding (θ = 1 / cap)",
     f"{pct(R.job_finding_month)} / {pct(R.job_finding_max_month)}"],
    ["Phillips slope", f"{R.phillips_slope:g}", "Wage cap a year", pct(R.wage_growth_cap)],
    ["Taxes (sales / wages / profits)", f"{pct(R.tax_production)} / {pct(R.tax_wage)} / {pct(R.tax_profit)}",
     "Unemployment benefit", f"{pct(R.benefit_rate)} of the wage"],
    ["Debt limit", f"{pct(R.gov_debt_limit)} of GDP", "Inflation target / neutral rate",
     f"{pct(R.inflation_target)} / {pct(R.neutral_rate)}"],
    ["Taylor smoothing (a month)", f"{R.taylor_smoothing:g}", "Reserve / capital ratio",
     f"{pct(R.reserve_ratio)} / {pct(R.capital_ratio)}"],
    ["Settled start", f"{R.settle_days} days", "Cash reserve before leftovers", f"{R.surplus_reserve_days:g} days"],
    ["Owners at the start", pct(R.asset_owner_share), "Owners per industry", f"{R.industry_owners}"],
], [45, 40, 45, 40])
H2("Glossary")
table(["Term", "Meaning"], [
    ["Asset share", "a unit of an industry's plant: it employs workers and makes the good"],
    ["Value added", "the value of what an industry makes minus the inputs it used up; summed over industries it is GDP"],
    ["Tobin's q", "what a business is worth ÷ what building it costs; above 1, building pays"],
    ["Cost of capital", "the wear of plant plus the return its owners require, per unit made"],
    ["Herfindahl index (HHI)", "the sum of squared market shares: 1 for a monopoly, near 0 for many small firms"],
    ["Elasticity", "how many percent demand falls when the price rises 1%"],
    ["Tightness (θ)", "vacancies per job seeker"],
    ["Phillips curve", "wages rise faster when the labour market is tight"],
    ["Taylor rule", "the central bank's rate as a function of inflation and unemployment"],
    ["Real rate", "the interest rate minus expected inflation"],
    ["Trimmed mean", "an average that leaves out the most extreme values (here, the biggest price moves)"],
    ["Paradox of thrift", "when everyone saves more, spending and incomes fall, so total saving may not rise"],
    ["r − g", "the interest rate on public debt minus GDP growth: above 0, debt grows on its own"],
    ["Seed", "the number that fixes a game's randomness: same seed and rules, same game"],
], [40, 130])


def on_page(canvas, doc):
    if doc.page == 1:
        return
    canvas.saveState()
    canvas.setFont("Body", 7.5)
    canvas.setFillColor(MUTED)
    canvas.drawString(20 * mm, 12 * mm, "EconSim · How the economy works")
    canvas.drawRightString(190 * mm, 12 * mm, str(doc.page))
    canvas.setStrokeColor(RULE)
    canvas.line(20 * mm, 15 * mm, 190 * mm, 15 * mm)
    canvas.restoreState()


doc = Doc(OUT, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=18 * mm, bottomMargin=20 * mm,
          title="EconSim: how the economy works", author="EconSim", subject="Rules, modules and calculations")
doc.multiBuild(story, onFirstPage=on_page, onLaterPages=on_page)
print("wrote", OUT)
