"""Builds profile/cards/city.svg, a night city drawn from my GitHub contributions.

Every plot of land is one day of the last year, the newest on the right. A day
with contributions gets a building (more contributions, taller building); a quiet
day stays a small park. The metro and the traffic are there because it is Dhaka.

The workflow in .github/workflows/contribution-card.yml runs this once a day.
Run by hand:  GITHUB_TOKEN=<token> python profile/build_city.py arnob-shuvo
"""
import datetime as D
import pathlib
import random
import sys

from build_card import load

OUT = pathlib.Path(__file__).parent / "cards" / "city.svg"
OX, OY = 20, 318                 # back corner of the oldest week
AX, AY = 13.9, -2.7              # one week further
BX, BY = 7, 5.4                  # one day further (towards the viewer)
ROOF = ["#35c9dd", "#46e0b4", "#ff6fb5", "#ffc857"]     # quiet to busy
WALL = [("#1d3a63", "#122647"), ("#1c4560", "#112c42"), ("#3a2c66", "#241a48"), ("#47305c", "#2c1c40")]


def at(w, r, up=0):
    return OX + w*AX + r*BX, OY + w*AY + r*BY - up


def poly(points, fill, more=""):
    return f'<path d="M{"L".join(f"{x:.1f} {y:.1f}" for x, y in points)}Z" fill="{fill}"{more}/>'


def tower(w, r, n, top, order, rnd):
    """One building; `top` is the busiest day, which gets the full height."""
    h = 20 + 98 * (n/top)**.85
    lv = min(3, int(4*(n-1)/max(top-1, 1)))
    roof, (front, side) = ROOF[lv], WALL[lv]
    a, b, c, d = (w+.07, r+.07), (w+.95, r+.07), (w+.95, r+.95), (w+.07, r+.95)
    o = [poly([at(*a), at(*d), at(*d, h), at(*a, h)], side), poly([at(*d), at(*c), at(*c, h), at(*d, h)], front)]
    x0, y0 = at(*d)
    for f in range(int((h-9) // 7)):
        for k in range(2):
            if rnd.random() < .72:
                x, y = x0 + 1.9 + k*5.1, y0 - 8 - f*7 + (1.9 + k*5.1)*AY/AX
                tw = f' class="tw" style="animation-delay:-{rnd.random()*9:.1f}s"' if rnd.random() < .2 else ""
                o.append(f'<path d="M{x:.1f} {y:.1f}l3.2-.6v-3.6l-3.2 .6Z" fill="{rnd.choice(("#ffd98a", "#ffd98a", "#ffe9bd", "#9fe8f5"))}"{tw}/>')
        if rnd.random() < .5:
            x, y = at(w+.07, r+.5, 7 + f*7)
            o.append(f'<path d="M{x-1:.1f} {y-.8:.1f}l2 1.5v-3.4l-2-1.5Z" fill="#ffd98a" opacity=".55"/>')
    o.append(poly([at(*q, h) for q in (a, b, c, d)], roof))
    x, y = at(w+.5, r+.5, h)
    if lv == 3:                                           # the busiest days get a mast with a red light
        o.append(f'<path d="M{x:.1f} {y:.1f}v-15" stroke="#c9d6e2" stroke-width="1.2"/><circle class="bk" cx="{x:.1f}" cy="{y-15:.1f}" r="2" fill="#ff5a5a"/>')
    glow = f'<ellipse class="gl" cx="{x:.1f}" cy="{y:.1f}" rx="20" ry="13" fill="url(#g{lv})" style="animation-delay:-{rnd.random()*5:.1f}s"/>' if lv > 1 else ""
    base = at(*d)[1] + 1
    return f'<g class="up" style="transform-origin:0 {base:.0f}px;animation-delay:{.3+order*.13:.2f}s">{"".join(o)}{glow}</g>'


def build(days, total):
    """`days` is a list of (date, contributions), oldest first."""
    rnd = random.Random(11)
    first = D.date.fromisoformat(days[0][0])
    off = (first.weekday() + 1) % 7                       # weeks start on Sunday, as on GitHub
    spot = {divmod(i + off, 7): (D.date.fromisoformat(d), n) for i, (d, n) in enumerate(days)}
    weeks = max(w for w, _ in spot) + 1
    lit = sorted(k for k, (_, n) in spot.items() if n)
    top = max([n for _, n in spot.values()] + [1])
    order = {k: i for i, k in enumerate(lit)}
    o = []
    # ---- sky ----
    for i in range(70):
        x, y = rnd.uniform(8, 832), rnd.uniform(6, 250)
        if x < 320 and y < 105:
            continue                                      # keep the title clear
        o.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rnd.choice((.6, .8, 1.2))}" fill="#e6edff" opacity="{rnd.uniform(.35, .9):.1f}"'
                 + (f' class="tw" style="animation-delay:-{rnd.random()*9:.1f}s"' if i % 3 == 0 else "") + "/>")
    o.append('<circle cx="470" cy="66" r="46" fill="#f6efd6" opacity=".08"/><circle cx="470" cy="66" r="25" fill="#f6efd6"/>'
             '<g fill="#ddd3ae"><circle cx="462" cy="59" r="5"/><circle cx="479" cy="72" r="6.5"/><circle cx="466" cy="78" r="3"/></g>')
    cloud = "M12 30C-3 30-2 13 12 14C13 1 34-3 39 9C50 2 62 12 57 20C68 21 66 30 57 30Z"
    for y, t, z, op in ((98, 150, 1.5, .5), (150, 190, 1.1, .35)):
        o.append(f'<g class="cl" style="animation-duration:{t}s;animation-delay:-{t*.42:.0f}s"><path transform="translate(0 {y}) scale({z})" d="{cloud}" fill="#33477c" opacity="{op}"/></g>')
    # far skyline
    x = -4
    while x < 840:
        w, h = rnd.randint(16, 34), rnd.randint(14, 48)
        y = OY + (x - OX)/AX*AY + 4
        o.append(f'<path d="M{x} {y+20:.0f}V{y-h:.0f}H{x+w}V{y+20:.0f}Z" fill="#1c2b58"/>')
        x += w + rnd.randint(-2, 7)
    # ---- ground ----
    o.append(poly([at(-.6, -.5), at(weeks+.6, -.5), at(weeks+.6, 7.3), at(-.6, 7.3)], "#143a3c"))
    month = None
    for w in range(weeks - 1, -1, -1):                    # far to near
        for r in range(7):
            if (w, r) not in spot:
                continue
            day, n = spot[w, r]
            o.append(poly([at(w+.05, r+.05), at(w+.95, r+.05), at(w+.95, r+.95), at(w+.05, r+.95)],
                          "#22324f" if n else rnd.choice(("#1d5148", "#1f584c", "#1b4b45"))))
            if n:
                o.append(tower(w, r, n, top, order[w, r], rnd))
            else:
                x, y = at(w + rnd.uniform(.35, .65), r + rnd.uniform(.4, .65))
                k = rnd.random()
                if k < .5:
                    o.append(f'<use href="#{"t1" if k < .28 else "t2"}" x="{x:.1f}" y="{y:.1f}"/>')
                elif k < .58:
                    o.append(f'<use href="#lamp" x="{x:.1f}" y="{y:.1f}"/>')
                elif k < .63:
                    o.append(f'<ellipse cx="{x:.1f}" cy="{y:.1f}" rx="4.2" ry="1.9" fill="#3fa7c4"/>')
    # ---- road, metro, river ----
    L, R = -9, weeks + 6
    o.append(poly([at(L, 7.3), at(R, 7.3), at(R, 9.5), at(L, 9.5)], "#1a2236"))
    (x1, y1), (x2, y2) = at(L, 8.4), at(R, 8.4)
    o.append(f'<path d="M{x1:.0f} {y1:.1f}L{x2:.0f} {y2:.1f}" stroke="#e8c66a" stroke-width="1" stroke-dasharray="7 8" opacity=".6"/>')
    slope = AY/AX
    def ride(name, r, t, wait, back=False):
        x, y = at(L, r)
        return (f'<g transform="translate({x:.0f} {y:.1f})"><g class="{"rb" if back else "rd"}" style="animation-duration:{t}s;animation-delay:-{wait}s">'
                f'<g transform="skewY({-11})"><use href="#{name}"/></g></g></g>')
    o += [ride("car", 7.95, 26, 3, True), ride("cng", 7.95, 34, 20, True), ride("car", 7.95, 26, 17, True),
          ride("cng", 9.05, 36, 5), ride("car2", 9.05, 24, 14), ride("bus", 9.05, 40, 27), ride("car2", 9.05, 24, 2)]
    o.append(poly([at(L, 9.5), at(R, 9.5), at(R, 10.2), at(L, 10.2)], "#2b3a55"))
    (ax, ay), (bx, by) = at(L, 10.2), at(R, 10.2)
    o.append(f'<path d="M{ax:.0f} {ay:.1f}L{bx:.0f} {by:.1f}V440H{ax:.0f}Z" fill="url(#river)"/>')
    for w, r in lit:                                       # lights of the towers on the water
        x, y = at(w+.5, 14)
        n = spot[w, r][1]
        o.append(f'<path class="tw" style="animation-delay:-{rnd.random()*9:.1f}s" d="M{x:.0f} {y:.0f}v{14+n/top*40:.0f}" stroke="{ROOF[min(3, int(4*(n-1)/max(top-1, 1)))]}" stroke-width="3" stroke-dasharray="3 5" stroke-linecap="round" opacity=".38"/>')
    for i in range(34):
        x = rnd.uniform(0, 830); y = ay + (x-ax)*slope + rnd.uniform(14, 230)
        if y < 436:
            o.append(f'<path d="M{x:.0f} {y:.0f}h{rnd.randint(8, 26)}" stroke="#6fa8d8" stroke-width="1" opacity=".22" stroke-linecap="round"/>')
    for i in range(0, 15):                                 # the metro line stands between road and river
        x, y = at(L + 1 + i*5, 9.85)
        o.append(f'<path d="M{x-2.5:.1f} {y:.1f}v-19h5v19Z" fill="#8795ab"/><path d="M{x-6:.1f} {y-18:.1f}h12l-3 4h-6Z" fill="#9aa8bd"/>')
    (x1, y1), (x2, y2) = at(L, 9.85, 19), at(R, 9.85, 19)
    train = at(L, 9.85, 22)
    o.append(f'<g transform="translate({train[0]:.0f} {train[1]:.1f})"><g class="rd" style="animation-duration:19s;animation-delay:-9s"><g transform="skewY(-11)"><use href="#metro"/></g></g></g>')
    o.append(f'<path d="M{x1:.0f} {y1:.1f}L{x2:.0f} {y2:.1f}" stroke="#aab7ca" stroke-width="4.5"/><path d="M{x1:.0f} {y1+2.6:.1f}L{x2:.0f} {y2+2.6:.1f}" stroke="#5f6d84" stroke-width="2"/>')
    # months, on the river bank
    for w in range(weeks):
        days_here = [spot[w, r][0] for r in range(7) if (w, r) in spot]
        new = next((d for d in days_here if d.day == 1), None)
        if new and w < weeks - 1:
            x, y = at(w+.5, 10.2)
            o.append(f'<text x="{x:.0f}" y="{y+17:.0f}" font-size="12.5" fill="#b9c9e0">{new:%b}</text>')
    # a country boat with a lantern
    o.append('<g class="boat"><path d="M0 0C14 9 48 9 64-3C56 13 10 14 0 0Z" fill="#0c1224"/><path d="M19 4C20-9 43-9 45 3Z" fill="#6a4a30"/><path d="M8 3L2-20" stroke="#8a6a48" stroke-width="1.5"/>'
             '<circle cx="51" cy="-5" r="8" fill="#ffcf6b" opacity=".2"/><circle cx="51" cy="-5" r="2.4" fill="#ffdf95"/></g>')
    nights = len(lit)
    plural = lambda n, word: f"{n:,} {word}{'' if n == 1 else 's'}"
    text = (f'<text x="32" y="50" font-size="26" font-weight="700" fill="#fff">My code city</text>'
            f'<text x="32" y="75" font-size="15" fill="#b9c9e0">Each plot is one day of my last year.</text>'
            f'<text x="32" y="95" font-size="15" fill="#b9c9e0">The more I code, the taller the building.</text>'
            f'<text x="808" y="388" text-anchor="end" font-size="30" font-weight="700" fill="#fff">{plural(total, "contribution")}</text>'
            f'<text x="808" y="411" text-anchor="end" font-size="15" fill="#b9c9e0">{plural(nights, "building")} so far, room for many more</text>')
    far = (R-L)*AX
    glows = "".join(f'<radialGradient id="g{i}"><stop offset="0" stop-color="{c}" stop-opacity=".55"/><stop offset="1" stop-color="{c}" stop-opacity="0"/></radialGradient>' for i, c in enumerate(ROOF) if i > 1)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 440" width="840" height="440" role="img" aria-label="Night city drawn from my GitHub year: {plural(total, "contribution")} on {plural(nights, "day")}, one building for each of those days" font-family="-apple-system,'Segoe UI',Helvetica,Arial,sans-serif">
<style>
@keyframes up{{from{{transform:scaleY(0)}}}}.up{{animation:up .9s cubic-bezier(.2,.9,.3,1.15) backwards}}
@keyframes tw{{50%{{opacity:.12}}}}.tw{{animation:tw 9s ease-in-out infinite}}
@keyframes bk{{50%{{opacity:.15}}}}.bk{{animation:bk 1.8s ease-in-out infinite}}
@keyframes gl{{50%{{opacity:.45}}}}.gl{{animation:gl 5s ease-in-out infinite}}
@keyframes cl{{from{{transform:translateX(-110px)}}to{{transform:translateX(860px)}}}}.cl{{animation:cl 150s linear infinite}}
@keyframes rd{{to{{transform:translate({far:.0f}px,{far*slope:.1f}px)}}}}.rd{{animation:rd 30s linear infinite}}
@keyframes rb{{from{{transform:translate({far:.0f}px,{far*slope:.1f}px)}}}}.rb{{animation:rb 30s linear infinite}}
@keyframes boat{{from{{transform:translate(-70px,418px)}}to{{transform:translate(400px,418px)}}}}.boat{{transform:translate(200px,418px);animation:boat 70s ease-in-out infinite alternate}}
@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs><linearGradient id="sky" x2="0" y2="1"><stop offset="0" stop-color="#090f2b"/><stop offset=".45" stop-color="#1d2a63"/><stop offset=".8" stop-color="#5a3c7c"/></linearGradient>
<linearGradient id="river" x2="0" y2="1"><stop offset="0" stop-color="#1b3763"/><stop offset="1" stop-color="#0b1834"/></linearGradient>{glows}
<g id="t1"><path d="M0 0v-3" stroke="#5b3f2a" stroke-width="1.3"/><circle cy="-5.5" r="3.6" fill="#2f8f5b"/><circle cx="-1" cy="-6.5" r="1.9" fill="#54b877"/></g>
<g id="t2"><path d="M0 0v-2" stroke="#5b3f2a" stroke-width="1.3"/><path d="M-3-1.500L0-10L3-1.500Z" fill="#2a7d5c"/><path d="M-3-1.500L0-10V-1.500Z" fill="#3fa072"/></g>
<g id="lamp"><circle cy="-8" r="5" fill="#ffd98a" opacity=".2"/><path d="M0 0v-7" stroke="#8fa0b8" stroke-width=".9"/><circle cy="-8" r="1.5" fill="#ffe6ae"/></g>
<g id="car"><path d="M-9 0V-3.500C-8-4-6-4-5-4.500C-4-7 3-7 4-4.500C6-4 8-4 9-3V0Z" fill="#e4572e"/><path d="M-3.500-4.500C-3-6 2-6 3-4.500Z" fill="#bfe6f2"/><path d="M-9-2.500L-20-4V1Z" fill="#fff3c4" opacity=".35"/></g>
<g id="car2"><path d="M9 0V-3.500C8-4 6-4 5-4.500C4-7-3-7-4-4.500C-6-4-8-4-9-3V0Z" fill="#e9eef5"/><path d="M3.500-4.500C3-6-2-6-3-4.500Z" fill="#3c5a78"/><path d="M9-2.500L20-4V1Z" fill="#fff3c4" opacity=".4"/><circle cx="-9" cy="-2" r="1" fill="#ff4040"/></g>
<g id="cng"><path d="M-6 0V-6C-6-9 3-9 5-5L6-2V0Z" fill="#2fa35a"/><path d="M-6-5.500C-6-9 3-9 4.500-5.500Z" fill="#1c2638"/><circle cx="-4" cy="0" r="1.5" fill="#0c1224"/><circle cx="4" cy="0" r="1.5" fill="#0c1224"/></g>
<g id="bus"><rect x="-15" y="-11" width="30" height="11" rx="2" fill="#c8323f"/><path d="M-12-8H11" stroke="#ffe6ae" stroke-width="3.5" stroke-dasharray="4 1.5"/><path d="M15-3L27-5V1Z" fill="#fff3c4" opacity=".4"/></g>
<g id="metro"><path d="M-62-11H50C58-11 63-5 64 0H-62Z" fill="#eef3f8"/><path d="M-62-3H63" stroke="#1f9d63" stroke-width="2.6"/><path d="M-58-7.200H50" stroke="#ffe2a0" stroke-width="3.6" stroke-dasharray="6 2.5"/><path d="M-20-11V0M22-11V0" stroke="#8b99ae" stroke-width="1.4"/></g>
<clipPath id="card"><rect width="840" height="440" rx="10"/></clipPath></defs>
<g clip-path="url(#card)"><rect width="840" height="440" fill="url(#sky)"/>{"".join(o)}{text}</g>
</svg>'''


if __name__ == "__main__":
    cal = load(sys.argv[1])
    year = [(d["date"], d["contributionCount"]) for w in cal["weeks"] for d in w["contributionDays"]]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(year, cal["totalContributions"]), encoding="utf-8")
    print("city built:", cal["totalContributions"], "contributions")
