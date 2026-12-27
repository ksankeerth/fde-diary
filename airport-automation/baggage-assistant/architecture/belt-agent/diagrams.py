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


# ---------- B1 components ----------
def b1():
    p = "b1"; b = ""
    b += '<rect x="180" y="30" width="640" height="560" rx="10" class="note"/>'
    b += '<text x="196" y="582" class="s">belt-agent-NN: one Python process (asyncio), all state in memory</text>'
    b += box(20, 60, 140, 60, "kiosk-backend", "HTTP + SSE")
    b += box(850, 220, 130, 60, "LLM", "provider from config")
    b += box(850, 350, 130, 60, "MCP gateway", "→ 4 systems")
    b += box(850, 470, 130, 60, "ThunderID", "tokens, JWKS")
    b += box(200, 60, 150, 60, "API :8443", "KB token, own belt")
    b += box(200, 200, 150, 70, "ScanVerifier", "checks, jti, iat")
    b += box(200, 320, 150, 60, "TokenExchanger", "3 in parallel")
    b += box(200, 450, 150, 80, "BagWallet", "suffix → tag, tokens", cls="bx acc", tcls="t acct")
    b += boxl(380, 55, 240, 110, "Session", ["history, open scan request", "running turn", "one per session_id"], cls="bx acc", tcls="t acct")
    b += boxl(380, 200, 240, 100, "TurnRunner", ["agent loop, budgets", "cancel at any await"], cls="bx acc", tcls="t acct")
    b += box(380, 340, 240, 80, "ToolRegistry", "contract tools, scan rule", cls="bx acc", tcls="t acct")
    b += box(470, 450, 150, 60, "CardBuilder", "cards by code")
    b += box(650, 60, 150, 60, "EventLog", "ids, 2-min replay")
    b += box(650, 220, 150, 60, "LLM client", "tool view only")
    b += box(650, 350, 150, 60, "MCPClient", "interceptor: tag, token")
    b += box(650, 470, 150, 60, "AgentTokens", "own token, cached")
    b += line(p, [(160, 90), (198, 90)], "POST", 179, 82)
    b += line(p, [(350, 90), (378, 90)])
    b += line(p, [(620, 90), (648, 90)])
    b += line(p, [(725, 60), (725, 14), (90, 14), (90, 58)], "SSE events (one stream per session)", 410, 10)
    b += line(p, [(275, 120), (275, 198)], "scan", 283, 165, anchor="start")
    b += line(p, [(275, 270), (275, 318)])
    b += line(p, [(275, 380), (275, 448)], "3 tokens", 283, 420, anchor="start")
    b += line(p, [(350, 235), (378, 235)], "resume", 364, 227)
    b += line(p, [(500, 165), (500, 198)])
    b += line(p, [(620, 250), (648, 250)])
    b += line(p, [(800, 250), (848, 250)])
    b += line(p, [(500, 300), (500, 338)])
    b += line(p, [(352, 490), (430, 490), (430, 422)], "tag + token", 392, 482)
    b += line(p, [(545, 420), (545, 448)])
    b += line(p, [(620, 380), (648, 380)])
    b += line(p, [(800, 380), (848, 380)])
    b += line(p, [(620, 405), (634, 405), (634, 500), (648, 500)])
    b += line(p, [(800, 500), (848, 500)])
    b += line(p, [(200, 350), (190, 350), (190, 560), (915, 560), (915, 532)], "exchange ×3: one per passenger-data system", 560, 554, acc=True)
    return svg(p, 1000, 600, "Belt agent components: an API, a session per passenger session, a turn runner, a tool registry built from the contracts, an MCP client that injects the tag and token, a scan verifier, a token exchanger and a bag wallet held in memory.", b)

# ---------- B2 turn loop ----------
def b2():
    p = "b2"; b = ""
    b += box(20, 70, 150, 64, "POST /turns", "cancels running turn")
    b += box(230, 70, 170, 64, "LLM step", "text → delta events", cls="bx acc", tcls="t acct")
    b += box(460, 70, 170, 64, "Tool calls", "registry decides")
    b += box(700, 70, 180, 64, "MCP call", "tag + token by code")
    b += box(460, 240, 170, 64, "Waiting for scan", "budget clock stopped", cls="bx acc", tcls="t acct")
    b += box(230, 240, 170, 64, "message", "kind, suggestions")
    b += box(20, 240, 150, 64, "turn_done", "")
    b += line(p, [(170, 102), (228, 102)])
    b += line(p, [(400, 102), (458, 102)], "tool calls", 429, 94)
    b += line(p, [(630, 102), (698, 102)], "has token", 664, 94)
    b += line(p, [(790, 70), (790, 40), (315, 40), (315, 68)], "results: LLM view, tag_suffix only", 552, 34)
    b += line(p, [(545, 134), (545, 238)], "needs a scan → scan_required", 553, 190, anchor="start", acc=True)
    b += line(p, [(630, 272), (790, 272), (790, 136)], "scan_verified → same call", 782, 220, anchor="end", acc=True)
    b += line(p, [(460, 290), (420, 290), (420, 160), (385, 160), (385, 136)], "failed: “no scan”", 412, 226, anchor="end")
    b += line(p, [(260, 134), (260, 238)], "no tool calls", 252, 190, anchor="end")
    b += line(p, [(228, 272), (172, 272)])
    b += box(20, 340, 860, 34, "Any state: new turn or cancelTurn → scan_withdrawn (if open) → message { interrupted: true } → turn_done", cls="note acc", tcls="s acct")
    b += box(20, 386, 860, 34, "Budget: 30 s of agent work (scan wait not counted), 6 LLM steps, 8 tool calls → error { turn_timeout }", cls="note", tcls="s")
    return svg(p, 900, 432, "Turn loop: the LLM step streams text; tool calls go through the registry; a call that needs a scan waits with the budget clock stopped and resumes with the new bag; with no tool calls the turn ends with message and turn_done.", b)

# ---------- B3 scan and exchange ----------
def b3():
    p = "b3"
    lanes = [("kiosk-backend", ""), ("Belt agent", "Session, ScanVerifier"), ("ThunderID", "token exchange"), ("Gateway, systems", "MCP")]
    S = [("note",1,"get_bag_journey: no verified bag (registry, not the LLM)"),
         ("m",1,0,"SSE scan_required { request_id, bag_lookup }"),
         ("note",1,"call waits; budget clock stopped"),
         ("m",0,1,"POST /scans { request_id, assertion unchanged }"),
         ("note",1,"signature (kiosk JWKS), iss, sub, window, jti, iat ≥ start + 30 s, method"),
         ("m",1,2,"exchange ×3 in parallel: one per passenger-data system"),
         ("m",2,1,"3 delegated tokens (300 s): scope, tag, idp"),
         ("note",1,"all 3 ok, same tag → BagWallet: bag …4821", 1),
         ("m",1,0,"SSE scan_verified { tag_suffix: 4821 }"),
         ("m",1,3,"get_bag_journey { tag set by code } + delegated token", "acc"),
         ("m",3,1,"journey (system checks token, tag, idp ↔ client_id)"),
         ("m",1,0,"card, delta …, message, turn_done"),
         ("note",1,"any check or exchange fails → scan_failed; no token kept", 1)]
    b, H = seq(p, lanes, S)
    return svg(p, 1000, H, "Scan and exchange: the registry asks for a scan, the agent checks it, exchanges it three times in parallel, keeps the tokens only if all succeed with the same tag, then resumes the waiting call with the tag injected by code.", b)

# ---------- B4 what the LLM sees ----------
def b4():
    p = "b4"; b = ""
    b += boxl(20, 20, 360, 200, "LLM sees", ["system prompt (versioned file)", "masked passenger text ([TAG])", "tool schemas: no tag; bag (suffix or new)", "tool results: tag_suffix, card_ref c-3", "verified bags: …4821, …0193", "local tools: set_reply, show_card"], anchor="start")
    b += boxl(620, 20, 360, 200, "Code only", ["full tag (from the token's tag claim)", "delegated and agent tokens, scan", "which tools need a scan", "which token each call uses", "staff tools (never loaded)", "card data; server's raw tool text"], cls="bx acc", tcls="t acct", anchor="start")
    b += line(p, [(382, 70), (618, 70)], "tool call { bag: 4821 }", 500, 62)
    b += line(p, [(618, 110), (382, 110)], "result: LLM view", 500, 102)
    b += line(p, [(382, 150), (618, 150)], "show_card(c-3)", 500, 142)
    b += line(p, [(382, 190), (618, 190)], "set_reply(kind, suggestions)", 500, 182)
    b += box(20, 240, 960, 40, "Interceptor on every MCP call: drop bag, set tag from the token (overwrites any value), set Authorization", cls="note acc", tcls="s acct")
    return svg(p, 1000, 294, "Trust boundary: the LLM sees masked text, tool schemas without the tag, results with tag suffixes and card references; tags, tokens, scans, scan rules, staff tools and card data stay in code.", b)

# ---------- B5 state ----------
def b5():
    p = "b5"; b = ""
    cols = [("Memory, per session", "wiped at DELETE / 30 s", True,
             ["history (LangChain messages)", "bags: tag + 3 tokens + exp", "open scan + waiting call", "event log (2 min)", "turn task"]),
            ("Memory, process", "lost on restart", False,
             ["agent tokens per resource", "IdP, kiosk JWKS (≤ 60 s)", "jti seen until exp + 30 s", "tool registry", "process start time"]),
            ("Files, read at start", "refuse to start if missing", False,
             ["config", "private_key_jwt key", "prompt file", "contract tool files"]),
            ("Never stored", "not even in logs", True,
             ["passenger text", "scan assertions", "tokens, full tags", "tool payloads"])]
    x = 20
    for t, s, acc, items in cols:
        b += f'<rect x="{x}" y="20" width="230" height="210" rx="8" class="{"bx acc" if acc else "bx"}"/>'
        b += f'<text x="{x+14}" y="46" class="{"t acct" if acc else "t"}">{e(t)}</text><text x="{x+14}" y="64" class="s">{e(s)}</text>'
        for i, it in enumerate(items):
            b += f'<text x="{x+14}" y="{96+i*24}" class="l">{e(it)}</text>'
        x += 245
    b += box(20, 245, 960, 64, "Belt agent restart", "sessions gone → kiosk-backend gets 404 → session.reset; scans issued before the start are refused (iat rule)")
    return svg(p, 1000, 324, "What the belt agent keeps: everything in memory, per session or per process; config and keys in files; passenger text, scans, tokens and tags never stored.", b)

FIGS = [
 ("components", "Components", "The only holder of delegated tokens",
  "kiosk-backend sends text and scans; the agent answers on one SSE stream. Tokens live in the BagWallet; the tag reaches a system only through the MCP client's interceptor.", b1()),
 ("turn", "Turn loop", "Code decides; the LLM writes",
  "Our own loop on langchain-core. A tool that needs a scan pauses the turn inside the call, with the budget clock stopped, and resumes the same call with the new bag.", b2()),
 ("scan", "Scan and exchange", "One scan, three tokens, all or nothing",
  "The agent repeats kiosk-backend's checks, exchanges the scan once per passenger system, and keeps the tokens only if all three agree on scope and tag.", b3()),
 ("llm-view", "What the LLM sees", "The model never holds the tag",
  "A prompt injection can't redirect a lookup: the model can only pick a bag by its last four digits, and code fills in the tag and token.", b4()),
 ("state", "State", "Nothing is persisted",
  "A restart loses every session by design. The iat rule refuses scans issued before the start, so the in-memory jti set is enough.", b5()),
]

nav = "".join(f'<a href="#{i}">{e(t)}</a>' for i, t, *_ in FIGS)
figs = "".join(f'<section id="{i}"><h2>{e(h)}</h2><figure>{s}<figcaption>{e(c)}</figcaption></figure></section>'
               for i, t, h, c, s in FIGS)

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Belt agent architecture</title>
<meta name="claude:search" content="Draft architecture diagrams for the belt agent, the per-belt AI agent of a fictional airport baggage kiosk. Five SVG figures: components, the turn loop, scan and token exchange, what the LLM sees, and state.">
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
<h1>Belt agent architecture</h1>
<p class="lead">One agent per baggage belt. It runs the LLM and its tools, checks bag-tag scans, exchanges them for delegated tokens and fills in the tag by code. The LLM never sees the tag, a token or a scan.</p>
<p class="draft">Draft for review, 2026-12-26. Python, asyncio, langchain-core 1.9.6, langchain-mcp-adapters 0.3.2. Names follow belt-agent.openapi.yaml and the MCP tool contracts.</p>
<nav class="scroll">{nav}</nav>
</header>
<main>{figs}</main>
<footer>Red marks what access depends on: code-owned decisions, the bag wallet and the scan path.</footer>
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

