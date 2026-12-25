"""Draw the pictures on the page about the signals built from scratch. Standard library only.

    python scripts/make_pictures.py

The satellite pictures in results/figures/images are cut from Landsat images (U.S. Geological Survey, public domain).
"""
import base64
from datetime import date

from make_figures import RESULTS, THEMES, WIDTH, Chart, read

IDLE = {"Granite City": ("2016-01-01", "2018-05-31"), "Ashland": ("2016-01-01", "2021-12-31"),
        "Great Lakes": ("2020-05-01", "2021-12-31"), "Fairfield": ("2015-12-01", "2020-09-30")}
MILLS = [("Granite City", "shutdown seen"), ("Ashland", "shutdown seen"), ("Great Lakes", "shutdown seen"),
         ("Fairfield", "shutdown missed"), ("Gary", "kept running"), ("Burns Harbor", "kept running")]
GAP, PANEL = 14, 383                                 # two pictures side by side


class Picture(Chart):
    """A chart of free height without an axis of its own."""

    def __init__(self, theme, height, title, subtitle):
        super().__init__(theme, 0, 1, 1, (height - 142) / 30, title, subtitle, axis=False)

    def image(self, name, x, y, width, height):
        data = base64.b64encode((RESULTS / "figures" / "images" / name).read_bytes()).decode()
        kind = "png" if name.endswith("png") else "jpeg"
        self.out.append(f'<image x="{x:.1f}" y="{y:.1f}" width="{width}" height="{height}" preserveAspectRatio="xMidYMid slice" '
                        f'href="data:image/{kind};base64,{data}"/>')

    def area(self, x, y, width, height, color):
        self.out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" fill="{color}"/>')

    def path(self, points, color):
        self.out.append(f'<polyline fill="none" stroke="{color}" stroke-width="2" stroke-linejoin="round" points="'
                        + " ".join(f"{x:.1f},{y:.1f}" for x, y in points) + '"/>')

    def pair(self, y, left, right, height=254):
        """Two pictures with a heading and a line of text above each."""
        for x, (name, heading, text) in zip((20, 20 + PANEL + GAP), (left, right)):
            self.text(x, y, heading, weight=600)
            self.text(x, y + 18, text, soft=True)
            self.image(name, x, y + 28, PANEL, height)


def heat_picture(theme):
    c = Picture(theme, 732, "The heat of a steel mill, seen from space",
                "Landsat satellites, more than 700 km up. Bright yellow is hottest.")
    c.pair(88, ("burns_harbor.jpg", "Burns Harbor, Indiana", "What the eye sees, June 2014"),
           ("burns_harbor_heat.jpg", "The same mill in heat", "Middle value of 31 cold-season images, 2013–2021"))
    c.pair(410, ("granite_city_running.jpg", "Granite City, Illinois, at work", "34 cold-season images with the furnaces running"),
           ("granite_city_idle.jpg", "The same mill, blast furnaces idle", "16 cold-season images, January 2016 to May 2018"))
    c.save(f"heat-from-space-{theme}.svg")


def years(text):
    d = date.fromisoformat(text)
    return d.year + (d.timetuple().tm_yday - 1) / 365.25


def mills_chart(rows, theme):
    c = Picture(theme, 520, "Three of four shutdowns show up in the heat",
                "Degrees Celsius above the surroundings, seasons removed. One dot per clear image. Shaded: furnaces idle.")
    width, height = 236, 160
    for k, (mill, note) in enumerate(MILLS):
        left, top = 38 + k % 3 * (width + 22), 104 + k // 3 * 212

        def x(t):
            return left + (t - 2015) / 7 * width

        def y(v):
            return top + height - v / 20 * height
        if mill in IDLE:
            a, b = (years(s) for s in IDLE[mill])
            c.area(x(a), top, x(b) - x(a), height, c.c["grid"])
        c.text(left, top - 10, mill, weight=600)
        c.text(left + width, top - 10, note, soft=True, anchor="end")
        for v in (0, 5, 10, 15):
            c.line(left, y(v), left + width, y(v), c.c["soft"] if v == 0 else c.c["grid"])
            if k % 3 == 0:
                c.text(left - 8, y(v) + 4, str(v), soft=True, anchor="end", size=12)
        for year in (2015, 2017, 2019, 2021):
            c.text(x(year), top + height + 18, str(year), soft=True, anchor="middle", size=12)
        for r in rows:
            if r["mill"] == mill:
                c.out.append(f'<circle cx="{x(years(r["date"])):.1f}" cy="{y(float(r["degrees_c"])):.1f}" r="3.2" fill="{c.c["a"]}"/>')
    c.save(f"steel-mills-{theme}.svg")


def check_chart(rows, theme):
    c = Chart(theme, -3, 6, 1, len(rows) + 1, "The heat follows real output, and only in the right year",
              "t-statistic of the link between a factory's heat and the output it reports, 1992–2016. Factories not seen before.")
    i = 0
    for group in ("all", "industry", "placebo"):
        for r in (r for r in rows if r["group"] == group):
            v = float(r["t"])
            c.text(c.left - 14, c.y(i) + 4, r["label"], anchor="end", weight=600 if group == "all" else 400)
            c.bar(i, v, c.c["b" if group == "placebo" else "a"])
            c.text(c.x(v) + (7 if v >= 0 else -7), c.y(i) + 4, f"{v:.1f}".replace("-", "−"), anchor="start" if v >= 0 else "end")
            i += 1
        if group == "industry":
            c.text(c.x(0) + 8, c.y(i) + 4, "Wrong year on purpose: there should be nothing here", soft=True)
            i += 1
    c.save(f"heat-check-{theme}.svg")


def construction_picture(theme):
    c = Picture(theme, 412, "A factory appears in the forest",
                "Blue Springs, Mississippi: the site of a car factory of Toyota, seen by Landsat 5.")
    c.pair(88, ("blue_springs_2005.jpg", "September 2005", "Bare or built within 900 m: 10 hectares"),
           ("blue_springs_2011.jpg", "August 2011", "168 hectares, the year the factory opened"))
    c.save(f"construction-{theme}.svg")


def oil_chart(rows, theme):
    c = Picture(theme, 400, "Tank shadows follow the oil at Cushing, but not week by week",
                "Crude oil stored at Cushing, Oklahoma, in million barrels")
    left, right, top, bottom = 46, WIDTH - 24, 84, 340

    def x(t):
        return left + (t - 2017.5) / 9.5 * (right - left)

    def y(v):
        return bottom - v / 70 * (bottom - top)
    for v in range(0, 71, 10):
        c.line(left, y(v), right, y(v), c.c["soft"] if v == 0 else c.c["grid"])
        c.text(left - 8, y(v) + 4, str(v), soft=True, anchor="end")
    for year in range(2018, 2027):
        c.text(x(year), bottom + 20, str(year), soft=True, anchor="middle")
    c.line(x(2022), top, x(2022), bottom, c.c["soft"], 1.5, "6 4")
    c.text(x(2022) - 8, top + 12, "scaled to the official figure", soft=True, anchor="end")
    c.text(x(2022) + 8, top + 12, "left alone after this", soft=True)
    for column, color in (("official", "a"), ("from_shadows", "b")):
        c.path([(x(years(r["week"])), y(float(r[column]))) for r in rows], c.c[color])
    for at, label, color in ((left, "Official figure (EIA)", "a"), (left + 180, "Read from tank shadows", "b")):
        c.area(at, bottom + 37, 18, 4, c.c[color])
        c.text(at + 26, bottom + 43, label)
    c.save(f"oil-tanks-{theme}.svg")


if __name__ == "__main__":
    for theme in THEMES:
        heat_picture(theme)
        mills_chart(read("steel_mills.csv"), theme)
        check_chart(read("heat_check.csv"), theme)
        construction_picture(theme)
        oil_chart(read("oil_tanks.csv"), theme)
