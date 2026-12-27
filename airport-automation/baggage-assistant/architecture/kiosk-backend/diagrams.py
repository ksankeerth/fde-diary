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

# ---------- K1 components ----------
def k1():
    p = "k1"; b = ""
    b += '<rect x="180" y="20" width="640" height="560" rx="10" class="note"/>'
    b += '<text x="196" y="42" class="s">kiosk-backend: one Python process (asyncio)</text>'
    # externals
    b += box(20, 60, 140, 60, "Kiosk app", "WebSocket")
    b += box(20, 330, 140, 60, "Kiosk app", "Pipecat, WebRTC")
    b += box(20, 480, 140, 60, "Admin, IdP", "enrol, JWKS")
    b += box(850, 150, 130, 60, "belt-agent-NN", "text only")
    b += box(850, 50, 130, 60, "ThunderID", "agent token")
    b += box(850, 330, 130, 60, "Deepgram", "STT + TTS")
    # listeners
    b += box(200, 60, 150, 60, ":9443 mutual TLS", "WebSocket, /status")
    b += box(200, 330, 150, 60, ":8443 voice", "offer, ICE")
    b += box(200, 480, 150, 60, ":8443 public, admin", "config, JWKS, enrol")
    # core
    b += box(380, 55, 240, 50, "KioskConnection", "validate, rate limit, ping")
    b += boxl(380, 140, 240, 120, "Session (one per kiosk)", ["turns, idle timers", "open scan request, tag limit", "SSE → WebSocket mapping"], cls="bx acc", tcls="t acct")
    b += boxl(380, 310, 240, 100, "Voice gateway", ["voice tokens", "one Pipecat pipeline", "per voice connection"], cls="bx acc", tcls="t acct")
    b += box(380, 480, 240, 60, "Enrolment, CA, JWKS", "kiosks, certificates, keys")
    b += box(650, 55, 150, 50, "Masker", "every text path")
    b += box(650, 150, 150, 60, "AgentClient", "httpx, SSE reader")
    b += box(650, 245, 150, 60, "ScanVerifier", "checks, jti, limits")
    b += box(650, 480, 150, 60, "Store", "SQLite", cls="bx acc", tcls="t acct")
    # arrows
    b += line(p, [(160, 90), (198, 90)])
    b += line(p, [(350, 85), (378, 82)])
    b += line(p, [(500, 105), (500, 138)])
    b += line(p, [(620, 180), (648, 180)])
    b += line(p, [(800, 180), (848, 180)])
    b += line(p, [(760, 150), (760, 128), (830, 128), (830, 80), (848, 80)])
    b += line(p, [(620, 160), (632, 160), (632, 80), (648, 80)])
    b += line(p, [(620, 240), (632, 240), (632, 275), (648, 275)])
    b += line(p, [(725, 305), (725, 478)])
    b += line(p, [(160, 360), (198, 360)], acc=True)
    b += line(p, [(350, 360), (378, 360)])
    b += line(p, [(620, 360), (848, 360)], "audio ↔ text", 790, 352, acc=True, both=True)
    b += line(p, [(500, 308), (500, 262)], "finals ↑  speech text ↓", 510, 290, anchor="start", both=True)
    b += line(p, [(160, 510), (198, 510)])
    b += line(p, [(350, 510), (378, 510)])
    b += line(p, [(620, 510), (648, 510)])
    return svg(p, 1000, 600, "kiosk-backend components: two listeners, a session per kiosk, a voice gateway with one Pipecat pipeline per voice connection, an agent client, and one SQLite store.", b)

# ---------- K2 voice pipeline ----------
def k2():
    p = "k2"; b = ""
    xs = [20, 186, 352, 518, 684, 850]; W = 140; h = 64
    top = [("WebRTC in", "SmallWebRTC"), ("RNNoise", "noise filter"), ("VAD + turn", "barge-in: 2+ words"),
           ("Deepgram STT", "Nova, interim + final"), ("Masking STT", "normalise, mask, hold"), ("AgentBridge in", "no LLM in Pipecat")]
    for x, (t, s) in zip(xs, top):
        acc = t == "Masking STT"
        b += box(x, 60, W, h, t, s, cls="bx acc" if acc else "bx", tcls="t acct" if acc else "t")
    for i in range(5):
        b += line(p, [(xs[i]+W, 92), (xs[i+1]-2, 92)])
    b += '<text x="20" y="40" class="s">Passenger speech → text</text>'
    b += boxl(684, 190, 306, 84, "Session", ["counted-final rule, turn, timers", "→ belt agent (text) → masked deltas"], cls="bx acc", tcls="t acct")
    b += line(p, [(920, 124), (920, 188)], "masked text", 928, 160, anchor="start")
    bot = [("WebRTC out", ""), ("Output transport", "drops queued audio"), ("Deepgram TTS", "Aura-2"),
           ("Aggregator", "one sentence at a time"), ("AgentBridge out", "masked deltas only")]
    for x, (t, s) in zip(xs[:5], bot): b += box(x, 330, W, h, t, s)
    for i in range(4, 0, -1):
        b += line(p, [(xs[i], 362), (xs[i-1]+W+2, 362)])
    b += line(p, [(754, 274), (754, 328)], "speech text", 762, 306, anchor="start")
    b += '<text x="20" y="316" class="s">Agent text → speech</text>'
    b += line(p, [(422, 124), (422, 150), (256, 150), (256, 328)], "interruption", 340, 144, acc=True, dash=True)
    b += line(p, [(256, 394), (256, 430), (900, 430), (900, 276)], "speaking started / stopped → idle pause, Stop", 578, 422, dash=True)
    b += box(20, 452, 970, 34, "RTVI transcript messages off: the app gets transcripts only on the WebSocket, masked", cls="note acc", tcls="s acct")
    return svg(p, 1000, 500, "Voice gateway pipeline: audio is filtered, turn-detected and transcribed, masked inside the STT step, and handed to the session; speech is made only from masked agent text.", b)

# ---------- K3 voice connection lifecycle ----------
def k3():
    p = "k3"; b = ""
    xs = [20, 285, 550, 815]; w, h, y = 165, 64, 90
    st = [("No voice", "text works"), ("Token issued", "≤ 60 s, one use"), ("Connected", "token bound to pc_id"), ("Ended", "token dead")]
    for x, (t, s) in zip(xs, st):
        acc = t == "Connected"
        b += box(x, y, w, h, t, s, cls="bx acc" if acc else "bx", tcls="t acct" if acc else "t")
    b += line(p, [(185, 122), (283, 122)], "voice.start", 234, 114)
    b += line(p, [(450, 122), (548, 122)], "offer + token", 499, 114)
    b += line(p, [(715, 122), (813, 122)], "stop", 764, 114)
    b += line(p, [(595, 90), (595, 56), (670, 56), (670, 88)], "ICE PATCH, restart (same pc_id)", 632, 46)
    b += line(p, [(367, 154), (367, 200), (870, 200), (870, 156)], "not used within 60 s", 618, 192, dash=True)
    b += line(p, [(935, 154), (935, 250), (100, 250), (100, 156)], "voice.start again: new token, new pc_id (≤ 3 per minute)", 518, 242)
    notes = ["stop = voice.stop, session end, WebRTC closed, Deepgram failure (→ voice.stopped or error voice_unavailable).",
             "One voice connection per session. Voice ending never ends the session; the session ending always ends voice.",
             "Token: 32 random bytes, kept as a hash in memory, bound to kiosk + session; never logged."]
    for i, n in enumerate(notes): b += f'<text x="20" y="{295+i*20}" class="s">{e(n)}</text>'
    return svg(p, 1000, 360, "Voice connection lifecycle: voice.start issues a one-use token, the offer binds it to one WebRTC connection, and any stop kills it.", b)

# ---------- K4 session and idle ----------
def k4():
    p = "k4"; b = ""
    b += box(20, 180, 130, 60, "No session")
    b += '<text x="20" y="262" class="s">first message</text><text x="20" y="278" class="s">or voice.start</text>'
    b += line(p, [(150, 210), (188, 210)])
    b += '<rect x="190" y="40" width="380" height="330" rx="10" class="bx"/>'
    b += '<text x="206" y="64" class="t">Active</text>'
    subs = [("Waiting", "20 s idle timer runs", True), ("Turn running", "timer paused", False),
            ("Speech playing", "timer paused", False), ("Scan open", "paused; on expiry → idle_prompt after turn", False)]
    for i, (t, s, acc) in enumerate(subs):
        b += box(210, 80 + i*70, 340, 56, t, s, cls="bx acc" if acc else "bx", tcls="t acct" if acc else "t")
    b += box(620, 80, 160, 60, "idle_prompt sent", "15 s timer")
    b += box(620, 200, 160, 60, "goodbye spoken", "≤ 5 s")
    b += box(830, 200, 150, 60, "Ended", "wipe", cls="bx acc", tcls="t acct")
    b += line(p, [(570, 100), (618, 100)], "20 s", 594, 92)
    b += line(p, [(620, 124), (572, 124)], "activity", 596, 142)
    b += line(p, [(700, 140), (700, 198)], "15 s", 710, 174, anchor="start")
    b += line(p, [(780, 230), (828, 230)])
    b += line(p, [(380, 370), (380, 420), (960, 420), (960, 262)], "session.end, policy, replaced, revoked, error, connection closed", 660, 412, acc=True)
    lines = ["On end, in order:", "1. scan.withdrawn if a scan is open", "2. stop voice; DELETE belt session",
             "3. drop session memory", "4. session.ended + close (if connected)"]
    for i, l in enumerate(lines):
        b += f'<text x="620" y="{300+i*18}" class="{"t" if i == 0 else "s"}">{e(l)}</text>'
    b += '<text x="20" y="460" class="s">Activity = typed message, counted final, scan.result, scan.cancel, voice.start, agent.stop. Partials and noise are not activity.</text>'
    return svg(p, 1000, 475, "Session lifecycle: the 20 s idle timer runs only while waiting; turns, speech and open scans pause it; prompt, goodbye, then end and wipe.", b)

# ---------- K5 turn path and recovery ----------
def k5():
    p = "k5"
    lanes = [("Kiosk app", "WebSocket"), ("Session", "+ Masker"), ("AgentClient", "httpx"), ("belt-agent-NN", "")]
    S = [("m",0,1,"user.message / counted final"), ("note",1,"mask, rate limit, new turn_id"),
         ("m",1,2,"turn (masked text)"), ("m",2,3,"POST /sessions/{id}/turns"),
         ("m",3,2,"SSE: status, delta, card, message, turn_done"),
         ("m",2,1,"events, deduped by id"), ("m",1,0,"agent.status / delta / card / message (masked)"),
         ("note",2,"stream drops", 1),
         ("m",2,3,"GET /events, Last-Event-ID: 58"), ("m",3,2,"replays 59 … (30 s grace)"),
         ("note",3,"agent restarted", 1),
         ("m",3,2,"404 session_not_found", "acc"), ("m",1,0,"scan.withdrawn (if open) · session.reset", "acc"),
         ("m",2,3,"POST /sessions (same id) · GET /events"), ("m",2,3,"resend the unanswered question")]
    b, H = seq(p, lanes, S)
    return svg(p, 1000, H, "Turn path: masked text goes to the belt agent, its SSE events are mapped to WebSocket messages; a dropped stream resumes with Last-Event-ID, and an agent restart becomes session.reset.", b)

# ---------- K6 persistence ----------
def k6():
    p = "k6"; b = ""
    cols = [("Store (SQLite)", "survives restart", True,
             ["kiosks, enrolments", "certificates: serial, state, not_after", "signing keys: kid, public JWK,", "  state, usable_from, retiring", "scan jti until exp + 30 s", "tag-limit counters", "  (session; kiosk per hour)", "policy cooldown per kiosk"]),
            ("Files, read at start", "secrets and config", False,
             ["internal CA private key", "TLS server keys", "client key for ThunderID", "  (private_key_jwt)", "config: public numbers,", "  min_confidence, timers"]),
            ("Memory only", "lost on restart", False,
             ["sessions, turns, timers", "open scan request + nonce", "voice tokens (hashed)", "Pipecat pipelines", "SSE Last-Event-ID", "agent access tokens", "rate-limit windows", "key-proof nonces"]),
            ("Never stored", "not even in logs", True,
             ["message text, transcripts", "scan assertions", "audio", "delegated tokens", "  (never reach kiosk-backend)"])]
    x = 20
    for t, s, acc, items in cols:
        b += f'<rect x="{x}" y="20" width="230" height="300" rx="8" class="{"bx acc" if acc else "bx"}"/>'
        b += f'<text x="{x+14}" y="46" class="{"t acct" if acc else "t"}">{e(t)}</text><text x="{x+14}" y="64" class="s">{e(s)}</text>'
        for i, it in enumerate(items):
            b += f'<text x="{x+14}" y="{96+i*24}" class="l">{e(it)}</text>'
        x += 245
    b += box(20, 340, 960, 64, "kiosk-backend restart", "connections close 1001 → sessions end → belt agents drop them after 30 s; jti and limits still enforced from the store")
    return svg(p, 1000, 420, "What kiosk-backend keeps: registry, replay and limit state in SQLite; secrets in files; all passenger state in memory only; text, scans and audio never stored.", b)

FIGS = [
 ("components", "Components", "Two listeners, one session per kiosk, one store",
  "Mutual TLS is decided in the TLS handshake, so the WebSocket has its own port. Voice uses the normal-TLS port with a voice token. Only the store survives a restart.", k1()),
 ("voice", "Voice pipeline", "Pipecat moves audio; the session owns the conversation",
  "Masking happens inside the STT step, before any frame leaves it. The final text joins the same path as typed text. Speech is made only from masked agent text; cards are never spoken.", k2()),
 ("voice-lifecycle", "Voice connection", "One token, one WebRTC connection",
  "voice.start issues a one-use token. The offer binds it to one pc_id. Any stop kills token and pipeline; a new voice.start starts over. The session outlives voice.", k3()),
 ("session", "Session and idle", "The idle timer only runs while the kiosk waits for the passenger",
  "One session per kiosk, in memory. Turns, speech and open scans pause the timer. Every end path withdraws the scan, stops voice, deletes the belt session and wipes memory.", k4()),
 ("turns", "Turns and recovery", "Stream drops resume; agent restarts reset",
  "Each event is masked and mapped to one WebSocket message. Last-Event-ID resumes a dropped stream without lost or doubled text. A 404 means the agent lost the session: the passenger is told, verified bags are gone.", k5()),
 ("persistence", "Persistence", "Only identity, replay and limit state is persisted",
  "Passenger content never touches disk. A restart loses every session by design; what must hold across restarts (jti, limits, keys) is in the store.", k6()),
]

nav = "".join(f'<a href="#{i}">{e(t)}</a>' for i, t, *_ in FIGS)
figs = "".join(f'<section id="{i}"><h2>{e(h)}</h2><figure>{s}<figcaption>{e(c)}</figcaption></figure></section>'
               for i, t, h, c, s in FIGS)

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>kiosk-backend architecture</title>
<meta name="claude:search" content="Draft architecture diagrams for kiosk-backend, the Python service between airport baggage-belt kiosks and their AI agents. Six SVG figures: components, the Pipecat voice pipeline, voice connection lifecycle, session and idle states, turns with stream recovery, and what is persisted.">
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
<h1>kiosk-backend architecture</h1>
<p class="lead">kiosk-backend owns every passenger session: it masks all text, runs the voice pipeline, talks to the belt agent and enforces limits. Sessions live in memory only; just identity, replay and limit state is persisted.</p>
<p class="draft">Draft for review, 2026-12-26. Python, asyncio, Pipecat 1.19.0. Names follow kiosk-session.asyncapi.yaml, kiosk-backend.openapi.yaml and belt-agent.openapi.yaml.</p>
<nav class="scroll">{nav}</nav>
</header>
<main>{figs}</main>
<footer>Red marks what privacy and recovery depend on: the session, masking in the STT step, the voice connection and the store.</footer>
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
