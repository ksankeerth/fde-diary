import html, pathlib
OUT = pathlib.Path(__file__).with_name("diagrams.html")
e = html.escape

def defs(p):
    return (f'<defs><marker id="{p}a" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="currentColor"/></marker>'
            f'<marker id="{p}r" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" class="accf"/></marker></defs>')

def box(x, y, w, h, title, sub="", cls="bx", tcls="t"):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" class="{cls}"/>'
    if sub:
        s += f'<text x="{x+w/2}" y="{y+h/2-4}" text-anchor="middle" class="{tcls}">{e(title)}</text>'
        s += f'<text x="{x+w/2}" y="{y+h/2+13}" text-anchor="middle" class="s">{e(sub)}</text>'
    else:
        s += f'<text x="{x+w/2}" y="{y+h/2+5}" text-anchor="middle" class="{tcls}">{e(title)}</text>'
    return s

def line(p, pts, label="", lx=None, ly=None, acc=False, dash=False, anchor="middle", both=False):
    d = " ".join(f"{'M' if i==0 else 'L'}{x},{y}" for i,(x,y) in enumerate(pts))
    m = f"url(#{p}{'r' if acc else 'a'})"
    cls = "ln" + (" acc" if acc else "") + (" dash" if dash else "")
    s = f'<path d="{d}" class="{cls}" marker-end="{m}"' + (f' marker-start="{m}"' if both else "") + '/>'
    if label:
        s += f'<text x="{lx}" y="{ly}" text-anchor="{anchor}" class="l{" acct" if acc else ""}">{e(label)}</text>'
    return s

def svg(p, w, h, aria, body):
    return f'<svg viewBox="0 0 {w} {h}" role="img" aria-label="{e(aria)}">{defs(p)}{body}</svg>'

# ---------- sequence helper ----------
def seq(p, lanes, steps, w=1000, top=20, step=38):
    n = len(lanes); xs = [80 + i*(w-160)/(n-1) for i in range(n)]
    H = top + 60 + len(steps)*step + 20
    b = ""
    for x, (t, s) in zip(xs, lanes):
        b += box(x-80, top, 160, 48, t, s)
        b += f'<line x1="{x}" y1="{top+48}" x2="{x}" y2="{H-10}" class="life"/>'
    y = top + 48 + 30
    for st in steps:
        kind = st[0]
        if kind == "note":
            _, li, text, *rest = st
            acc = bool(rest)
            tw = len(text)*6.4 + 20
            b += f'<rect x="{xs[li]-tw/2}" y="{y-14}" width="{tw}" height="22" rx="4" class="note{" acc" if acc else ""}"/>'
            b += f'<text x="{xs[li]}" y="{y+1}" text-anchor="middle" class="s{" acct" if acc else ""}">{e(text)}</text>'
        else:
            _, a, c, text, *rest = st
            acc = "acc" in rest; dash = "dash" in rest; both = "both" in rest
            x1, x2 = xs[a], xs[c]
            sgn = 1 if x2 > x1 else -1
            b += line(p, [(x1 + sgn*2, y), (x2 - sgn*2, y)], text, (x1+x2)/2, y-6, acc=acc, dash=dash, both=both)
        y += step
    return b, H


def boxl(x, y, w, h, title, lines, cls="bx", tcls="t", anchor="middle"):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" class="{cls}"/>'
    tx = x + w/2 if anchor == "middle" else x + 14
    s += f'<text x="{tx}" y="{y+24}" text-anchor="{anchor}" class="{tcls}">{e(title)}</text>'
    for i, l in enumerate(lines):
        s += f'<text x="{tx}" y="{y+44+i*18}" text-anchor="{anchor}" class="s">{e(l)}</text>'
    return s






def zone(x, y, w, h, label, right=False):
    ty = y+h-10 if right else y+20
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" class="note"/>'
            f'<text x="{x+12}" y="{ty}" class="s">{e(label)}</text>')

def o1():
    p = "o1"; b = ""
    b += zone(20, 40, 180, 160, "AT THE BELT")
    b += zone(225, 40, 430, 300, "MERIDIAN PLATFORM")
    b += zone(680, 40, 290, 300, "SYSTEMS")
    b += zone(225, 365, 430, 95, "EXTERNAL · masked text only", right=True)
    b += box(40, 90, 140, 70, "Kiosk app", "Keystore keys")
    b += box(250, 90, 170, 70, "kiosk-backend", "sessions · masking · voice")
    b += box(460, 90, 170, 70, "Belt agent ×N", "LLM loop · scans · tokens")
    b += box(460, 230, 130, 70, "ThunderID", "every token", cls="bx acc", tcls="t acct")
    b += box(700, 90, 250, 70, "MCP gateway", "token · scope · allowlist · schemas")
    b += box(700, 240, 250, 70, "4 systems", "re-check token, belt, tag")
    b += box(250, 378, 170, 50, "Deepgram", "speech to text, voice")
    b += box(460, 378, 170, 50, "LLM", "hosted model")
    b += line(p, [(180, 125), (248, 125)], "mTLS", 214, 118)
    b += line(p, [(420, 125), (458, 125)])
    b += line(p, [(630, 125), (698, 125)], "MCP", 664, 118)
    b += line(p, [(825, 160), (825, 238)], "same token", 835, 204, anchor="start")
    b += line(p, [(525, 160), (525, 228)], "scan → delegated tokens", 520, 200, acc=True, both=True, anchor="end")
    b += line(p, [(335, 160), (335, 376)], "audio", 343, 354, anchor="start", both=True)
    b += line(p, [(615, 160), (615, 376)], "masked text", 607, 354, anchor="end", both=True)
    b += f'<text x="440" y="84" text-anchor="middle" class="s">{e("agent:converse")}</text>'
    b += f'<text x="20" y="232" class="s">{e("Scan signed here;")}</text><text x="20" y="250" class="s">{e("never re-signed (R3).")}</text>'
    b += f'<text x="20" y="482" class="s">{e("Everyone verifies tokens with ThunderID keys; ThunderID reads each kiosk’s scan keys from kiosk-backend.")}</text>'
    return svg(p, 990, 496, "Components: kiosk app at the belt; kiosk-backend, belt agents and ThunderID on the platform; MCP gateway and four systems; Deepgram and the LLM see masked text only.", b)

def o2():
    p = "o2"
    lanes = [("Kiosk app", "tablet"), ("kiosk-backend", ""), ("Belt agent", "belt NN"), ("ThunderID", ""), ("Gateway", ""), ("System", "bag-tracking")]
    steps = [
     ("msg", 0, 1, "“Where is my bag?”"),
     ("msg", 1, 2, "turn (masked)"),
     ("note", 2, "registry: needs a scan", True),
     ("msg", 2, 1, "scan_required", "dash"),
     ("msg", 1, 0, "scan.request (nonce)", "dash"),
     ("msg", 0, 1, "signed scan", "acc"),
     ("note", 1, "checks scan, limits"),
     ("msg", 1, 2, "same bytes", "acc"),
     ("note", 2, "checks scan again"),
     ("msg", 2, 3, "exchange ×3: one per passenger-data system", "acc"),
     ("msg", 3, 2, "delegated tokens: tag, idp, 300 s", "dash", "acc"),
     ("msg", 2, 4, "get_bag_journey (tag set by code)"),
     ("msg", 4, 5, "token, scope, allowlist ok"),
     ("note", 5, "checks act, belt, tag", True),
     ("msg", 5, 2, "journey, tag_suffix only", "dash"),
     ("msg", 2, 1, "card (by code) + reply (by LLM)"),
     ("msg", 1, 0, "shows card + reply; speaks reply", "dash"),
    ]
    b, H = seq(p, lanes, steps, w=1000)
    return svg(p, 1000, H, "A bag question end to end: scan requested by code, signed by the kiosk, checked twice, exchanged for delegated tokens, tool call checked by gateway and system, reply with tag suffix only.", b)

FIGS = [
 ("overview", "Components", "Who talks to whom",
  "The belt agent is the only component that talks to the LLM and holds passenger tokens. ThunderID issues every token.", o1()),
 ("journey", "A bag question", "From question to answer, with a scan",
  "Red marks the passenger's proof: the signed scan and the delegated tokens it becomes. The full tag never reaches the LLM, the screen or a log.", o2()),
]

nav = "".join(f'<a href="#{i}">{e(t)}</a>' for i, t, *_ in FIGS)
figs = "".join(f'<section id="{i}"><h2>{e(h)}</h2><figure>{s}<figcaption>{e(c)}</figcaption></figure></section>'
               for i, t, h, c, s in FIGS)

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Meridian baggage assistant: architecture</title>
<meta name="claude:search" content="Architecture overview of a fictional airport baggage assistant: components and one bag question end to end.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Schibsted+Grotesk:wght@400;600;700&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#e7e4df,#171513);--ink:light-dark(#111,#ece8e2);--panel:light-dark(#fff,#24211e);--mute:light-dark(#55504a,#a9a29a);--acc:light-dark(#c8371e,#ef6a4f)}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 "Schibsted Grotesk",system-ui,sans-serif;overflow-x:clip}}
html{{scroll-padding-top:72px}}
header,main{{max-width:1240px;margin:0 auto;padding:0 20px}}
header{{padding-top:40px}}
h1{{font-size:clamp(32px,5vw,48px);line-height:1.05;margin:0 0 12px;font-weight:700}}
.lead{{max-width:70ch;margin:0 0 8px}}
.draft{{color:var(--mute);font-size:14px;margin:0 0 20px}}
.scroll{{display:flex;gap:8px;overflow-x:auto;padding:10px 0 14px;border-bottom:1px solid var(--ink)}}
.scroll a{{flex:none;color:var(--ink);text-decoration:none;padding:8px 14px;border:1px solid var(--ink);border-radius:999px;font-size:14px;min-height:44px;display:flex;align-items:center}}
.scroll a:hover,.scroll a:focus-visible{{background:var(--ink);color:var(--bg)}}
@media(min-width:900px){{.scroll{{position:sticky;top:0;background:var(--bg);z-index:1}}}}
section{{padding:36px 0 8px}}
h2{{font-size:26px;line-height:1.15;margin:0 0 14px}}
figure{{margin:0;background:var(--panel);border-radius:10px;padding:18px}}
figcaption{{margin-top:12px;max-width:80ch;color:var(--mute);font-size:15px}}
svg{{display:block;width:100%;height:auto;color:var(--ink);font-family:"Schibsted Grotesk",system-ui,sans-serif}}
svg .bx{{fill:var(--bg);stroke:var(--ink);stroke-width:1.2}}
svg .bx.acc{{stroke:var(--acc);stroke-width:2}}
svg .note{{fill:none;stroke:var(--mute);stroke-dasharray:4 3}}
svg .note.acc{{stroke:var(--acc)}}
svg .t{{fill:var(--ink);font-size:14px;font-weight:600}}
svg .s{{fill:var(--mute);font-size:12px}}
svg .l{{fill:var(--ink);font-size:12px;paint-order:stroke;stroke:var(--panel);stroke-width:4px;stroke-linejoin:round}}
svg .acct{{fill:var(--acc)}}
svg .ln{{fill:none;stroke:var(--ink);stroke-width:1.3}}
svg .ln.acc{{stroke:var(--acc);stroke-width:1.8}}
svg .dash{{stroke-dasharray:5 4}}
svg .accf{{fill:var(--acc)}}
svg .life{{stroke:var(--mute);stroke-dasharray:3 4}}
footer{{max-width:1240px;margin:40px auto 60px;padding:0 20px;color:var(--mute);font-size:14px}}
</style></head><body>
<header>
<h1>Meridian baggage assistant</h1>
<p class="lead">A voice and text kiosk at each baggage belt of a fictional airport. Passengers ask about flights; after a bag-tag scan, about their bag. Every access rule is enforced twice.</p>
<p class="draft">Architecture overview, draft for review, 2026-12-27.</p>
<nav class="scroll">{nav}</nav>
</header>
<main>{figs}</main>
<footer>Red marks the passenger's proof.</footer>
</body></html>"""
OUT.write_text(page)
# ---------- standalone SVG files for design.md ----------
SVG_CSS = """<style>
svg{color:#111;font-family:'Schibsted Grotesk',system-ui,-apple-system,'Segoe UI',sans-serif}
.bg{fill:#fff}.bx{fill:#e7e4df;stroke:#111;stroke-width:1.2}.bx.acc{stroke:#c8371e;stroke-width:2}
.note{fill:none;stroke:#55504a;stroke-dasharray:4 3}.note.acc{stroke:#c8371e}
.t{fill:#111;font-size:14px;font-weight:600}.s{fill:#55504a;font-size:12px}
.l{fill:#111;font-size:12px;paint-order:stroke;stroke:#fff;stroke-width:4px;stroke-linejoin:round}
.acct{fill:#c8371e}.ln{fill:none;stroke:#111;stroke-width:1.3}.ln.acc{stroke:#c8371e;stroke-width:1.8}
.dash{stroke-dasharray:5 4}.accf{fill:#c8371e}.life{stroke:#55504a;stroke-dasharray:3 4}
@media (prefers-color-scheme: dark){svg{color:#ece8e2}.bg{fill:#171513}.bx{fill:#24211e;stroke:#ece8e2}
.bx.acc,.note.acc{stroke:#ef6a4f}.t,.l{fill:#ece8e2}.l{stroke:#171513}.s{fill:#a9a29a}.acct,.accf{fill:#ef6a4f}
.ln{stroke:#ece8e2}.ln.acc{stroke:#ef6a4f}.note{stroke:#a9a29a}.life{stroke:#a9a29a}}
</style>"""
for i, t, h, c, sv in FIGS:
    head, rest = sv.split(">", 1)
    w, hh = head.split('viewBox="0 0 ')[1].split('"')[0].split()
    f = OUT.parent / f"fig-{i}.svg"
    f.write_text(head.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ') + ">" + SVG_CSS +
                 f'<rect class="bg" width="{w}" height="{hh}"/>' + rest)

print(OUT, len(page))

