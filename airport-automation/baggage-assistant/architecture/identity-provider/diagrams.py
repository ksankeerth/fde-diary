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





def i1():
    p = "i1"; b = ""
    rows = [
     (("baggage-agent-belt-NN", "agent · private_key_jwt"), ("role baggage-agent", "flights · belts · airport-info :read"), ("airport-ops", "public tools"), False),
     (("kiosk-belt-NN", "trusted issuer · kiosk JWKS"), ("mapping kiosk = kiosk-belt-NN", "booking-bags · bag-events · bag-reports :read"), ("3 passenger systems", "delegated token, 300 s"), True),
     (("kiosk-backend", "app · private_key_jwt"), ("role kiosk-backend", "agent:converse"), ("belt-agent-NN", "one audience per belt"), False),
     (("kiosk-app", "public · PKCE · group belt-admins"), ("role kiosk-admin", "kiosk:enroll"), ("kiosk-backend", "admin screen"), False),
    ]
    b += '<text x="20" y="24" class="s">WHO ASKS</text><text x="330" y="24" class="s">WHAT DECIDES THE SCOPES</text><text x="680" y="24" class="s">AUDIENCE</text>'
    for i, (l, m, r, acc) in enumerate(rows):
        y = 40 + i*96
        c = "bx acc" if acc else "bx"; t = "t acct" if acc else "t"
        b += box(20, y, 250, 64, *l, cls=c, tcls=t)
        b += box(330, y, 290, 64, *m, cls=c, tcls=t)
        b += box(680, y, 260, 64, *r, cls=c, tcls=t)
        b += line(p, [(270, y+32), (328, y+32)], acc=acc)
        b += line(p, [(620, y+32), (678, y+32)], acc=acc)
    b += line(p, [(145, 104), (145, 134)], "exchanges the scan (actor)", 155, 124, acc=True, anchor="start")
    b += box(20, 424, 920, 40, "Not granted to any client: staff scopes (role baggage-staff, empty group) · client_secret · dynamic registration", cls="note", tcls="s")
    return svg(p, 960, 478, "What ThunderID holds: each client, what decides its scopes, and the audience its token is for. Passenger scopes come only from the kiosk connection's mapping.", b)

def i2():
    p = "i2"; b = ""
    b += box(20, 40, 180, 64, "scopes.yaml", "+ belts.yaml")
    b += box(250, 40, 170, 64, "Generator", "one input, two outputs")
    b += box(470, 40, 210, 64, "resources.yaml", "+ gateway allowlists")
    b += box(730, 40, 210, 64, "CI", "invariants · dry-run import")
    b += line(p, [(200, 72), (248, 72)]); b += line(p, [(420, 72), (468, 72)]); b += line(p, [(680, 72), (728, 72)])
    b += box(730, 180, 210, 64, "POST /import", "upsert + deletions")
    b += box(470, 180, 210, 64, "POST /export", "must equal generated", cls="bx acc", tcls="t acct")
    b += box(250, 180, 170, 64, "Smoke tests", "T1 · T5 · T6")
    b += box(20, 180, 180, 64, "Live", "no console edits")
    b += line(p, [(835, 104), (835, 178)], "merge", 845, 146, anchor="start")
    b += line(p, [(730, 212), (682, 212)]); b += line(p, [(470, 212), (422, 212)], acc=True); b += line(p, [(250, 212), (202, 212)])
    b += box(440, 280, 270, 40, "Daily: export again → diff = drift alert", cls="note acc", tcls="s acct")
    b += line(p, [(575, 280), (575, 246)], acc=True, dash=True)
    b += f'<text x="20" y="350" class="s">{e("Read-back is required: ThunderID accepts unknown keys and drops them (T2).")}</text>'
    return svg(p, 960, 370, "Configuration pipeline: generated from scopes.yaml, checked in CI, imported, then read back by export; a daily export catches drift.", b)

FIGS = [
 ("holds", "What the IdP holds", "Each client, and what decides its scopes",
  "The agent's role covers public tools only. Passenger scopes come only from the kiosk connection's mapping; the agent's role doesn't cap or add to them.", i1()),
 ("pipeline", "Configuration as code", "Generated, imported, read back",
  "The same generator writes the gateway allowlists, so a belt removed from belts.yaml leaves both places at once.", i2()),
]

nav = "".join(f'<a href="#{i}">{e(t)}</a>' for i, t, *_ in FIGS)
figs = "".join(f'<section id="{i}"><h2>{e(h)}</h2><figure>{s}<figcaption>{e(c)}</figcaption></figure></section>'
               for i, t, h, c, s in FIGS)

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Identity provider architecture</title>
<meta name="claude:search" content="Draft architecture diagrams for the identity provider (ThunderID) of a fictional airport baggage assistant: clients, scope sources and the configuration pipeline.">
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
<h1>Identity provider architecture</h1>
<p class="lead">ThunderID issues every token: agent, delegated, service and admin. Its configuration is generated from the scopes contract and read back after every change.</p>
<p class="draft">Draft for review, 2026-12-27. ThunderID 2.0.0-m3.</p>
<nav class="scroll">{nav}</nav>
</header>
<main>{figs}</main>
<footer>Red marks the passenger path and the read-back check.</footer>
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

