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

# ---------- D1 layers ----------
def d1():
    p = "d1"; b = ""
    cols = [160, 326, 492, 658, 824]; W = 155
    rows = [("Screens", "Compose", 20), ("State", "StateFlow", 130), ("Controllers", "one job each", 240),
            ("Adapters", "libraries", 350), ("Device", "Android", 460)]
    for name, sub, y in rows:
        b += f'<text x="20" y="{y+38}" class="t">{e(name)}</text><text x="20" y="{y+56}" class="s">{e(sub)}</text>'
    for x, (t, s) in zip(cols, [("Welcome", "tap or mic to start"), ("Conversation", "chat, cards, Stop"),
                                ("Tag input", "only during scan.request"), ("Admin", "hidden gesture + login"),
                                ("Out of service", "needs an admin")]):
        b += box(x, 20, W, 80, t, s)
    b += box(160, 130, 487, 80, "SessionState: memory only", "transcript, cards, open scan; wiped on any end", cls="bx acc", tcls="t acct")
    b += box(658, 130, 321, 80, "SetupState: persisted", "URL, kiosk ID, cert, kid, key aliases")
    ctl = [("SessionController", "envelopes, turns, clear"), ("ScanController", "check format, sign"),
           ("VoiceController", "mic, Stop, Pipecat"), ("EnrolmentController", "first run, rotation"),
           ("StatusMonitor", "start, reconnect, 24 h")]
    ad = [("WebSocket client", "OkHttp, mTLS :9443"), ("Scanner", "CameraX + ML Kit"),
          ("Pipecat client", "SmallWebRTC, :8443"), ("AppAuth", "code + PKCE"), ("REST client", "OkHttp :8443 / :9443")]
    for x, (t, s) in zip(cols, ctl): b += box(x, 240, W, 80, t, s)
    for x, (t, s) in zip(cols, ad): b += box(x, 350, W, 80, t, s)
    for x in cols: b += line(p, [(x+W/2, 320), (x+W/2, 348)])
    b += box(160, 460, 321, 80, "Android Keystore", "mTLS key, signing key; StrongBox", cls="bx acc", tcls="t acct")
    b += box(492, 460, 155, 80, "Mic + speaker", "echo cancellation")
    b += box(658, 460, 321, 80, "Lock Task mode", "device owner; no other app")
    b += line(p, [(237, 430), (237, 458)])
    b += line(p, [(569, 430), (569, 458)])
    # ScanController -> Keystore (sign), routed between columns
    b += line(p, [(450, 320), (450, 336), (486.5, 336), (486.5, 446), (420, 446), (420, 458)], acc=True)
    b += f'<text x="478" y="441" text-anchor="end" class="l acct">signs</text>'
    return svg(p, 1000, 560, "Kiosk app layers: Compose screens observe two state holders; five controllers each use one adapter; keys live only in the Android Keystore.", b)

# ---------- D2 setup states ----------
def d2():
    p = "d2"; b = ""
    st = ["NO_BACKEND", "BACKEND_SET", "ADMIN_SIGNED_IN", "BELT_ASSIGNED", "KEYS_REGISTERED", "READY"]
    ev = ["kiosk-config OK, TLS cert checked", "admin login (PKCE, kiosk:enroll)", "belt picked; kiosk-belt-NN",
          "mTLS cert + signing key in JWKS", "signing key past usable_from"]
    x, w, h = 60, 230, 50
    ys = [30 + i*90 for i in range(6)]
    for i, (s, y) in enumerate(zip(st, ys)):
        last = i == 5
        b += box(x, y, w, h, s, cls="bx acc" if last else "bx", tcls="t acct" if last else "t")
        if i < 5:
            b += line(p, [(x+w/2, y+h), (x+w/2, ys[i+1]-2)], ev[i], x+w/2+12, y+h+25, anchor="start")
    b += box(640, ys[5], 250, h, "OUT_OF_SERVICE", cls="bx acc", tcls="t acct")
    b += line(p, [(x+w, ys[5]+25), (638, ys[5]+25)], "REVOKED, 4001, 4004, cert expired", 465, ys[5]+17, acc=True)
    b += line(p, [(765, ys[5]), (765, ys[2]+25), (x+w+2, ys[2]+25)], "admin signs in: replace kiosk", 520, ys[2]+17, dash=True)
    b += line(p, [(x, ys[5]+25), (30, ys[5]+25), (30, ys[1]+25), (x-2, ys[1]+25)], dash=True)
    b += f'<text x="22" y="{ys[3]+40}" class="s" transform="rotate(-90 22 {ys[3]+40})" text-anchor="middle">URL/belt change, revoke, replace: wipe keys</text>'
    b += box(560, 40, 400, 150, "", cls="note")
    notes = ["Before READY the app shows the admin flow,", "at the first unfinished step.",
             "Enrolment calls use normal TLS + admin token;", "runtime calls use mTLS from READY on.",
             "Rotation (admin): new key → both in JWKS →", "switch at usable_from → retire old."]
    for i, n in enumerate(notes):
        b += f'<text x="580" y="{68+i*21}" class="s">{e(n)}</text>'
    return svg(p, 1000, 530, "Setup states from NO_BACKEND to READY, with Out of service on revocation and a key wipe when the URL or belt changes.", b)

# ---------- D3 connection and session ----------
def d3():
    p = "d3"; b = ""
    y, h = 80, 64
    bx = [(20,170), (280,170), (540,180), (810,180)]
    st = [("Connecting", "mTLS :9443, /status"), ("Welcome", "connected, no session"),
          ("Session: anonymous", "public questions"), ("Session: verified", "1–3 bags by suffix")]
    for (xx, w), (t, s) in zip(bx, st): b += box(xx, y, w, h, t, s)
    b += line(p, [(190, y+32), (278, y+32)], "READY", 234, y+24)
    b += line(p, [(450, y+32), (538, y+32)], "first message", 494, y+24)
    b += line(p, [(720, y+20), (808, y+20)], "scan.accepted", 764, y+12)
    b += line(p, [(810, y+46), (722, y+46)], "session.reset", 766, y+62)
    b += line(p, [(900, y+h), (900, 200), (365, 200), (365, y+h+2)], "session.ended + close 1000: clear screen", 632, 218, acc=True)
    b += f'<path d="M630,{y+h} L630,200" class="ln acc"/>'
    b += box(20, 300, 170, h, "Reconnecting", "backoff 1, 2, 4 … 60 s")
    b += line(p, [(105, 298), (105, y+h+2)], "retry", 115, 240, anchor="start")
    b += '<circle cx="960" cy="262" r="4" class="accf"/>'
    b += line(p, [(960, 262), (240, 262), (240, 332), (192, 332)], "from any state: lost, 1001, 4003, no pong in 10 s: clear screen", 600, 254, acc=True)
    b += '<circle cx="400" cy="290" r="4" fill="currentColor"/>'
    b += line(p, [(400, 290), (400, 352), (538, 352)], "from any state", 410, 312, anchor="start", dash=True)
    b += box(540, 320, 450, h, "Stopped", "4001, 4004, REVOKED, cert expired → Out of service · 4002 → retry 60 s")
    b += f'<text x="20" y="40" class="s">Passenger content is cleared on every red arrow, and the app never shows it while disconnected.</text>'
    return svg(p, 1000, 410, "Runtime connection states: Connecting, Welcome, an anonymous or verified session, Reconnecting with backoff, and Stopped for close codes that need an admin.", b)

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

def d4():
    p = "d4"
    lanes = [("Passenger", ""), ("Screens", "Conversation, Tag input"), ("SessionController", ""),
             ("ScanController", "+ Keystore"), ("kiosk-backend", "WebSocket :9443")]
    S = [("m",0,1,"types “where is my bag?”"), ("m",1,2,"send(text)"), ("m",2,4,"user.message"),
         ("m",4,2,"user.message.accepted (masked) · agent.status"),
         ("m",4,2,"scan.request {request_id, nonce, allow_manual}"), ("m",2,1,"open tag input until expires_in_s"),
         ("m",0,1,"scans receipt (demo: types)"), ("m",1,3,"raw tag + request"),
         ("note",3,"check ^[012][0-9]{9}$"), ("note",3,"sign ES256: nonce, sub, jti, iat=nbf, exp", 1),
         ("m",3,2,"assertion; raw tag dropped", "acc"), ("m",2,4,"scan.result {request_id, assertion}", "acc"),
         ("m",4,2,"scan.accepted {tag_suffix}"), ("m",4,2,"agent.card {bag_journey} · agent.message"),
         ("m",2,1,"close input; draw card natively"),
         ("note",2,"scan.rejected invalid: same request, retry · expired / withdrawn: close input")]
    b, H = seq(p, lanes, S)
    return svg(p, 1000, H, "Bag question: the app opens the tag input only on scan.request, signs the tag in the Keystore with the request's nonce, and sends only the signed assertion.", b)

def d5():
    p = "d5"
    lanes = [("Passenger", ""), ("VoiceController", "+ Screens"), ("Pipecat client", "SmallWebRTC"),
             ("kiosk-backend", "WebSocket :9443"), ("kiosk-backend", "voice :8443")]
    S = [("m",0,1,"taps mic"), ("m",1,3,"voice.start"), ("m",3,1,"voice.ready {offer_url, voice_token, ice}"),
         ("m",1,2,"connect(offer_url, token, ice)"), ("m",2,4,"POST offer + voice_token"),
         ("m",4,2,"audio both ways (WebRTC)", "acc", "both"),
         ("m",3,1,"voice.transcript partial (digits as •••)"), ("m",3,1,"voice.transcript final + turn_id"),
         ("m",3,1,"agent.delta … agent.message {spoken}"), ("note",2,"answer is played as audio", 1),
         ("m",0,1,"taps Stop"), ("m",1,3,"agent.stop {turn_id}"), ("m",4,2,"speech stops", "acc"),
         ("m",1,3,"voice.stop → voice.stopped (token ends)")]
    b, H = seq(p, lanes, S)
    return svg(p, 1000, H, "Voice: text and control stay on the WebSocket; only audio goes over WebRTC, set up with a short-lived voice token from voice.ready.", b)

def d6():
    p = "d6"
    lanes = [("Belt admin", ""), ("Kiosk app", "EnrolmentController"), ("Android Keystore", ""),
             ("kiosk-backend", "REST :8443"), ("ThunderID", "")]
    S = [("m",0,1,"enters backend URL"), ("m",1,3,"GET /v1/kiosk-config"), ("m",3,1,"issuer, client_id (TLS cert checked)"),
         ("m",1,4,"AppAuth: code + PKCE, scope kiosk:enroll"), ("m",4,1,"admin access token"),
         ("m",1,3,"GET /v1/belts → admin picks belt"), ("m",1,3,"POST /v1/kiosks {belt, replace?}"),
         ("m",3,1,"kiosk-belt-NN, pending"), ("m",1,2,"generate mTLS key (P-256)", "acc"),
         ("m",1,3,"POST mtls-certificates (CSR)"), ("m",3,1,"device certificate"),
         ("m",1,2,"generate signing key", "acc"), ("m",1,3,"GET nonce → POST signing-keys (signed nonce)"),
         ("m",3,1,"kid, usable_from = +120 s"), ("note",1,"wait for usable_from → READY → connect mTLS :9443", 1)]
    b, H = seq(p, lanes, S)
    return svg(p, 1000, H, "First run: backend URL, admin login with PKCE, belt choice, then two Keystore keys registered; READY once the signing key is usable.", b)

FIGS = [
 ("layers", "Layers", "One screen layer, two state holders, five controllers",
  "Screens only observe state; controllers write it. Each controller owns one job and one adapter. Passenger data lives only in SessionState (memory); only setup data is persisted. Both private keys stay in the Keystore; ScanController asks it to sign.", d1()),
 ("setup", "Setup states", "The app is a kiosk only from READY",
  "First-run steps, each persisted, so a restart resumes at the first unfinished one. Revocation, close codes 4001/4004 or an expired certificate lead to Out of service, which only an admin clears.", d2()),
 ("runtime", "Connection and session", "Every way out of a session clears the screen",
  "From READY the app holds one mTLS WebSocket. A session starts with the first message and ends on session.ended, a lost connection or a stop code. Red arrows clear passenger content.", d3()),
 ("scan", "Bag question", "The app never sends a plain tag",
  "The tag input opens only on scan.request. The raw tag is checked, signed in the Keystore with the request's nonce, and dropped; only the signed assertion leaves the app.", d4()),
 ("voice", "Voice", "Audio on WebRTC, everything else on the WebSocket",
  "voice.ready hands the Pipecat client a one-connection voice token. Transcripts, answers and Stop stay on the WebSocket, so text and voice turns share one path and one masker.", d5()),
 ("enrol", "First run", "Two keys, generated on the tablet, registered with proof",
  "Enrolment uses normal TLS and the admin's token, because no device certificate exists yet. Both keys are generated in the Keystore; only public keys and a CSR leave the tablet.", d6()),
]

nav = "".join(f'<a href="#{i}">{e(t)}</a>' for i, t, *_ in FIGS)
figs = "".join(f'<section id="{i}"><h2>{e(h)}</h2><figure>{s}<figcaption>{e(c)}</figcaption></figure></section>'
               for i, t, h, c, s in FIGS)

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kiosk app architecture</title>
<meta name="claude:search" content="Draft architecture diagrams for an Android kiosk app at an airport baggage belt. Six hand-drawn SVG figures: app layers, setup state machine, connection and session states, a bag scan sequence, a voice sequence and first-run enrolment. Reads like an engineering design review sheet.">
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
<h1>Kiosk app architecture</h1>
<p class="lead">The tablet app is a thin, strict client: it draws what kiosk-backend sends, holds passenger data in memory only, and its one security job is signing scans with a key that never leaves the Keystore.</p>
<p class="draft">Draft for review, 2026-12-26. Kotlin + Jetpack Compose. Message names follow kiosk-session.asyncapi.yaml and kiosk-backend.openapi.yaml.</p>
<nav class="scroll">{nav}</nav>
</header>
<main>{figs}</main>
<footer>Red marks what the security argument depends on: the Keystore, memory-only passenger state, signed scans and screen clearing.</footer>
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
