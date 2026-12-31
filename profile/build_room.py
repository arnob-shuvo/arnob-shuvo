"""Builds profile/cards/room-v2.svg, the small animated room at the top of the README.

  window   the weather in Dhaka right now, with a morning, day, evening or night sky
  monitor  my latest commits in public repositories
  shelf    one book for each language in my public repositories
  cat      asleep, always

The workflow in .github/workflows/room.yml runs this every three hours.
Run by hand:  GITHUB_TOKEN=<token> python profile/build_room.py arnob-shuvo
"""
import datetime as D
import json
import os
import pathlib
import random
import sys
import textwrap
import urllib.request
from xml.sax.saxutils import escape

OUT = pathlib.Path(__file__).parent / "cards" / "room-v2.svg"
SIGN = "SHUVO"
CITY, LAT, LON = "Dhaka", 23.81, 90.41
DHAKA = D.timezone(D.timedelta(hours=6))
BOOK = {"Jupyter Notebook": ("Jupyter", "#e8833a"), "Python": ("Python", "#3f7fb5"),
        "HTML": ("HTML", "#d9532f"), "Dart": ("Dart", "#1fa3a0"),
        "TypeScript": ("TypeScript", "#3566b8"), "JavaScript": ("JavaScript", "#d8b52c"),
        "CSS": ("CSS", "#7a55b0"), "C++": ("C++", "#c94f7c"), "C": ("C", "#7b8794"),
        "Java": ("Java", "#a8662a"), "PHP": ("PHP", "#6670b0")}
SPARE = ["#5f9e56", "#b0506a", "#8a6fc0", "#b98a3c"]


# ---------- data ----------
def get(url):
    head = {"User-Agent": "arnob-shuvo-readme-room github.com/arnob-shuvo"}
    if url.startswith("https://api.github.com/") and os.environ.get("GITHUB_TOKEN"):
        head["Authorization"] = "Bearer " + os.environ["GITHUB_TOKEN"]
    with urllib.request.urlopen(urllib.request.Request(url, headers=head), timeout=30) as r:
        return json.load(r)


def github(login):
    """Return (latest commits, languages by size), from public repositories only."""
    api = "https://api.github.com"
    repos = [r for r in get(f"{api}/users/{login}/repos?per_page=100&sort=pushed")
             if not r["fork"] and not r["private"]]
    size, commits = {}, []
    for r in repos:
        for lang, n in get(f"{api}/repos/{login}/{r['name']}/languages").items():
            size[lang] = size.get(lang, 0) + n
    for r in repos[:6]:
        for c in get(f"{api}/repos/{login}/{r['name']}/commits?per_page=30"):
            who, title = c["commit"]["author"], c["commit"]["message"].split("\n")[0]
            if "[bot]" not in who["name"] and not title.startswith("Merge "):
                commits.append((who["date"], r["name"], title))
    langs = [k for k, n in sorted(size.items(), key=lambda x: -x[1]) if n >= 1000]
    return sorted(commits, reverse=True)[:8], langs[:7]


def haze():
    """True when the air is full of fine dust, as on many winter days in Dhaka."""
    try:
        c = get("https://air-quality-api.open-meteo.com/v1/air-quality"
                f"?latitude={LAT}&longitude={LON}&current=pm2_5")["current"]
        print("pm2.5:", c["pm2_5"])
        return c["pm2_5"] >= 125            # "very unhealthy" on the US scale
    except Exception as e:
        print("air quality:", e)
        return False


def weather():
    """Return (kind, temperature), or (None, None) if both services are down."""
    try:
        c = get("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
                "&current=temperature_2m,weather_code" % (LAT, LON))["current"]
        w = c["weather_code"]
        kind = ("clear" if w <= 1 else "cloudy" if w <= 3 else "fog" if w <= 48
                else "storm" if w >= 95 else "rain")
        return kind, round(c["temperature_2m"])
    except Exception as e:
        print("open-meteo:", e)
    try:
        t = get("https://api.met.no/weatherapi/locationforecast/2.0/compact"
                f"?lat={LAT}&lon={LON}")["properties"]["timeseries"][0]["data"]
        s = t["next_1_hours"]["summary"]["symbol_code"]
        kind = ("storm" if "thunder" in s else "rain" if "rain" in s or "sleet" in s
                else "fog" if "fog" in s else "cloudy" if "cloudy" in s and "partly" not in s
                else "clear")
        return kind, round(t["instant"]["details"]["air_temperature"])
    except Exception as e:
        print("met.no:", e)
    return None, None


# ---------- drawing ----------
def rect(x, y, w, h, c, r=0, more=""):
    return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="{r:g}" fill="{c}"{more}/>'


def circle(x, y, r, c, more=""):
    return f'<circle cx="{x:g}" cy="{y:g}" r="{r:g}" fill="{c}"{more}/>'


def path(d, c="none", stroke=None, w=2, more=""):
    s = f' stroke="{stroke}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"' if stroke else ""
    return f'<path d="{d}" fill="{c}"{s}{more}/>'


def gradient(name, stops, across=False):
    end = 'x2="1" y2="0"' if across else 'x2="0" y2="1"'
    n = len(stops) - 1
    return (f'<linearGradient id="{name}" x1="0" y1="0" {end}>'
            + "".join(f'<stop offset="{i/n:.2f}" stop-color="{c}"/>' for i, c in enumerate(stops)) + "</linearGradient>")


LETTERS = {"S": "M24 7C20-1 3 0 3 9.5C3 20 24 15 24 26.5C24 37 6 38 2 29", "H": "M3 1V35M23 1V35M3 18H23",
           "U": "M3 1V22C3 39 23 39 23 22V1", "V": "M2 1L13 35L24 1", "O": "M13 1C-2 1-2 35 13 35C28 35 28 1 13 1Z"}


def window(kind, temp, hour):
    phase = ("night" if hour < 5 or hour >= 19 else "dawn" if hour < 7
             else "dusk" if hour >= 17 else "day")
    night = phase == "night"
    sky = {"night": ["#0a1230", "#16255a", "#2b4080"], "dawn": ["#4a5a94", "#c98fa0", "#f9cf97"],
           "day": ["#3a93d4", "#7cc0ea", "#c4e6f7"], "dusk": ["#35296a", "#c0526a", "#f9a350"]}[phase]
    grey = kind in ("cloudy", "rain", "storm", "fog")
    if grey:
        sky = ["#121826", "#1f2939", "#2f3b4e"] if night else ["#66768a", "#8c9aa8", "#b6c0c9"]
    o = ["<defs>" + gradient("sky", sky) + "</defs>", rect(28, 49, 194, 182, "url(#wood)", 7),
         '<g clip-path="url(#win)">', rect(40, 60, 170, 160, "url(#sky)")]
    rnd = random.Random(7)
    if night and not grey:
        o += [circle(rnd.randint(46, 204), rnd.randint(64, 142), rnd.choice([.9, 1.2, 1.7]), "#eef2ff",
                     f' class="tw" style="animation-delay:-{i*.7:.1f}s"') for i in range(20)]
        o += [circle(170, 92, 24, "#f3ecd0", ' opacity=".13"'), circle(170, 92, 15, "#f6efd6"), circle(165, 88, 3, "#ddd3ae"),
              circle(175, 95, 4, "#ddd3ae"), circle(168, 99, 2, "#ddd3ae")]
        o.append('<g class="shoot">' + path("M192 68L212 58", stroke="#fff", w=2) + "</g>")
    elif not grey:
        cx, cy = (168, 96) if phase == "day" else (168, 142)
        at = f' style="transform-origin:{cx}px {cy}px"'
        o.append(circle(cx, cy, 34, "#fff0b0", ' class="glow"' + at))
        o.append(f'<g class="rays"{at} stroke="#ffe08a" stroke-width="3.5" stroke-linecap="round">' + "".join(
            f'<path d="M{cx} {cy-24}v{-9 if a % 60 else -6}" transform="rotate({a} {cx} {cy})"/>' for a in range(0, 360, 30)) + "</g>")
        o.append(circle(cx, cy, 17, "#ffdf80"))
    if kind and kind != "fog":
        c = ("#46526a" if night else "#dfe5ea") if grey else ("#35487c" if night else "#ffffff")
        cloud = "M12 30C-3 30-2 13 12 14C13 1 34-3 39 9C50 2 62 12 57 20C68 21 66 30 57 30Z"
        for i, (y, t, z) in enumerate([(72, 60, 1), (98, 84, .8), (64, 72, .7), (86, 96, 1.1)][:4 if grey else 1]):
            o.append(f'<g class="cl" style="animation-duration:{t}s;animation-delay:-{t*(.25+i*.22):.0f}s">'
                     f'<path transform="translate(0 {y}) scale({z})" d="{cloud}" fill="{c}" opacity="{.85 if night else .94}"/></g>')
    # the city
    far, near = ("#1a2a52", "#0b1430") if night else ("#8294aa", "#4b5c74")
    if phase == "dusk" and not grey:
        far, near = "#7a4668", "#3b2a4c"
    for x, w, h in [(40, 30, 55), (70, 25, 75), (104, 30, 60), (140, 20, 85), (164, 46, 50)]:
        o.append(rect(x, 220-h, w, h+5, far, 2))
    o.append(path("M150 136V122", stroke=far, w=2))
    for x, w, h in [(38, 24, 32), (60, 32, 46), (94, 22, 36), (118, 36, 52), (156, 28, 32), (185, 28, 44)]:
        o.append(rect(x, 220-h, w, h+5, near, 2))
        if phase in ("night", "dusk"):
            o += [rect(x+a, 220-b, 4, 5, "#ffcf6b", 1) for a in range(5, w-6, 9) for b in range(12, h-4, 10) if rnd.random() < .55]
    if kind in ("rain", "storm"):
        spots = [(rnd.randint(42, 216), rnd.randint(-110, -6)) for _ in range(26)]
        drops = "".join(f"M{x} {y+k}l-2 11" for x, y in spots for k in (0, 110, 220, 330))  # repeats, so the loop is seamless
        o.append('<g class="rain">' + path(drops, stroke="#b9defa", w=1.6, more=' opacity=".8"') + "</g>")
    if kind == "storm":
        o.append('<g class="flash">' + rect(40, 60, 170, 160, "#fff", 0, ' opacity=".55"')
                 + path("M104 78L90 116H102L94 148L120 106H107L116 78Z", "#fff2a8") + "</g>")
    if kind in ("fog", "haze"):
        c, a = ("#dbe2e8", .5) if kind == "fog" else ("#6b5a4a" if night else "#dcb983", .42)
        if night and kind == "fog":
            c = "#8996a8"
        o.append(rect(40, 60, 170, 160, c, 0, f' opacity="{a*.75:.2f}"'))
        o += [f'<ellipse cx="125" cy="{y}" rx="150" ry="13" fill="{c}" opacity="{a}" class="fog" style="animation-delay:-{i*7}s"/>'
              for i, y in enumerate((118, 150, 180, 206))]
    if kind == "haze":                      # drifting specks of dust
        o += [circle(rnd.randint(42, 200), rnd.randint(75, 212), 1.5, "#fff0d2", f' class="dust" style="animation-delay:-{i*.5}s"') for i in range(22)]
    o += [path("M52 60H86L48 142H40V84Z", "#fff", more=' opacity=".07"'), "</g>",
          rect(122, 60, 6, 160, "url(#wood)"), rect(40, 135, 170, 6, "url(#wood)"),
          rect(18, 219, 214, 13, "url(#wood)", 5), rect(24, 232, 202, 4, "#000", 2, ' opacity=".22"')]
    name = {"clear": "clear", "cloudy": "cloudy", "fog": "foggy", "haze": "hazy", "rain": "rain", "storm": "thunder"}.get(kind)
    label = f"{CITY}, {temp}°C, {name}" if name else CITY
    o.append(f'<text x="125" y="256" text-anchor="middle" font-size="16" font-weight="600" fill="#e3eef0">{label}</text>')
    return "".join(o), label


def monitor(commits):
    line, rows = 67, []
    def cut(s, n): return escape(s if len(s) <= n else s[:n-1].rstrip() + "…")
    def two_lines(s):
        t = textwrap.wrap(s, 32) or [""]
        return [escape(t[0])] + ([cut(" ".join(t[1:]), 32)] if t[1:] else [])
    for i, (when, repo, title) in enumerate(commits * 2):
        day = D.datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone(DHAKA)
        y = 108 + i*line
        rows.append(f'<text x="293" y="{y}" font-size="12" fill="#56d3e8">{cut(repo, 28)}</text>'
                    f'<text x="547" y="{y}" font-size="12" fill="#8ba3af" text-anchor="end">{day:%b} {day.day}</text>'
                    + "".join(f'<text x="293" y="{y+18+k*17}" font-size="13" fill="#e9f6f8">{t}</text>'
                              for k, t in enumerate(two_lines(title))))
    n = len(commits)
    stops = "".join(f"{100*i/n:.2f}%,{100*(i+.8)/n:.2f}%{{transform:translateY({-i*line}px)}}" for i in range(n))
    css = f"@keyframes scr{{{stops}100%{{transform:translateY({-n*line}px)}}}}.scr{{animation:scr {n*3}s ease-in-out infinite}}"
    return css, (path("M400 236H440L446 258H394Z", "#1a242b") + rect(374, 254, 92, 6, "#2c3a44", 3)
                 + rect(273, 78, 294, 162, "#0a0f14", 11) + rect(274, 79, 292, 160, "none", 10, ' stroke="#3b4c57" stroke-width="1.5"')
                 + rect(283, 88, 274, 139, "url(#screen)", 5)
                 + f'<g clip-path="url(#scrn)"><g class="scr" font-family="ui-monospace,Consolas,Menlo,monospace">{"".join(rows)}</g></g>'
                 + circle(420, 233, 2.4, "#56d364", ' class="led"'))


def leaves(x, y, size, angles):
    """A bunch of leaves growing from (x, y)."""
    return "".join(f'<path transform="translate({x} {y}) rotate({a}) scale({size*k:.2f})" d="M0 0C-9-14-8-34 0-46C8-34 9-14 0 0Z" fill="{c}"/>'
                   for a, k, c in angles)


def shelf(langs):
    o = []
    for y in (205, 295):
        o += [rect(625, y, 190, 10, "url(#wood)", 3), rect(632, y+10, 176, 5, "#000", 2, ' opacity=".2"')]
    x = 636
    for i, lang in enumerate(langs):
        name, col = BOOK.get(lang, (lang[:10], SPARE[i % len(SPARE)]))
        h = [86, 80, 89, 82][i % 4]
        o += [rect(x, 205-h, 23, h, col, 3), rect(x+2, 207-h, 3, h-4, "#fff", 1.5, ' opacity=".25"'),
              rect(x, 211-h, 23, 2, "#fff", 0, ' opacity=".6"'), rect(x, 197, 23, 2, "#fff", 0, ' opacity=".6"'),
              f'<text transform="translate({x+16.5:g} 193) rotate(-90)" font-size="12" font-weight="700" fill="#fff">{escape(name)}</text>']
        x += 24.5
    # a rickshaw
    ink = "#b9c7cf"
    for wx in (650, 702):
        o += [circle(wx, 283, 11, "none", ' stroke="#10181d" stroke-width="3"'), circle(wx, 283, 2, ink),
              path("".join(f"M{wx} 283l{a} {b}" for a, b in ((9, 0), (-9, 0), (0, 9), (0, -9), (6, 6), (-6, -6), (6, -6), (-6, 6))), stroke="#7d8c95", w=.8)]
    o += [path("M650 283L656 256M651 259L661 254M656 262L672 281H702M672 281L669 262M657 264L669 266", stroke=ink, w=2.4),
          rect(663, 258, 13, 4, "#10181d", 2), path("M682 262H715L711 277H684Z", "#2f8f5b"), path("M683 269H713", stroke="#f6c544", w=2.5),
          rect(682, 256, 32, 7, "#2a5fa8", 3), path("M683 246C682 232 696 226 707 229C718 233 720 247 716 260H708C710 251 706 246 698 246Z", "#d8344f"),
          path("M687 243C689 236 697 232 705 234M712 256C714 247 713 240 709 236", stroke="#f6c544", w=1.8)]
    # little plant
    o += [leaves(767, 277, .62, [(-62, .8, "#3c9153"), (62, .8, "#3c9153"), (-34, 1, "#4fae62"), (34, 1, "#4fae62"), (0, 1.1, "#66c578")]),
          path("M753 275H781L777 295H757Z", "#c9693f"), rect(750, 272, 34, 6, "#dc7d50", 3)]
    return "".join(o)


def retina():
    """A framed fundus photo, because my thesis is about diabetic retinopathy."""
    vein = "M738 53C730 43 718 36 704 38M738 53C731 65 719 73 705 71M738 54C746 45 747 36 744 29M738 56C746 63 747 72 743 80M722 41C716 34 712 32 708 31M721 68C715 75 713 77 709 78"
    return (rect(683, 18, 80, 80, "#000", 4, ' opacity=".25"') + rect(680, 14, 80, 80, "#c79a4b", 5) + rect(686, 20, 68, 68, "#08080a", 3)
            + circle(720, 54, 31, "url(#eye)") + f'<g clip-path="url(#disc)">{path(vein, stroke="#8a1a17", w=1.7)}</g>'
            + circle(738, 54, 5.5, "#ffe9ae") + circle(711, 55, 5, "#6e210f", ' opacity=".6"')
            + "".join(circle(x, y, r, "#fff0b0") for x, y, r in ((705, 46, 1.3), (716, 64, 1.5), (721, 60, 1), (701, 61, 1)))
            + path("M686 34L704 20H718L686 46Z", "#fff", more=' opacity=".1"'))


def cat():
    fur, dark, lines = "#949ca6", "#666e78", "#23282d"
    return ('<g class="cat">' + path("M684 386C676 352 712 332 746 334C784 336 804 362 794 386Z", fur)
            + path("M740 335C737 343 738 349 741 354M756 336C754 345 756 352 760 357M772 342C771 350 774 357 778 361", stroke=dark, w=4.5)
            + path("M792 376C796 392 760 390 722 387", stroke=dark, w=13) + path("M790 375C792 388 760 387 732 385", stroke=fur, w=9)
            + path("M724 386.5C720 386 717 386 713 385", stroke="#f4f4f1", w=11)
            + path("M680 356L679 336L696 345ZM708 344L724 334L724 355Z", fur, fur, 4) + path("M683 350L682.5 341L691 346ZM712 346L720 341L720 351Z", "#f0a3b0")
            + '<ellipse cx="702" cy="363" rx="25" ry="20" fill="' + fur + '"/>' + path("M697 345V351M702 344V351M707 345V351", stroke=dark, w=2.6)
            + '<ellipse cx="701" cy="372" rx="12" ry="8.5" fill="#f4f4f1"/>'
            + path("M686 361C688 365 693 365 695 361M708 361C710 365 715 365 717 361", stroke=lines, w=2)
            + path("M698.5 367H704L701.2 370.5Z", "#ee8398", "#ee8398", 1) + path("M701.2 371C701 374.5 697 375 696 373M701.2 371C701.5 374.5 705.5 375 706.5 373", stroke=lines, w=1.3)
            + path("M688 370L675 368M688 373L676 375M714 370L727 368M714 373L726 375", stroke="#e6eaee", w=1) + "</g>")


def build(commits, langs, kind, temp, now):
    view, label = window(kind, temp, now.hour)
    css, screen = monitor(commits)
    o = [rect(0, 0, 840, 325, "url(#wall)")]
    o += [rect(x, 0, 3, 312, "#fff", 0, ' opacity=".035"') for x in range(20, 840, 40)]          # wallpaper
    o += [rect(0, 320, 840, 120, "url(#floor)"), rect(0, 309, 840, 12, "#0f3038"), rect(0, 309, 840, 1.5, "#2d636d"), rect(0, 321, 840, 5, "#000", 0, ' opacity=".18"')]
    seams = "".join(f"M0 {y}H840" for y in (346, 376, 408)) + "".join(
        f"M{x} {y}V{y2}" for j, (y, y2) in enumerate(((321, 346), (346, 376), (376, 408), (408, 440))) for x in range(60 + 95*(j % 2), 840, 190))
    o += [path(seams, stroke="#4f2f18", w=1.5, more=' opacity=".7"'), view]
    # name in lights
    word = "".join(f'<path transform="translate({420 - (len(SIGN)*38-12)/2 + i*38:g} 22)" d="{LETTERS[ch]}"/>' for i, ch in enumerate(SIGN))
    o.append('<g class="neon" fill="none" stroke-linecap="round" stroke-linejoin="round">' + "".join(
        f'<g stroke="{c}" stroke-width="{w}" opacity="{a}">{word}</g>' for c, w, a in
        (("#ff4fa0", 18, .08), ("#ff4fa0", 12, .14), ("#ff5fa8", 7, .55), ("#ffe3f0", 3, 1))) + "</g>")
    o += [retina(), shelf(langs)]
    # rug
    o += [f'<ellipse cx="420" cy="{y}" rx="{rx}" ry="{ry}" fill="{c}"/>' for y, rx, ry, c in
          ((404, 198, 28, "#3a2010"), (401, 198, 28, "#a5384a"), (401, 184, 24, "#f2c879"), (401, 180, 23, "#c9546a"), (401, 146, 16, "#a5384a"))]
    # desk
    o += ['<circle cx="420" cy="160" r="230" fill="url(#lit)"/>',
          path("M250 270H268L264 392H254ZM572 270H590L586 392H576Z", "#5b3820"), rect(488, 270, 88, 76, "#6f4628", 4)]
    for y in (277, 311):
        o += [rect(494, y, 76, 29, "#8a5a37", 4), rect(521, y+12, 22, 5, "#e8bd66", 2.5)]
    o += [rect(235, 259, 370, 13, "url(#wood)", 5), rect(246, 272, 348, 5, "#000", 2, ' opacity=".25"'), screen]
    # computer
    o += [rect(282, 306, 56, 84, "#10181d", 6), rect(287, 311, 46, 74, "#1d2a32", 4), circle(310, 340, 15, "#0c1317"),
          circle(310, 340, 13, "none", ' stroke="#22c1dc" stroke-width="2" class="led"'),
          path("".join(f"M310 340L{310+a} {340+b}" for a, b in ((0, -9), (8, 5), (-8, 5))), stroke="#3a4c57", w=3.5), circle(310, 340, 3, "#3a4c57"),
          path("M296 368H324M296 375H324", stroke="#0c1317", w=2.5)]
    # tea
    o += [circle(597, 246, 6, "none", ' stroke="#e9eef0" stroke-width="3.5"'), path("M572 236H597V250C597 256 593 259 589 259H580C576 259 572 256 572 250Z", "#f1f4f5"),
          '<ellipse cx="584.5" cy="236.5" rx="12.5" ry="3" fill="#a8602c"/>', path("M577 249H592", stroke="#d8344f", w=2)]
    o += [path(f"M{x} 230C{x-5} 224 {x+5} 219 {x} 212", stroke="#fff", w=2, more=f' class="steam" style="animation-delay:-{i*1.3}s"') for i, x in enumerate((580, 589))]
    # floor plant under the window
    o += ['<ellipse cx="103" cy="352" rx="34" ry="5" fill="#000" opacity=".25"/>',
          leaves(102, 326, 1, [(-78, .85, "#2f7d45"), (78, .85, "#2f7d45"), (-52, 1.05, "#3c9153"), (52, 1.05, "#3c9153"), (-26, 1.2, "#4fae62"), (26, 1.2, "#4fae62"), (0, 1.25, "#66c578")]),
          path("M83 322H121L115 351H89Z", "#e3d5b8"), path("M108 322H121L115 351H106Z", "#c4b28c"), rect(79, 317, 46, 8, "#f0e4ca", 4)]
    # cat on a cushion
    o += ['<ellipse cx="735" cy="410" rx="84" ry="7" fill="#000" opacity=".25"/>', rect(655, 381, 160, 29, "#3566a0", 14), rect(655, 379, 160, 22, "#4d83c4", 11),
          path("M672 384C705 381 765 381 798 384", stroke="#7aa8de", w=2), cat()]
    for i in range(3):
        o.append(f'<text class="z" style="animation-delay:{i*1.4}s" x="{668-i*7}" y="328" font-size="{14+i*3}" font-weight="700" fill="#fff">z</text>')
    say = f"My room. Window: {label}. Monitor: latest commits, newest “{commits[0][2]}”. Books: {', '.join(langs)}. A cat is asleep."
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 440" width="840" height="440" role="img" aria-label="{escape(say, {'"': "&quot;"})}" font-family="-apple-system,'Segoe UI',Helvetica,Arial,sans-serif">
<style>{css}
@keyframes tw{{50%{{opacity:.2}}}}.tw{{animation:tw 4s ease-in-out infinite}}
@keyframes cl{{from{{transform:translateX(-35px)}}to{{transform:translateX(215px)}}}}.cl{{animation:cl 60s linear infinite}}
@keyframes rain{{to{{transform:translateY(110px)}}}}.rain{{animation:rain .7s linear infinite}}
@keyframes flash{{0%,92%,95%,100%{{opacity:0}}93%,96%{{opacity:1}}}}.flash{{opacity:0;animation:flash 9s linear infinite}}
@keyframes fog{{50%{{transform:translateX(45px)}}}}.fog{{animation:fog 30s ease-in-out infinite}}
@keyframes rays{{to{{transform:rotate(360deg)}}}}.rays{{animation:rays 40s linear infinite}}
@keyframes glow{{50%{{transform:scale(1.3);opacity:.12}}}}.glow{{opacity:.35;animation:glow 5s ease-in-out infinite}}
@keyframes shoot{{0%,90%{{opacity:0;transform:none}}91%{{opacity:1}}96%,100%{{opacity:0;transform:translate(-130px,65px)}}}}.shoot{{opacity:0;animation:shoot 12s linear infinite}}
@keyframes dust{{0%{{opacity:0;transform:none}}50%{{opacity:.8}}100%{{opacity:0;transform:translate(30px,-12px)}}}}.dust{{opacity:0;animation:dust 7s linear infinite}}
@keyframes led{{50%{{opacity:.35}}}}.led{{animation:led 3s ease-in-out infinite}}
@keyframes neon{{0%,40%,43%,100%{{opacity:1}}41.5%{{opacity:.55}}}}.neon{{animation:neon 11s linear infinite}}
@keyframes steam{{0%{{opacity:0;transform:none}}40%{{opacity:.6}}100%{{opacity:0;transform:translateY(-16px)}}}}.steam{{opacity:0;animation:steam 2.6s linear infinite}}
@keyframes cat{{50%{{transform:scaleY(1.035)}}}}.cat{{transform-origin:0 388px;animation:cat 4s ease-in-out infinite}}
@keyframes z{{0%{{opacity:0;transform:none}}25%{{opacity:.9}}100%{{opacity:0;transform:translate(-14px,-26px)}}}}.z{{opacity:0;animation:z 4.2s linear infinite}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs>{gradient("wall", ["#1f5560", "#153d46"])}{gradient("floor", ["#7a4b29", "#92603a"])}{gradient("wood", ["#b1794a", "#80502c"])}{gradient("screen", ["#12303a", "#0b1c24"])}
<radialGradient id="lit"><stop offset="0" stop-color="#5fd6e8" stop-opacity=".2"/><stop offset="1" stop-color="#5fd6e8" stop-opacity="0"/></radialGradient>
<radialGradient id="eye" cx=".6"><stop offset="0" stop-color="#ee8a3c"/><stop offset=".6" stop-color="#cc5522"/><stop offset="1" stop-color="#7f2a12"/></radialGradient>
<clipPath id="disc"><circle cx="720" cy="54" r="30"/></clipPath><clipPath id="win"><rect x="40" y="60" width="170" height="160" rx="3"/></clipPath><clipPath id="scrn"><rect x="285" y="93" width="270" height="131"/></clipPath><clipPath id="card"><rect width="840" height="440" rx="10"/></clipPath></defs>
<g clip-path="url(#card)">{"".join(o)}</g>
</svg>'''


if __name__ == "__main__":
    commits, langs = github(sys.argv[1])
    if not commits:
        raise SystemExit("no commits found")   # stop here, so the old room stays
    kind, temp = weather()
    if kind in ("clear", "cloudy") and haze():
        kind = "haze"
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(commits, langs, kind, temp, D.datetime.now(DHAKA)), encoding="utf-8")
    print("room built:", kind, temp, langs, len(commits), "commits")
