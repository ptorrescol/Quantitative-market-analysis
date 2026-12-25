"""Draw the charts and tables on the results pages from results/*.csv. Standard library only.

    python scripts/make_figures.py
"""
import csv
import re
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "results"
THEMES = {
    "light": dict(surface="#ffffff", ink="#191919", soft="#666666", grid="#e4e4e4", a="#257de0", b="#f47230"),
    "dark": dict(surface="#0d1117", ink="#efefef", soft="#9c9c9c", grid="#2b3138", a="#338ced", b="#e76624"),
}
# Ideas taken from the 1990-2016 results: judged only on the years from 2017.
LATER_ONLY = [("H017", "Net share issuance, every stock counted equally", "1.62 (2017–2025)", "Did not hold on new years"),
              ("H018", "Post-earnings drift, every stock counted equally", "1.04 (2017–2025)", "Did not hold on new years"),
              ("H019", "One edge made of all 16", "−0.39 (2017–2025)", "Did not hold on new years")]
EXAM = {"H023", "H064"}                              # passed every check on 1990-2016, so the locked years were opened
BROKEN = "Broken by a later test"                    # H023: passed the exam too, then failed a stress test
LABEL = {"False": "Too weak", "Decayed": "Faded", "Fragile": "Lost to costs", "Not testable": "Too little data"}
WIDTH, LEFT, RIGHT, ROW = 820, 236, 40, 30


def read(name):
    with open(RESULTS / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


class Chart:
    def __init__(self, theme, lo, hi, step, rows, title, subtitle, unit="", left=LEFT, axis=True):
        self.c, self.lo, self.hi, self.left = THEMES[theme], lo, hi, left
        self.top, self.bottom = 92, 92 + rows * ROW
        self.height = self.bottom + 50
        self.out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {self.height}" role="img" '
                    f'font-family="-apple-system,Segoe UI,Helvetica,Arial,sans-serif" font-size="13">'
                    f'<title>{title}</title>',
                    f'<rect width="{WIDTH}" height="{self.height}" rx="8" fill="{self.c["surface"]}"/>']
        self.text(20, 32, title, size=17, weight=600)
        self.text(20, 54, subtitle, soft=True)
        n = round((hi - lo) / step) if axis else -1
        for i in range(n + 1):
            v = lo + i * step
            self.line(self.x(v), self.top, self.x(v), self.bottom, self.c["soft"] if abs(v) < 1e-9 else self.c["grid"])
            self.text(self.x(v), self.bottom + 20, f"{v:g}".replace("-", "−") + unit, soft=True, anchor="middle")

    def x(self, v):
        return self.left + (v - self.lo) / (self.hi - self.lo) * (WIDTH - self.left - RIGHT)

    def y(self, i):
        return self.top + (i + .5) * ROW

    def text(self, x, y, s, size=13, weight=400, soft=False, anchor="start", color=None):
        self.out.append(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" '
                        f'fill="{color or self.c["soft" if soft else "ink"]}">{escape(s)}</text>')

    def line(self, x1, y1, x2, y2, color, width=1, dash=""):
        self.out.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{color}" '
                        f'stroke-width="{width}"' + (f' stroke-dasharray="{dash}"' if dash else "") + "/>")

    def bar(self, i, v, color):
        """Square at zero, rounded at the value."""
        x0, x1, h = self.x(0), self.x(v), 16
        y, s = self.y(i) - h / 2, 1 if v >= 0 else -1
        r = min(4, abs(x1 - x0))
        self.out.append(f'<path fill="{color}" d="M{x0:.1f} {y}H{x1 - s * r:.1f}Q{x1:.1f} {y} {x1:.1f} {y + r}'
                        f'V{y + h - r}Q{x1:.1f} {y + h} {x1 - s * r:.1f} {y + h}H{x0:.1f}Z"/>')

    def dot(self, x, y, color):
        self.out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{color}" stroke="{self.c["surface"]}" stroke-width="2"/>')

    def save(self, name):
        (RESULTS / "figures" / name).write_text("\n".join(self.out) + "\n</svg>\n", encoding="utf-8")


def verdict(r):
    return BROKEN if r["id"] == "H023" else LABEL[r["verdict"]]


def hurdle_chart(rows, theme):
    c = Chart(theme, -1, 4, 1, len(rows), "No edge reaches the bar",
              "t-statistic of the average monthly return, 1990–2016. An edge needs at least 3.")
    for i, r in enumerate(rows):
        v = float(r["t"])
        c.text(LEFT - 14, c.y(i) + 4, r["edge"], anchor="end")
        c.bar(i, v, c.c["a"])
        if v > 2.5:                                  # inside the bar, clear of the line at 3
            c.text(c.x(v) - 8, c.y(i) + 4, num(v), weight=600, anchor="end", color="#ffffff")
        else:
            c.text(c.x(v) + (7 if v >= 0 else -7), c.y(i) + 4, num(v), anchor="start" if v >= 0 else "end")
    c.line(c.x(3), c.top - 8, c.x(3), c.bottom, c.c["soft"], 1.5, "6 4")
    c.text(c.x(3), c.top - 14, "Needed: t = 3", soft=True, anchor="middle")
    c.save(f"hurdle-{theme}.svg")


def batch_chart(rows, theme, number, title, note):
    c = Chart(theme, -4 if number == 3 else -2, 7, 1, len(rows), title,
              f"t-statistic on 1990–2016 of the {len(rows)} ideas tested on those years. Clearing 3 is only the first check.")
    for i, r in enumerate(rows):
        v, passed = float(r["t"]), r["id"] in EXAM
        name = r["edge"].replace("Monday's open to ", "Monday to ").replace("'s close", "").replace("Technology peers in", "Tech peers in")
        c.text(LEFT - 14, c.y(i) + 4, name, anchor="end", weight=600 if passed else 400)
        c.bar(i, v, c.c["b" if passed else "a"])
        end = max(v, 3) if v > 2.5 else v            # clear of the line at 3
        c.text(c.x(end) + (7 if v >= 0 else -7), c.y(i) + 4, num(v) + (f"  {note}" if passed else ""),
               weight=600 if passed else 400, anchor="start" if v >= 0 else "end")
    c.line(c.x(3), c.top - 8, c.x(3), c.bottom, c.c["soft"], 1.5, "6 4")
    c.text(c.x(3), c.top - 14, "Needed: t = 3", soft=True, anchor="middle")
    c.save(f"hurdle{number}-{theme}.svg")


def periods_chart(rows, theme):
    c = Chart(theme, 0, 1.2, .2, len(rows), "Net operating assets kept working on the locked years",
              "Average return per month before costs. The t-statistic is in brackets.", "%")
    for i, r in enumerate(rows):
        v = float(r["return_pct"])
        c.text(LEFT - 14, c.y(i) + 4, r["label"], anchor="end")
        c.bar(i, v, c.c["b" if r["exam"] == "True" else "a"])
        c.text(c.x(v) + 7, c.y(i) + 4, f"{pct(v)} ({num(r['t'])})")
    c.save(f"noa-{theme}.svg")


def stress_chart(rows, theme):
    """What is left of net operating assets on 2017-2025 in each harder version."""
    c = Chart(theme, 0, 1.2, .2, len(rows), "Take the industries away, and little is left",
              "Net operating assets, average return per month in 2017–2025 before costs. The t-statistic is in brackets.", "%")
    need = float(rows[0]["return_pct"]) / 2
    for i, r in enumerate(rows):
        v = float(r["return_pct"])
        c.text(LEFT - 14, c.y(i) + 4, r["label"], anchor="end")
        c.bar(i, v, c.c["b" if v < need else "a"])
        c.text(c.x(max(v, need)) + 8, c.y(i) + 4, f"{pct(v)} ({num(r['t'])})")
    c.line(c.x(need), c.top - 8, c.x(need), c.bottom, c.c["soft"], 1.5, "6 4")
    c.text(c.x(need), c.top - 14, f"Needed: {need:.2f}%", soft=True, anchor="middle")
    c.save(f"stress-{theme}.svg")


def overview_chart(rows, theme):
    """Every edge as one dot on the t-statistic, for the front page."""
    c = Chart(theme, -3, 7, 1, 10, f"None of {len(rows)} edges stands today",
              "Each dot is one edge. The further right, the harder its 1990–2016 return is to explain by luck.", left=40)
    base, stacks = c.bottom - 14, {}
    for x, kind, label in ((20, "soft", "below the bar"), (140, "a", "strong, then failed a later check"), (376, "b", "reached the locked years, failed in the end")):
        c.dot(x + 6, 78, c.c[kind])
        c.text(x + 18, 82, label)
    c.line(c.x(3), c.top + 14, c.x(3), c.bottom, c.c["soft"], 1.5, "6 4")
    c.text(c.x(3) - 8, c.top + 26, "Needed: t = 3", soft=True, anchor="end")
    for i, r in enumerate(sorted(rows, key=lambda r: float(r["t"]))):
        v, passed = float(r["t"]), r["id"] in EXAM
        spot = int((v + 3) / .25)                    # dots closer than a quarter are stacked
        n = stacks[spot] = stacks.get(spot, 0) + 1
        x, y = c.x(-3 + (spot + .5) * .25), base - (n - 1) * 15
        if v >= 3:
            up = 40 + 28 * (len(rows) - 1 - i)     # one height each, so that the labels do not touch
            c.line(x, y - 8, x, base - up + 5, c.c["grid"])
            c.text(x + 4, base - up + 4, f"{r['edge']} {num(v)}", weight=600 if passed else 400)
        c.dot(x, y, c.c["b" if passed else "a" if v >= 3 else "soft"])
    c.save(f"overview-{theme}.svg")


def periods_figure(theme):
    """How the years are split, for the front page."""
    c = Chart(theme, 1990, 2026, 100, 1, "Three sets of years, used in order",
              "The most recent years stay locked in the code until the final exam.", left=20, axis=False)
    for start, end, color, title, note in ((1990, 2010, "a", "1990–2009", "Is it strong?"), (2010, 2017, "a", "2010–2016", "Does it last?"),
                                           (2017, 2026, "b", "2017–2025, locked", "One final exam")):
        x, w = c.x(start), c.x(end) - c.x(start) - 4
        c.out.append(f'<rect x="{x:.1f}" y="{c.top - 12}" width="{w:.1f}" height="28" rx="4" fill="{c.c[color]}"/>')
        c.text(x, c.top + 40, title, weight=600)
        c.text(x, c.top + 60, note, soft=True)
    c.save(f"periods-{theme}.svg")


def funnel_chart(rows, theme):
    """How many edges are left after each step."""
    def early(r, name):
        return float(r.get(f"{name}_1990_2009_pct") or r.get(f"{name}_early_pct") or r.get(f"{name}_1990_2009") or r.get(f"{name}_early"))
    strong = [r for r in rows if float(r["t"]) >= 3 and early(r, "t") >= 3]
    lasted = [r for r in strong if float(r["return_2010_2016_pct"]) >= early(r, "return") / 2]
    exam = [r for r in lasted if r["id"] in EXAM]
    held = [r for r in exam if verdict(r) == BROKEN]
    steps = [("Tested on 1990–2016", len(rows)), ("Strong enough", len(strong)), ("Still there in 2010–2016", len(lasted)),
             ("Survived costs and stress", len(exam)), ("Held on the locked years", len(held)), ("Survived a last attack", 0)]
    c = Chart(theme, 0, 50, 10, len(steps), "Most edges fail the first step, and none reached the end", "Number of edges left after each step.")
    for i, (name, n) in enumerate(steps):
        c.text(LEFT - 14, c.y(i) + 4, name, anchor="end")
        c.bar(i, n, c.c["b" if i == len(steps) - 1 else "a"])
        c.text(c.x(n) + 8, c.y(i) + 4, str(n), weight=600)
    c.save(f"funnel-{theme}.svg")


def outcomes(rows, files):
    """One line per verdict, for the front page."""
    rows = [(verdict(r), r["id"], r["edge"]) for r in rows] + [(v, i, name) for i, name, _, v in LATER_ONLY]
    table = ["| Outcome | Edges | Which ones |", "|---|---:|---|"]
    for name in (BROKEN, "Lost to costs", "Faded", "Too weak", "Did not hold on new years", "Too little data"):
        hits = sorted((i, e) for v, i, e in rows if v == name)
        table.append(f"| **{name}** | {len(hits)} | " + ", ".join(f"[{e}](hypotheses/{files[i]})" for i, e in hits) + " |")
    return table


def decay_chart(rows, theme):
    rows = sorted(rows, key=lambda r: -float(r["return_1990_2009_pct"]))
    c = Chart(theme, -.5, 3, .5, len(rows), "Most edges earned less after 2009",
              "Average return per month before costs, in the two periods.", "%")
    for x, color, label in ((LEFT, "a", "1990–2009"), (LEFT + 110, "b", "2010–2016")):
        c.dot(x + 6, c.top - 18, c.c[color])
        c.text(x + 18, c.top - 14, label)
    for i, r in enumerate(rows):
        a, b = c.x(float(r["return_1990_2009_pct"])), c.x(float(r["return_2010_2016_pct"]))
        c.text(LEFT - 14, c.y(i) + 4, r["edge"], anchor="end")
        c.line(a, c.y(i), b, c.y(i), c.c["soft"], 2)
        c.dot(a, c.y(i), c.c["a"])
        c.dot(b, c.y(i), c.c["b"])
    c.save(f"decay-{theme}.svg")


def pct(v):
    return f"{float(v):.2f}%".replace("-", "−")


def num(v):
    return f"{float(v):.2f}".replace("-", "−")


def fill(path, name, table):
    """Replace what stands between <!-- name --> and <!-- /name -->."""
    text = path.read_text(encoding="utf-8")
    new, n = re.subn(f"(<!-- {name} -->\n).*?(<!-- /{name} -->)", lambda m: m[1] + "\n".join(table) + "\n" + m[2], text, flags=re.S)
    if n != 1:
        raise SystemExit(f"{path}: marker {name} not found once")
    path.write_text(new, encoding="utf-8")


def main():
    batches = [sorted(read(name), key=lambda r: -float(r["t"]))
               for name in ("scorecard.csv", "scorecard_second_batch.csv", "scorecard_third_batch.csv")]
    draw_charts(*batches)
    write_tables(*batches)


def draw_charts(first, second, third):
    everything = first + second + third
    for theme in THEMES:
        hurdle_chart(first, theme)
        decay_chart(first, theme)
        batch_chart(second, theme, 2, "One new idea passed, until a later test broke it", "passed, broken later")
        batch_chart(third, theme, 3, "Three ideas cleared the first bar, none passed", "failed the exam")
        overview_chart(everything, theme)
        funnel_chart(everything, theme)
        periods_figure(theme)
        periods_chart(read("net_operating_assets.csv"), theme)
        stress_chart(read("net_operating_assets_stress.csv"), theme)


def write_tables(rows, second, third):
    files = {p.name[:4]: p.name for p in (ROOT / "hypotheses").glob("H[0-9]*.md")}
    def link(r, base):
        return f"[{r['edge']}]({base}{files[r['id']]})"

    fill(ROOT / "README.md", "outcomes", outcomes(rows + second + third, files))
    fill(RESULTS / "FIRST_BATCH.md", "edges", [
        "| Edge | 1990–2016 | 1990–2009 | 2010–2016 | Alpha | After costs | Verdict |", "|---|" + "---:|" * 5 + "---|"] + [
        f"| {link(r, '../hypotheses/')} | " + " | ".join(
            f"{pct(r[a])} ({num(r[b])})" for a, b in (("return_pct", "t"), ("return_1990_2009_pct", "t_1990_2009"),
                                                      ("return_2010_2016_pct", "t_2010_2016"), ("alpha_pct", "alpha_t"),
                                                      ("net_investable_pct", "net_investable_t"))) + f" | {verdict(r)} |"
        for r in rows])
    names = {"MKT": "Market", "SMB": "Size", "HML": "Value", "RMW": "Profitability", "CMA": "Investment", "MOM": "Momentum",
             "STREV": "Short-term reversal"}
    fill(RESULTS / "FIRST_BATCH.md", "factors", ["| Factor | Correlation | Ours | Published | Gap | Result |", "|---|" + "---:|" * 4 + "---|"] + [
        f"| {names[r['factor']]} | {float(r['corr']):.3f} | {pct(r['ours_pct'])} | {pct(r['published_pct'])} | "
        + f"{float(r['diff_pct']):+.3f}%".replace("-", "−") + f" | {'pass' if r['pass'] == 'True' else 'missed'} |" for r in read("factor_check.csv")])
    fill(ROOT / "hypotheses" / "README.md", "index", ["| ID | Edge | t, 1990–2016 | Verdict |", "|---|---|---:|---|"] + [
        f"| {r['id']} | {link(r, '')} | {num(r['t'])} | {verdict(r)} |" for r in sorted(rows, key=lambda r: r["id"])])
    batch_tables(second, "SECOND_BATCH.md", "index2", LATER_ONLY, files, link)
    batch_tables(third, "THIRD_BATCH.md", "index3", [], files, link)


def batch_tables(rows, page, index, later, files, link):
    def value(r, a, b):
        daily = r["id"] in ("H021", "H035") and a not in ("alpha_pct", "net_investable_pct")
        v = f"{float(r[a]):.3f}%".replace("-", "−") + " a day" if daily else pct(r[a])
        return f"{v} ({num(r[b])})"

    fill(RESULTS / page, "edges", [
        "| Edge | To 2016 | To 2009 | 2010–2016 | Alpha | After costs | Verdict |", "|---|" + "---:|" * 5 + "---|"] + [
        f"| {link(r, '../hypotheses/')} | " + " | ".join(
            value(r, a, b) for a, b in (("return_pct", "t"), ("return_early_pct", "t_early"), ("return_2010_2016_pct", "t_2010_2016"),
                                        ("alpha_pct", "alpha_t"), ("net_investable_pct", "net_investable_t")))
        + f" | {verdict(r)} |" for r in rows])
    fill(ROOT / "hypotheses" / "README.md", index, ["| ID | Edge | t, to 2016 | Verdict |", "|---|---|---:|---|"] + [
        f"| {i} | [{name}]({files[i]}) | {t} | {v} |" for i, name, t, v in later] + [
        f"| {r['id']} | {link(r, '')} | {num(r['t'])} | {verdict(r)} |" for r in sorted(rows, key=lambda r: r["id"])])


if __name__ == "__main__":
    main()
