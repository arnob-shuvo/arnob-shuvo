"""Builds profile/cards/contributions.svg, the animated card in the README.

The card is plain SVG with CSS animation, because a GitHub README cannot run
JavaScript. The workflow in .github/workflows/contribution-card.yml runs this
once a day so that the contribution numbers stay current.

Run by hand:  GITHUB_TOKEN=<token> python profile/build_card.py arnob-shuvo
To change the projects, edit the `work` list below.
"""
import datetime as D
import json
import os
import pathlib
import sys
import urllib.request

OUT = pathlib.Path(__file__).parent / "cards" / "contributions.svg"
QUERY = """query($login:String!){user(login:$login){contributionsCollection{
contributionCalendar{totalContributions weeks{contributionDays{
date contributionCount contributionLevel}}}}}}"""
LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
         "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}


def load(login):
    """Return the contribution calendar of the last year from the GitHub API."""
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"],
                 "Content-Type": "application/json", "User-Agent": login})
    with urllib.request.urlopen(req, timeout=30) as r:
        reply = json.load(r)
    if reply.get("errors"):
        raise SystemExit(reply["errors"])   # stop here, so the old card stays
    return reply["data"]["user"]["contributionsCollection"]["contributionCalendar"]


def build(days, start, end, total):
    T=18.0
    pc=lambda s:f"{100*s/T:.2f}%"
    LV=["#1b222c","#0e5a6b","#128ba3","#22c1dc","#a5f3ff"]
    css=[];o=[]
    def kf(name,steps): css.append(f"@keyframes {name}{{"+"".join(f"{k}{{{v}}}" for k,v in steps)+"}")
    # --- projects: name, tools, colour (cyan AI, amber apps, green systems, pink graphics) ---
    AI,APP,SYS,GFX="#22c1dc","#f7b955","#56d364","#ff7eb6"
    work=[("Diabetic retinopathy thesis","EfficientNetV2-S + ViT-B/16, GAN, KD",AI),
          ("Bengali digit robustness","HOG + SVM, CNN, MobileNetV2",AI),
          ("Tesla Chaalai 3D game","PyOpenGL, Dhaka traffic",GFX),
          ("Bashpo game store","Flask, SQLite, Tailwind CSS",APP),
          ("Job portal","Flutter, FastAPI, PostgreSQL",APP),
          ("BridgeNet campus network","Cisco Packet Tracer, VLSM, RIPv2",SYS),
          ("Smart waste segregator","ESP32-CAM + Arduino",SYS),
          ("E-commerce delivery prediction","KNN, Naive Bayes, neural network",AI)]
    projects,sub,PC=zip(*work)
    # --- network ---
    xs=[240,338,432,545]; sizes=[4,6,5,len(projects)]
    mid=230                                   # vertical centre of the network
    gap=[60,48,56,40]                         # distance between nodes in each layer
    L=[[(x,mid+(i-(n-1)/2)*g) for i in range(n)] for x,n,g in zip(xs,sizes,gap)]
    names=["Computer vision","Diabetic retinopathy","Generative augmentation","Knowledge distillation"]
    HUB=(545,430)
    def pulse(name,t0,dur=.8):
        kf(name,[("0%,"+pc(t0),"stroke-dashoffset:.25;opacity:1"),(pc(t0+dur),"stroke-dashoffset:-1;opacity:1"),(pc(t0+dur+.01)+",100%","stroke-dashoffset:-1;opacity:0")])
        css.append(f".{name}{{animation:{name} {T}s linear infinite}}")
    def wire(a,b,cl,col="#5fe3f7"):
        p=f"M{a[0]} {a[1]:.0f}L{b[0]} {b[1]:.0f}"
        o.append(f'<path d="{p}" stroke="#2b3a49"/><path d="{p}" class="s {cl}" style="stroke:{col}" pathLength="1"/>')
    for k in range(2):
        pulse(f"p{k}",.4+k*.8)
        for a in L[k]:
            for b in L[k+1]: wire(a,b,f"p{k}")
    for i,b in enumerate(L[3]):          # one project at a time
        pulse(f"q{i}",2.0+i*.4)
        for a in L[2]: wire(a,b,f"q{i}",PC[i])
    pulse("h",5.7,.6); wire(L[3][-1],HUB,"h")
    # --- grid ---
    gx,gy,st,c=45,496,14,11
    off=(start.weekday()+1)%7
    cells=[];rings=[];lit=[];cols={};sig=[];months=[]
    d=start;active=sorted(days)
    while d<=end:
        i=(d-start).days+off; w,r=divmod(i,7); x=gx+w*st; y=gy+r*st
        if d.day==1: months.append((x if r==0 else x+st,d.strftime("%b")))
        cells.append(f'<rect x="{x}" y="{y}" width="{c}" height="{c}" rx="2.5" fill="{LV[0]}"/>')
        cols.setdefault(w,[]).append(f'<rect x="{x}" y="{y}" width="{c}" height="{c}" rx="2.5"/>')
        k=d.isoformat()
        if k in days:
            j=active.index(k); hit=7.2+w*.105+r*.05; t0=hit-.6; col=LV[days[k][1]]
            X,Y=x+c/2,y+c/2; ox,oy=HUB
            path=f"M{ox} {oy}C{ox} {oy+40} {X} {Y-60} {X} {Y}"
            kf(f"g{j}",[("0%,"+pc(t0),"stroke-dashoffset:.25;opacity:1"),(pc(hit),"stroke-dashoffset:-1;opacity:1"),(pc(hit+.01)+",100%","stroke-dashoffset:-1;opacity:0")])
            kf(f"c{j}",[("0%,"+pc(hit-.05),"opacity:0;transform:scale(.3)"),(pc(hit+.12),"opacity:1;transform:scale(1.7)"),(pc(hit+.45)+","+pc(T-.8),"opacity:1;transform:scale(1)"),("100%","opacity:0;transform:scale(1)")])
            css.append(f".g{j}{{animation:g{j} {T}s linear infinite}}.c{j}{{animation:c{j} {T}s ease-out infinite;transform-origin:{X}px {Y}px}}")
            sig.append(f'<path d="{path}" class="s g{j}" pathLength="1" stroke-width="2"/>')
            kf(f"r{j}",[("0%,"+pc(hit),"opacity:0;transform:scale(.4)"),(pc(hit+.08),"opacity:.9;transform:scale(.6)"),(pc(hit+1)+",100%","opacity:0;transform:scale(2.6)")])
            css.append(f".r{j}{{animation:r{j} {T}s ease-out infinite;transform-origin:{X}px {Y}px}}")
            rings.append(f'<circle class="r{j}" cx="{X}" cy="{Y}" r="9" fill="none" stroke="{col}" stroke-width="1.5" opacity="0"/>')
            lit.append(f'<rect class="c{j}" x="{x}" y="{y}" width="{c}" height="{c}" rx="2.5" fill="{col}"/>')
        d+=D.timedelta(1)
    o+=sig
    # light sweep: every column glows once as the wave passes
    kf("w",[("0%","opacity:0"),("1.5%","opacity:.75"),("8%,100%","opacity:0")])
    css.append(f".w{{opacity:0;animation:w {T}s ease-out infinite}}")
    sweep="".join(f'<g class="w" fill="#1f7f94" style="animation-delay:{7.0+w*.105:.2f}s">{"".join(v)}</g>' for w,v in cols.items())
    # --- neurons ---
    off_,on_="fill:#12303b","fill:#22c1dc"
    def node(cl,x,y,r,col="#22c1dc"): o.append(f'<circle class="{cl}" cx="{x}" cy="{y:.0f}" r="{r}" fill="{col}" stroke="{col}" stroke-width="1.5"/>')
    for k in range(3):
        t=.4+k*.8
        kf(f"n{k}",[("0%,"+pc(max(t-.1,0)),off_),(pc(t+.05),on_),(pc(t+.8 if k<2 else 5.5)+",100%",off_)])
        css.append(f".n{k}{{animation:n{k} {T}s ease-out infinite}}")
        for x,y in L[k]: node(f"n{k}",x,y,7)
    for i,(x,y) in enumerate(L[3]):
        t=2.75+i*.4
        kf(f"m{i}",[("0%,"+pc(t),off_),(pc(t+.15)+","+pc(T-.8),f"fill:{PC[i]}"),("100%",off_)])
        kf(f"a{i}",[("0%,"+pc(t),"opacity:0;transform:scale(.3)"),(pc(t+.2),"opacity:1;transform:scale(1.5)"),(pc(t+.8)+","+pc(T-.8),"opacity:.6;transform:scale(1)"),("100%","opacity:0;transform:scale(1)")])
        css.append(f".a{i}{{animation:a{i} {T}s ease-out infinite;transform-origin:{x}px {y:.0f}px}}")
        o.append(f'<circle class="a{i}" cx="{x}" cy="{y:.0f}" r="24" fill="url(#h{i})" opacity=".6"/>')
        kf(f"l{i}",[("0%,"+pc(t),"fill:#7d8896"),(pc(t+.15)+","+pc(T-.8),"fill:#fff"),("100%","fill:#7d8896")])
        css.append(f".m{i}{{animation:m{i} {T}s ease-out infinite}}.l{i}{{animation:l{i} {T}s ease-out infinite}}")
        node(f"m{i}",x,y,9,PC[i])
        o.append(f'<text class="l{i}" x="{x+20}" y="{y-1:.0f}" font-size="16" font-weight="600" fill="#fff">{projects[i]}</text><text x="{x+20}" y="{y+15:.0f}" font-size="13" fill="#9aa7b4">{sub[i]}</text>')
    kf("hb",[("0%,"+pc(6.25),off_),(pc(6.4)+","+pc(T-.8),on_),("100%",off_)]); css.append(f".hb{{animation:hb {T}s ease-out infinite}}")
    node("hb",*HUB,9)
    for (x,y),nm in zip(L[0],names): o.append(f'<text x="{x-16}" y="{y+5:.0f}" text-anchor="end" font-size="15" fill="#c9d1d9">{nm}</text>')
    mt="".join(f'<text x="{x}" y="{gy-9}" font-size="12" fill="#8b949e">{m}</text>' for x,m in months)
    leg="".join(f'<rect x="{695+i*15}" y="610" width="11" height="11" rx="2.5" fill="{v}"/>' for i,v in enumerate(LV))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 640" width="840" height="640" role="img" aria-label="Neural network lighting up {total} GitHub contributions from the last year" font-family="-apple-system,'Segoe UI',Helvetica,Arial,sans-serif">
<style>.s{{stroke:#5fe3f7;stroke-width:1.6;stroke-dasharray:.25 3;stroke-dashoffset:-1;stroke-linecap:round;opacity:0}}{"".join(css)}@media(prefers-reduced-motion:reduce){{*{{animation:none!important}}}}</style>
<defs>{"".join(f'<radialGradient id="h{i}"><stop offset="0" stop-color="{v}" stop-opacity=".75"/><stop offset="1" stop-color="{v}" stop-opacity="0"/></radialGradient>' for i,v in enumerate(PC))}<radialGradient id="bg" cx=".62" cy=".3" r=".7"><stop offset="0" stop-color="#12303b"/><stop offset="1" stop-color="#0d1117"/></radialGradient></defs>
<rect x=".5" y=".5" width="839" height="639" rx="10" fill="url(#bg)" stroke="#30363d"/>
<text x="45" y="42" font-size="18" font-weight="600" fill="#e6edf3">From research to projects</text>
<g fill="none">{"".join(o)}</g>
<text x="565" y="436" font-size="16" fill="#e6edf3"><tspan font-weight="700">{total}</tspan> contributions in the last year</text>
{mt}{"".join(cells)}{sweep}{"".join(lit)}{"".join(rings)}
<text x="687" y="620" text-anchor="end" font-size="12" fill="#8b949e">Less</text>{leg}<text x="775" y="620" font-size="12" fill="#8b949e">More</text>
</svg>'''


if __name__ == "__main__":
    cal = load(sys.argv[1])
    every = [d for w in cal["weeks"] for d in w["contributionDays"]]
    # keep only the days that have contributions: date -> (count, level 1-4)
    active_days = {d["date"]: (d["contributionCount"], LEVEL[d["contributionLevel"]])
                   for d in every if d["contributionCount"]}
    first, last = (D.date.fromisoformat(every[k]["date"]) for k in (0, -1))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build(active_days, first, last, cal["totalContributions"]), encoding="utf-8")
    print("card built:", cal["totalContributions"], "contributions")
