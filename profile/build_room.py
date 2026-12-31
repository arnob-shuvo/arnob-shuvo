"""Builds profile/cards/room.svg, the small pixel room at the top of the README.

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

OUT = pathlib.Path(__file__).parent / "cards" / "room.svg"
SIGN = "SHUVO"
CITY, LAT, LON = "Dhaka", 23.81, 90.41
DHAKA = D.timezone(D.timedelta(hours=6))
U = 5                                   # one "pixel" of the room is 5 x 5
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
def px(x, y, w, h, c, more=""):
    return f'<rect x="{x*U:g}" y="{y*U:g}" width="{w*U:g}" height="{h*U:g}" fill="{c}"{more}/>'


def sprite(x, y, rows, pal, s=1):
    """Draw rows of letters; each letter is a colour in `pal`, a dot is empty."""
    out = []
    for j, row in enumerate(rows):
        i = 0
        while i < len(row):
            k = i
            while k < len(row) and row[k] == row[i]:
                k += 1
            if row[i] != ".":
                out.append(px(x + i*s, y + j*s, (k-i)*s, s, pal[row[i]]))
            i = k
    return "".join(out)


FONT = {"S": "01111 10000 10000 01110 00001 00001 11110", "H": "10001 10001 10001 11111 10001 10001 10001",
        "U": "10001 10001 10001 10001 10001 10001 01110", "V": "10001 10001 10001 10001 10001 01010 00100",
        "O": "01110 10001 10001 10001 10001 10001 01110"}
CAT = ["......g...g..............",
       ".....ggg.ggg.ggggggg.....",
       ".....ggggggggggdggdggg...",
       "....gggdgdggggggdggdggg..",
       "....gkkgggkkggggdggdgggg.",
       "....ggwwpwwggggggdggdggg.",
       ".....gwwwwwgggggggggggggg",
       "...wwwgggggggggggggggggdd",
       "..wwwwggddggddggddggddgg.",
       "...wwgggddggddggddggddg.."]
RICKSHAW = ["........rrrrrr..",
            ".......ryryryrr.",
            ".......rrrrrrrr.",
            "..s....t....rrr.",
            ".sss...t....bbb.",
            "..s....tbbbbbbb.",
            "..ssssstyyyyyyy.",
            ".kk.s..tggggkkg.",
            "k..ksssssssk..k.",
            "k..k.......k..k.",
            ".kk.........kk.."]


def window(kind, temp, hour):
    phase = ("night" if hour < 5 or hour >= 19 else "dawn" if hour < 7
             else "dusk" if hour >= 17 else "day")
    sky = {"night": ["#0b1430", "#101c40", "#172750", "#20335f"],
           "dawn": ["#4a5a94", "#8d7aa8", "#d99a9b", "#f4c28d"],
           "day": ["#4b9fd6", "#64b0df", "#83c2e7", "#a6d5ee"],
           "dusk": ["#3b2f68", "#7d3f78", "#cb5f62", "#f0964f"]}[phase]
    grey = kind in ("cloudy", "rain", "storm", "fog")
    if grey:
        sky = (["#141a28", "#1a2231", "#222b3b", "#2a3445"] if phase == "night"
               else ["#6d7c8c", "#7f8d9b", "#929fab", "#a5b0ba"])
    o = [px(6, 10, 38, 34, "#6b4526"), px(6, 10, 38, 1, "#8a5c34"), '<g clip-path="url(#win)">']
    o += [px(8, 12 + i*8, 34, 8, c) for i, c in enumerate(sky)]
    rnd = random.Random(7)
    if phase == "night" and not grey:
        o += [px(rnd.randint(9, 40), rnd.randint(13, 27), 1, 1, "#e8eeff",
                 f' class="tw" style="animation-delay:-{i*.7:.1f}s"') for i in range(13)]
        o.append(sprite(32, 15, [".mmm.", "mmmmm", "mmsmm", "mmmmm", ".mmm."], {"m": "#f3ecd0", "s": "#d8cfa9"}))
        o.append('<g class="shoot">' + "".join(px(38+i*1.5, 14-i*.75, 1.5, .6, "#fff", f' opacity="{1-i*.18:.2f}"') for i in range(5)) + "</g>")
    elif not grey:
        top = 15 if phase == "day" else 25
        cx, cy = 33.5*U, (top + 3.5)*U
        o.append(f'<circle class="glow" cx="{cx}" cy="{cy}" r="34" fill="#fff0b0" style="transform-origin:{cx}px {cy}px"/>')
        o.append(f'<g class="rays" style="transform-origin:{cx}px {cy}px">' + "".join(
            f'<rect x="{cx-2.5}" y="{cy-34}" width="5" height="{11 if a % 60 else 7}" fill="#ffe08a" transform="rotate({a} {cx} {cy})"/>'
            for a in range(0, 360, 30)) + "</g>")
        o.append(sprite(30, top, ["..yyy..", ".yyyyy.", "yyyyyyy", "yyyyyyy", "yyyyyyy", ".yyyyy.", "..yyy.."],
                        {"y": "#ffe08a" if phase == "day" else "#ffd27a"}))
    if kind and kind != "fog":
        c = ("#3b465a" if phase == "night" else "#c9d1d9") if grey else ("#2c3d6b" if phase == "night" else "#f4f8fb")
        shape = ["...ccccc.....", ".cccccccccc..", "ccccccccccccc"]
        for i, (y, t) in enumerate([(15, 60), (20, 84), (13, 72), (18, 96)][:4 if grey else 1]):
            o.append(f'<g class="cl" style="animation-duration:{t}s;animation-delay:-{t*(.25+i*.22):.0f}s">'
                     + sprite(0, y, shape, {"c": c}) + "</g>")
    # the city
    far = "#16233f" if phase == "night" else "#5d6f86"
    near = "#0a1226" if phase == "night" else "#3b4a5f"
    for x, w, h in [(8, 6, 11), (14, 5, 15), (21, 6, 12), (28, 4, 17), (33, 9, 10)]:
        o.append(px(x, 44-h, w, h, far))
    for x, w, h in [(8, 4, 6), (12, 6, 9), (19, 4, 7), (24, 7, 10), (32, 5, 6), (37, 5, 9)]:
        o.append(px(x, 44-h, w, h, near))
        if phase in ("night", "dusk"):
            o += [px(x+a, 44-b, 1, 1, "#ffcf6b") for a in range(1, w-1, 2) for b in range(4, h, 2) if rnd.random() < .55]
    if kind in ("rain", "storm"):
        spots = [(rnd.randint(8, 41), rnd.randint(-22, -1)) for _ in range(24)]
        drops = "".join(px(x, y + k, .4, 2, "#a9d4f5") for x, y in spots for k in (0, 22, 44, 66))  # repeats, so the loop is seamless
        o.append(f'<g class="rain">{drops}</g>')
    if kind == "storm":
        o.append(px(8, 12, 34, 32, "#fff", ' class="flash"'))
    if kind == "haze":                      # dusty veil with drifting specks
        dust = "#6b5a4a" if phase == "night" else "#d9b98a"
        o.append(px(8, 12, 34, 32, dust, ' opacity=".42"'))
        o += [px(-10, y, 72, 5, dust, f' opacity=".4" class="fog" style="animation-delay:-{y/2}s"') for y in (24, 32, 38)]
        o += [px(rnd.randint(8, 41), rnd.randint(14, 41), .6, .6, "#ffe9c4", f' class="dust" style="animation-delay:-{i*.5}s"') for i in range(22)]
    if kind == "fog":
        o += [px(-10, y, 72, 4, "#c6ced6", f' opacity=".45" class="fog" style="animation-delay:-{y/2}s"') for y in (21, 28, 34, 39)]
    o += ["</g>", px(24, 12, 1, 30, "#6b4526"), px(8, 27, 34, 1, "#6b4526"), px(4, 44, 42, 2, "#8a5c34"), px(4, 46, 42, 1, "#4b2f19")]
    name = {"clear": "clear", "cloudy": "cloudy", "fog": "foggy", "haze": "hazy", "rain": "rain", "storm": "thunder"}.get(kind)
    label = f"{CITY}, {temp}°C, {name}" if name else CITY
    o.append(f'<text x="{25*U}" y="{50.6*U}" text-anchor="middle" font-size="14" fill="#d5e3e6">{label}</text>')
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
                    f'<text x="547" y="{y}" font-size="12" fill="#7f97a3" text-anchor="end">{day:%b} {day.day}</text>'
                    "".join(f'<text x="293" y="{y+18+k*17}" font-size="13" fill="#e2f1f3">{t}</text>'
                              for k, t in enumerate(two_lines(title))))
    n = len(commits)
    stops = "".join(f"{100*i/n:.2f}%,{100*(i+.8)/n:.2f}%{{transform:translateY({-i*line}px)}}" for i in range(n))
    css = f"@keyframes scr{{{stops}100%{{transform:translateY({-n*line}px)}}}}.scr{{animation:scr {n*3}s ease-in-out infinite}}"
    return css, (px(55, 16, 58, 32, "#0a0f14") + px(55, 16, 58, 1, "#2c3a44") + px(57, 18, 54, 27, "#0d222b")
                 + f'<g clip-path="url(#scrn)"><g class="scr" font-family="ui-monospace,Consolas,Menlo,monospace">{"".join(rows)}</g></g>'
                 + px(83, 46, 2, 1, "#56d364", ' class="led"') + px(80, 48, 8, 3, "#141c22") + px(75, 51, 18, 1, "#2c3a44"))


def shelf(langs):
    o = [px(125, 41, 38, 2, "#8a5c34"), px(125, 43, 38, 1, "#4b2f19"), px(125, 59, 38, 2, "#8a5c34"), px(125, 61, 38, 1, "#4b2f19")]
    x = 127
    for i, lang in enumerate(langs):
        name, col = BOOK.get(lang, (lang[:10], SPARE[i % len(SPARE)]))
        h = [17, 16, 17.6, 16.4][i % 4]
        o += [px(x, 41-h, 4.4, h, col), px(x, 41-h, .6, h, "#fff", ' opacity=".22"'),
              px(x, 41-h+1, 4.4, .5, "#fff", ' opacity=".55"'), px(x, 39.5, 4.4, .5, "#fff", ' opacity=".55"'),
              f'<text transform="translate({(x+3.35)*U:.1f} {39*U}) rotate(-90)" font-size="12" font-weight="700" fill="#fff">{escape(name)}</text>']
        x += 4.8
    o.append(sprite(128, 48, RICKSHAW, {"r": "#d8344f", "y": "#f6c544", "b": "#2f8f5b", "g": "#2a5fa8",
                                        "s": "#aebcc4", "t": "#d9a066", "k": "#11181d"}))
    # little plant
    o.append(sprite(150, 50, ["..l..l..", "l.ll.ll.", ".lldll.l", "..ldlll.", "...dd...", ".pppppp.", ".pppppp.", "..pppp..", "..pppp.."],
                    {"l": "#4fae62", "d": "#2f7d45", "p": "#c9693f"}))
    return "".join(o)


def retina():
    """A framed fundus photo, because my thesis is about diabetic retinopathy."""
    o = [px(136, 3, 16, 16, "#c79a4b"), px(137, 4, 14, 14, "#0b0b0d")]
    o.append(sprite(138, 5, ["...oooooo...", ".oooOOOOooo.", ".oovOOOOOoo.", "ooOOvOOOvvoo", "oOOOOvvvOOoo", "oOOdOOYYOOOo",
                             "oOOOOOYYvOOo", "oOOOOvOOOvoo", "ooOOvOOOOOvo", ".oovOOhOOoo.", ".oooOOOOooo.", "...oooooo..."],
                    {"o": "#a83f1c", "O": "#d2602a", "v": "#7a1414", "Y": "#ffe6a0", "d": "#8f3115", "h": "#fff1b8"}))
    return "".join(o)


def build(commits, langs, kind, temp, now):
    view, label = window(kind, temp, now.hour)
    css, screen = monitor(commits)
    o = [px(0, 0, 168, 64, "#17414a")]
    o += [px(x, 0, 1, 62, "#1b4a54") for x in range(4, 168, 12)]                       # wallpaper
    o += [px(0, 62, 168, 2, "#0f2c33"), px(0, 64, 168, 24, "#7a4d2b")]                 # skirting, floor
    for j, y in enumerate(range(64, 88, 6)):
        o.append(px(0, y, 168, .6, "#5f3a1f"))
        o += [px(x, y, .6, 6, "#5f3a1f") for x in range(10 + 17*(j % 2), 168, 34)]
    o.append(view)
    # name in lights
    o.append('<g class="neon">')
    x = 84 - (len(SIGN)*6 - 1) / 2
    for ch in SIGN:
        rows = FONT[ch].replace("0", ".").split()
        o.append(sprite(x, 5, rows, {"1": "#ff9ecb"}))
        x += 6
    o.append("</g>")
    o += [retina(), shelf(langs)]
    # rug, then desk
    o += [px(46, 75, 76, 10, "#a33a4a"), px(48, 76, 72, 8, "#c9586a"), px(51, 78, 66, 4, "#a33a4a")]
    o += [px(t, 79, 2, 2, "#f2c879") for t in range(54, 116, 6)]
    o += [px(50, 55, 3, 23, "#5b3820"), px(115, 55, 3, 23, "#5b3820"), px(98, 55, 17, 14, "#6f4628"),
          px(99, 57, 15, 5, "#855634"), px(99, 63, 15, 5, "#855634"), px(105, 59, 3, 1, "#e0b45c"), px(105, 65, 3, 1, "#e0b45c"),
          px(47, 52, 74, 2, "#a06a3c"), px(47, 54, 74, 1, "#5b3820"), screen]
    o += [px(56, 62, 11, 15, "#10181d"), px(57, 63, 9, 13, "#1b272e"), px(59, 65, 1, 1, "#22c1dc", ' class="led"'), px(59, 67, 5, .6, "#0a0f14"), px(59, 69, 5, .6, "#0a0f14")]
    o.append(sprite(115, 48, ["cccc.", "cccccc", "cccc.c", "ccccc."], {"c": "#e9eef0"}))  # cha
    o += [px(116 + i*1.6, 44 - i % 2, .7, 2.4, "#fff", f' class="steam" style="animation-delay:-{i*1.3}s"') for i in range(2)]
    # floor plant under the window
    o.append(sprite(14, 53, ["......l......", "..l..ll..l...", "..ll.ld.ll.l.", "l..lldl.l.ll.", "ll.ldlldlll..", ".lldldldll.ll",
                             "..lldddll.ll.", "ll..ldldlll..", ".lll.dd.l....", "...lldll.....", ".....dd......", "...ppppppp...", "...qqqqqqq...",
                             "...ppppppp...", "....ppppp....", "....ppppp....", "....ppppp...."],
                    {"l": "#4fae62", "d": "#2f7d45", "p": "#e3d5b8", "q": "#b9a884"}))
    # cat on a cushion
    o += [px(129, 77, 32, 5, "#3f6fa8"), px(131, 76, 28, 1, "#5b8cc6"), px(131, 82, 28, 1, "#2b4d78"), '<g class="cat">',
          sprite(133, 67, CAT, {"g": "#8b929b", "d": "#5d646d", "w": "#f1f1ee", "k": "#23282d", "p": "#f08ca0"}), "</g>"]
    for i in range(3):
        o.append(f'<text class="z" style="animation-delay:{i*1.4}s" x="{(134-i*1.5)*U:g}" y="{65*U}" font-size="{14+i*3}" font-weight="700" fill="#fff">z</text>')
    say = f"Pixel room. Window: {label}. Monitor: latest commits, newest “{commits[0][2]}”. Books: {', '.join(langs)}. A cat is asleep."
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 440" width="840" height="440" role="img" aria-label="{escape(say, {'"': "&quot;"})}" font-family="-apple-system,'Segoe UI',Helvetica,Arial,sans-serif">
<style>rect{{shape-rendering:crispEdges}}{css}
@keyframes tw{{50%{{opacity:.2}}}}.tw{{animation:tw 4s steps(3) infinite}}
@keyframes cl{{from{{transform:translateX(-30px)}}to{{transform:translateX(215px)}}}}.cl{{animation:cl 60s linear infinite}}
@keyframes rain{{to{{transform:translateY(110px)}}}}.rain{{animation:rain .7s linear infinite}}
@keyframes flash{{0%,92%,95%,100%{{opacity:0}}93%,96%{{opacity:.7}}}}.flash{{opacity:0;animation:flash 9s linear infinite}}
@keyframes fog{{50%{{transform:translateX(45px)}}}}.fog{{animation:fog 30s ease-in-out infinite}}
@keyframes rays{{to{{transform:rotate(360deg)}}}}.rays{{animation:rays 40s linear infinite}}
@keyframes glow{{50%{{transform:scale(1.3);opacity:.12}}}}.glow{{opacity:.35;animation:glow 5s ease-in-out infinite}}
@keyframes shoot{{0%,90%{{opacity:0;transform:none}}91%{{opacity:1}}96%,100%{{opacity:0;transform:translate(-130px,65px)}}}}.shoot{{opacity:0;animation:shoot 12s linear infinite}}
@keyframes dust{{0%{{opacity:0;transform:none}}50%{{opacity:.8}}100%{{opacity:0;transform:translate(30px,-12px)}}}}.dust{{opacity:0;animation:dust 7s linear infinite}}
@keyframes led{{50%{{opacity:.25}}}}.led{{animation:led 2s steps(2) infinite}}
@keyframes neon{{0%,40%,43%,100%{{opacity:1}}41.5%{{opacity:.55}}}}.neon{{filter:drop-shadow(0 0 7px #ff4fa0);animation:neon 11s linear infinite}}
@keyframes steam{{0%{{opacity:0;transform:none}}40%{{opacity:.6}}100%{{opacity:0;transform:translateY(-16px)}}}}.steam{{opacity:0;animation:steam 2.6s linear infinite}}
@keyframes cat{{50%{{transform:scaleY(1.05)}}}}.cat{{transform-origin:0 385px;animation:cat 4s ease-in-out infinite}}
@keyframes z{{0%{{opacity:0;transform:none}}25%{{opacity:.9}}100%{{opacity:0;transform:translate(-14px,-26px)}}}}.z{{opacity:0;animation:z 4.2s linear infinite}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs><clipPath id="win"><rect x="40" y="60" width="170" height="160"/></clipPath><clipPath id="scrn"><rect x="285" y="90" width="270" height="135"/></clipPath><clipPath id="card"><rect width="840" height="440" rx="10"/></clipPath></defs>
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
