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



# ---------- G1 policy chain ----------
def g1():
    p = "g1"; b = ""
    b += box(20, 40, 130, 64, "Belt agent", "MCP, Bearer token")
    steps = [("remove-headers", "drop x-agent-*"), ("mcp-spec-validation", "headers = body"), ("mcp-auth", "token, aud"),
             ("log-message", "who, for whom"), ("mcp-authz", "scope, mode, agent"), ("mcp-acl-list", "hide, block"),
             ("schema-validator", "args, results")]
    xs = [180, 380, 580, 780]
    for i, (t, s) in enumerate(steps):
        x = xs[i % 4]; y = 40 if i < 4 else 200
        acc = t in ("mcp-spec-validation", "mcp-auth", "mcp-authz")
        b += box(x, y, 170, 64, f"{i+1}. {t}", s, cls="bx acc" if acc else "bx", tcls="t acct" if acc else "t")
    for i in range(3):
        b += line(p, [(xs[i]+170, 72), (xs[i+1]-2, 72)])
        b += line(p, [(xs[i]+170, 232), (xs[i+1]-2, 232)]) if i < 2 else ""
    b += line(p, [(150, 72), (178, 72)])
    b += line(p, [(865, 104), (865, 150), (265, 150), (265, 198)])
    b += box(800, 330, 150, 64, "Mock system", "verifies token again")
    b += line(p, [(665, 264), (665, 290), (875, 290), (875, 328)], "forwarded token", 770, 284)
    b += box(20, 330, 440, 64, "Refusals", "401 token · 403 scope, mode, agent · 400 unknown tool", cls="note")
    b += box(480, 330, 290, 64, "Never logged", "tokens, tags, arguments, results", cls="note acc", tcls="s acct")
    return svg(p, 980, 410, "Gateway policy chain: remove spoofable headers, validate the MCP request, check the token, log identity, authorize per tool, hide and block other tools, validate arguments and results, then forward to the system with the token.", b)

# ---------- G2 three layers ----------
def g2():
    p = "g2"; b = ""
    cols = [("ThunderID", "what the token allows", False, ["scope ∩ mapping rule", "tag, idp in the token", "300 s lifetime", "exchange: belt agents only"]),
            ("MCP gateway", "who may call which tool", True, ["token valid for this system", "scope per tool", "token-exchange for passenger tools", "agent allowlist (disable = refuse)"]),
            ("System", "whose data", True, ["token valid (again)", "tag argument = token tag", "idp ↔ client_id same belt", "returns tag_suffix only"])]
    x = 20
    for t, s, acc, items in cols:
        b += f'<rect x="{x}" y="20" width="300" height="200" rx="8" class="{"bx acc" if acc else "bx"}"/>'
        b += f'<text x="{x+14}" y="46" class="{"t acct" if acc else "t"}">{e(t)}</text><text x="{x+14}" y="64" class="s">{e(s)}</text>'
        for i, it in enumerate(items):
            b += f'<text x="{x+14}" y="{96+i*26}" class="l">{e(it)}</text>'
        x += 320
    b += line(p, [(320, 120), (338, 120)]); b += line(p, [(640, 120), (658, 120)])
    b += box(20, 240, 940, 40, "Gateway logs: x-agent-id · x-access-mode · x-subject · x-proof-issuer, from the token's claims", cls="note", tcls="s")
    return svg(p, 980, 294, "Three layers of authorization: ThunderID decides what a token allows, the gateway who may call which tool, the system whose data is returned.", b)

FIGS = [
 ("chain", "Policy chain", "Every request, every proxy, in this order",
  "Spec validation comes before authorization because mcp-authz trusts the mirrored MCP headers. Authorization comes before the ACL so a refused staff tool is a 403.", g1()),
 ("layers", "Three layers", "Each layer stops a different failure",
  "The gateway checks who may call which tool. Whether the data belongs to the scanned bag is the system's check.", g2()),
]

nav = "".join(f'<a href="#{i}">{e(t)}</a>' for i, t, *_ in FIGS)
figs = "".join(f'<section id="{i}"><h2>{e(h)}</h2><figure>{s}<figcaption>{e(c)}</figcaption></figure></section>'
               for i, t, h, c, s in FIGS)

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>MCP gateway architecture</title>
<meta name="claude:search" content="Draft architecture diagrams for the MCP gateway in front of a fictional airport baggage system: the policy chain and the three layers of authorization.">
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
<h1>MCP gateway architecture</h1>
<p class="lead">The Choreo Labs AI gateway, standalone, in front of four MCP systems. It checks every token, authorizes each tool per agent and access mode, and logs who called and for whom, never the token or the tag.</p>
<p class="draft">Draft for review, 2026-12-26. Policies checked in wso2/gateway-controllers c466aed. Rules generated from scopes.yaml and the MCP tool contracts.</p>
<nav class="scroll">{nav}</nav>
</header>
<main>{figs}</main>
<footer>Red marks the policies access depends on.</footer>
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

