"""Built-in sample sketches and offline demo outputs.

The sample "napkin sketches" are drawn with PIL at runtime (jittered lines
for a hand-drawn feel), so the repo ships no binary assets.  The demo
layout/HTML pairs let the whole app run end-to-end with no API key.
"""

from __future__ import annotations

import io
import json
import random

from PIL import Image, ImageDraw, ImageFont

INK = (43, 45, 66)
PAPER = (253, 249, 240)
STAIN = (226, 208, 181)


# --------------------------------------------------------------------------- #
# Hand-drawn-style primitives
# --------------------------------------------------------------------------- #

def _font(size: int):
    """Best-effort handwriting-looking font, falling back gracefully."""
    for name in ("segoepr.ttf", "comic.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _jline(d, rng, x1, y1, x2, y2, w=3, ink=INK):
    """A line drawn twice with jitter so it looks marker-sketched."""
    for _ in range(2):
        d.line([(x1 + rng.uniform(-2, 2), y1 + rng.uniform(-2, 2)),
                (x2 + rng.uniform(-2, 2), y2 + rng.uniform(-2, 2))],
               fill=ink, width=w)


def _jrect(d, rng, x1, y1, x2, y2, w=3, ink=INK):
    _jline(d, rng, x1, y1, x2, y1, w, ink)
    _jline(d, rng, x2, y1, x2, y2, w, ink)
    _jline(d, rng, x2, y2, x1, y2, w, ink)
    _jline(d, rng, x1, y2, x1, y1, w, ink)


def _squiggles(d, rng, x, y, width, lines=3, gap=15, ink=INK):
    """Rows of wavy strokes standing in for body text."""
    for i in range(lines):
        yy = y + i * gap
        end = x + width * (1.0 if i < lines - 1 else rng.uniform(0.55, 0.8))
        xx = x
        while xx < end:
            seg = min(rng.uniform(18, 30), end - xx)
            d.line([(xx, yy + rng.uniform(-1.5, 1.5)),
                    (xx + seg, yy + rng.uniform(-1.5, 1.5))],
                   fill=ink, width=2)
            xx += seg


def _image_box(d, rng, x1, y1, x2, y2):
    """Rectangle with an X through it — the universal 'image goes here'."""
    _jrect(d, rng, x1, y1, x2, y2)
    _jline(d, rng, x1, y1, x2, y2, w=2)
    _jline(d, rng, x2, y1, x1, y2, w=2)


def _arrow(d, rng, x1, y1, x2, y2):
    _jline(d, rng, x1, y1, x2, y2, w=2)
    dx, dy = x2 - x1, y2 - y1
    n = max((dx * dx + dy * dy) ** 0.5, 1)
    ux, uy = dx / n, dy / n
    for side in (1, -1):
        hx = x2 - 14 * ux + side * 8 * -uy
        hy = y2 - 14 * uy + side * 8 * ux
        _jline(d, rng, x2, y2, hx, hy, w=2)


def _coffee_stain(d, cx, cy, r):
    for rr in (r, r - 6):
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=STAIN, width=3)


# --------------------------------------------------------------------------- #
# Sample sketch #1 — SaaS landing page
# --------------------------------------------------------------------------- #

def landing_sketch() -> bytes:
    rng = random.Random(42)
    img = Image.new("RGB", (1000, 740), PAPER)
    d = ImageDraw.Draw(img)
    _coffee_stain(d, 900, 90, 58)

    # navbar
    _jrect(d, rng, 40, 40, 960, 100)
    d.text((62, 52), "LOGO", font=_font(30), fill=INK)
    for lx in (600, 680, 760):
        _jline(d, rng, lx, 72, lx + 48, 72, w=3)
    _jrect(d, rng, 830, 52, 946, 90)
    d.text((846, 58), "SIGN UP", font=_font(19), fill=INK)

    # hero
    d.text((60, 140), "BUILD FASTER", font=_font(46), fill=INK)
    _jline(d, rng, 62, 212, 400, 212, w=4)
    _squiggles(d, rng, 62, 245, 330, lines=3)
    _jrect(d, rng, 60, 320, 205, 366)
    d.text((78, 328), "TRY FREE", font=_font(19), fill=INK)
    _jrect(d, rng, 222, 320, 360, 366)
    d.text((252, 328), "DEMO", font=_font(19), fill=INK)
    _image_box(d, rng, 560, 140, 950, 392)

    # annotation
    d.text((355, 425), "make this pop!!", font=_font(24), fill=INK)
    _arrow(d, rng, 350, 432, 190, 378)

    # features
    d.text((60, 452), "FEATURES", font=_font(27), fill=INK)
    for cx1 in (60, 365, 670):
        cx2 = cx1 + 280
        _jrect(d, rng, cx1, 500, cx2, 655)
        icx = cx1 + 44
        d.ellipse([icx - 20, 520, icx + 20, 560], outline=INK, width=3)
        _jline(d, rng, cx1 + 80, 540, cx2 - 30, 540, w=3)
        _squiggles(d, rng, cx1 + 22, 585, cx2 - cx1 - 45, lines=3)

    # footer
    _jline(d, rng, 40, 690, 960, 690, w=3)
    d.text((400, 698), "(c) napkin co.", font=_font(18), fill=INK)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# --------------------------------------------------------------------------- #
# Sample sketch #2 — login screen
# --------------------------------------------------------------------------- #

def login_sketch() -> bytes:
    rng = random.Random(7)
    img = Image.new("RGB", (820, 720), PAPER)
    d = ImageDraw.Draw(img)
    _coffee_stain(d, 110, 640, 52)

    d.text((225, 55), "WELCOME BACK", font=_font(42), fill=INK)
    _jrect(d, rng, 180, 140, 640, 640)

    d.text((215, 168), "EMAIL", font=_font(20), fill=INK)
    _jrect(d, rng, 215, 205, 605, 250)
    d.text((215, 268), "PASSWORD", font=_font(20), fill=INK)
    _jrect(d, rng, 215, 305, 605, 350)

    _jrect(d, rng, 215, 382, 241, 408)
    d.text((252, 380), "remember me", font=_font(19), fill=INK)

    _jrect(d, rng, 215, 438, 605, 494)
    d.text((362, 450), "LOG IN", font=_font(26), fill=INK)

    d.text((322, 516), "forgot password?", font=_font(18), fill=INK)
    _jline(d, rng, 324, 545, 494, 545, w=2)

    _jline(d, rng, 215, 578, 385, 578, w=2)
    d.text((398, 562), "or", font=_font(19), fill=INK)
    _jline(d, rng, 438, 578, 605, 578, w=2)

    _jrect(d, rng, 215, 598, 398, 632)
    d.text((262, 602), "GOOGLE", font=_font(17), fill=INK)
    _jrect(d, rng, 420, 598, 605, 632)
    d.text((472, 602), "GITHUB", font=_font(17), fill=INK)

    d.text((195, 662), "keep it simple + centered!", font=_font(21), fill=INK)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


# --------------------------------------------------------------------------- #
# Offline demo layouts (what the vision model would return)
# --------------------------------------------------------------------------- #

DEMO_LAYOUTS = {
    "landing": {
        "page_title": "LaunchPad",
        "page_type": "landing",
        "vibe": "confident SaaS landing page pushing a free trial",
        "color_hints": [],
        "annotations": ["make this pop!! (arrow at the TRY FREE button)"],
        "sections": [
            {"kind": "navbar", "layout": "row",
             "description": "logo left, links center-right, signup button",
             "elements": [
                 {"type": "logo", "label": "LOGO", "hint": ""},
                 {"type": "link", "label": "Product", "hint": ""},
                 {"type": "link", "label": "Pricing", "hint": ""},
                 {"type": "link", "label": "Docs", "hint": ""},
                 {"type": "button", "label": "SIGN UP",
                  "hint": "primary, top-right"}]},
            {"kind": "hero", "layout": "grid-2",
             "description": "big headline + copy + two CTAs, image right",
             "elements": [
                 {"type": "heading", "label": "BUILD FASTER",
                  "hint": "underlined for emphasis"},
                 {"type": "text", "label": "supporting paragraph", "hint": ""},
                 {"type": "button", "label": "TRY FREE",
                  "hint": "primary — annotation says make this pop"},
                 {"type": "button", "label": "DEMO", "hint": "secondary"},
                 {"type": "image", "label": "product screenshot",
                  "hint": "large, right half"}]},
            {"kind": "features", "layout": "grid-3",
             "description": "three cards: icon, title, blurb",
             "elements": [
                 {"type": "card", "label": "feature 1",
                  "hint": "circle icon + title + text"},
                 {"type": "card", "label": "feature 2", "hint": "same"},
                 {"type": "card", "label": "feature 3", "hint": "same"}]},
            {"kind": "footer", "layout": "row",
             "description": "thin footer with copyright",
             "elements": [
                 {"type": "text", "label": "© napkin co.", "hint": ""}]},
        ],
    },
    "login": {
        "page_title": "Welcome Back",
        "page_type": "form",
        "vibe": "clean centered login card",
        "color_hints": [],
        "annotations": ["keep it simple + centered!"],
        "sections": [
            {"kind": "form", "layout": "column",
             "description": "centered card: title, email/password, options, "
                            "login button, social sign-in",
             "elements": [
                 {"type": "heading", "label": "WELCOME BACK", "hint": ""},
                 {"type": "input", "label": "Email", "hint": "labelled"},
                 {"type": "input", "label": "Password", "hint": "labelled"},
                 {"type": "checkbox", "label": "remember me", "hint": ""},
                 {"type": "button", "label": "LOG IN",
                  "hint": "primary, full width"},
                 {"type": "link", "label": "forgot password?",
                  "hint": "underlined, centered"},
                 {"type": "divider", "label": "or", "hint": ""},
                 {"type": "button", "label": "Google",
                  "hint": "social, half width"},
                 {"type": "button", "label": "GitHub",
                  "hint": "social, half width"}]},
        ],
    },
}


# --------------------------------------------------------------------------- #
# Offline demo HTML (what the coder model would return)
# --------------------------------------------------------------------------- #

DEMO_HTML = {
    "landing": """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>LaunchPad — Build faster</title>
<style>
:root{
  --ink:#111827;--muted:#6b7280;--bg:#ffffff;--soft:#f4f5fb;
  --accent:#4f46e5;--accent-2:#7c3aed;--ring:rgba(79,70,229,.35);
  --radius:14px;
}
*{margin:0;padding:0;box-sizing:border-box}
html{scroll-behavior:smooth}
body{font-family:'Inter',system-ui,-apple-system,'Segoe UI',sans-serif;
  color:var(--ink);background:var(--bg);line-height:1.6}
a{color:inherit;text-decoration:none}
.wrap{max-width:1120px;margin:0 auto;padding:0 24px}
header{position:sticky;top:0;background:rgba(255,255,255,.85);
  backdrop-filter:blur(10px);border-bottom:1px solid #eef0f4;z-index:10}
.nav{display:flex;align-items:center;gap:28px;height:68px}
.logo{font-weight:800;font-size:1.25rem;letter-spacing:-.02em;
  display:flex;align-items:center;gap:8px}
.logo-mark{width:26px;height:26px;border-radius:8px;
  background:linear-gradient(135deg,var(--accent),var(--accent-2))}
.nav nav{margin-left:auto;display:flex;gap:26px}
.nav nav a{color:var(--muted);font-weight:500;transition:color .2s}
.nav nav a:hover,.nav nav a:focus-visible{color:var(--ink)}
.btn{display:inline-block;padding:12px 22px;border-radius:10px;
  font-weight:600;border:1px solid transparent;cursor:pointer;
  transition:transform .15s,box-shadow .2s,background .2s;font-size:.95rem}
.btn:focus-visible{outline:3px solid var(--ring);outline-offset:2px}
.btn-primary{background:linear-gradient(135deg,var(--accent),var(--accent-2));
  color:#fff;box-shadow:0 8px 20px -8px var(--ring)}
.btn-primary:hover{transform:translateY(-2px);
  box-shadow:0 14px 28px -8px var(--ring)}
.btn-ghost{border-color:#e2e4ea;color:var(--ink);background:#fff}
.btn-ghost:hover{background:var(--soft)}
.menu-btn{margin-left:auto;display:none;background:none;border:0;
  font-size:1.6rem;cursor:pointer}
.hero{display:grid;grid-template-columns:1.05fr 1fr;gap:56px;
  align-items:center;padding:88px 0 72px}
.kicker{display:inline-block;background:var(--soft);color:var(--accent);
  font-weight:600;font-size:.8rem;letter-spacing:.08em;text-transform:uppercase;
  padding:6px 12px;border-radius:999px;margin-bottom:18px}
h1{font-size:clamp(2.4rem,5vw,3.6rem);line-height:1.08;
  letter-spacing:-.03em;font-weight:800}
h1 em{font-style:normal;background:linear-gradient(135deg,var(--accent),
  var(--accent-2));-webkit-background-clip:text;background-clip:text;
  color:transparent;text-decoration:underline;
  text-decoration-color:rgba(124,58,237,.35);text-underline-offset:8px}
.hero p{color:var(--muted);font-size:1.1rem;margin:20px 0 30px;max-width:46ch}
.cta-row{display:flex;gap:14px;flex-wrap:wrap}
.shot{border-radius:var(--radius);overflow:hidden;
  box-shadow:0 30px 60px -25px rgba(17,24,39,.35);border:1px solid #eef0f4}
.shot-bar{display:flex;gap:6px;padding:10px 14px;background:#f8f9fc;
  border-bottom:1px solid #eef0f4}
.shot-bar i{width:10px;height:10px;border-radius:50%;background:#e4e6ec}
.shot-bar i:first-child{background:#fda4af}
.shot-bar i:nth-child(2){background:#fcd34d}
.shot-bar i:nth-child(3){background:#86efac}
.shot-body{height:280px;background:
  linear-gradient(160deg,#eef2ff 0%,#f5f3ff 45%,#ecfeff 100%);
  position:relative}
.shot-body::before{content:"";position:absolute;inset:24px 24px auto 24px;
  height:16px;border-radius:6px;background:rgba(79,70,229,.25)}
.shot-body::after{content:"";position:absolute;inset:56px 96px auto 24px;
  height:120px;border-radius:10px;
  background:linear-gradient(135deg,rgba(79,70,229,.5),rgba(124,58,237,.5))}
.features{padding:56px 0 88px}
.features h2{font-size:2rem;letter-spacing:-.02em;margin-bottom:8px}
.features .sub{color:var(--muted);margin-bottom:36px}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:22px}
.card{background:#fff;border:1px solid #eef0f4;border-radius:var(--radius);
  padding:28px;transition:transform .2s,box-shadow .2s}
.card:hover{transform:translateY(-4px);
  box-shadow:0 20px 40px -20px rgba(17,24,39,.25)}
.card .icon{width:46px;height:46px;border-radius:12px;display:grid;
  place-items:center;font-size:1.3rem;background:var(--soft);
  margin-bottom:16px}
.card h3{font-size:1.1rem;margin-bottom:8px}
.card p{color:var(--muted);font-size:.95rem}
footer{border-top:1px solid #eef0f4;padding:26px 0;color:var(--muted);
  font-size:.9rem;display:flex}
footer .wrap{display:flex;justify-content:space-between;gap:16px;
  flex-wrap:wrap;width:100%}
@media(max-width:880px){
  .hero{grid-template-columns:1fr;padding:56px 0 40px;gap:36px}
  .grid{grid-template-columns:1fr}
  .nav nav{display:none;position:absolute;top:68px;left:0;right:0;
    background:#fff;flex-direction:column;padding:18px 24px;
    border-bottom:1px solid #eef0f4}
  .nav nav.open{display:flex}
  .menu-btn{display:block}
  .nav .btn{display:none}
}
</style>
</head>
<body>
<header>
  <div class="wrap nav">
    <a class="logo" href="#"><span class="logo-mark"></span>LaunchPad</a>
    <nav id="menu">
      <a href="#features">Product</a>
      <a href="#features">Pricing</a>
      <a href="#features">Docs</a>
    </nav>
    <a class="btn btn-primary" href="#">Sign up</a>
    <button class="menu-btn" aria-label="Open menu"
      onclick="document.getElementById('menu').classList.toggle('open')">☰</button>
  </div>
</header>
<main>
  <section class="wrap hero">
    <div>
      <span class="kicker">Now in public beta</span>
      <h1>Build <em>faster</em>.<br>Ship sooner.</h1>
      <p>LaunchPad turns your rough ideas into production-ready projects in
         minutes, not weeks. Plan, prototype and publish from one place.</p>
      <div class="cta-row">
        <a class="btn btn-primary" href="#">Try free →</a>
        <a class="btn btn-ghost" href="#">Watch demo</a>
      </div>
    </div>
    <div class="shot" role="img" aria-label="Product screenshot placeholder">
      <div class="shot-bar"><i></i><i></i><i></i></div>
      <div class="shot-body"></div>
    </div>
  </section>
  <section class="wrap features" id="features">
    <h2>Everything you need to launch</h2>
    <p class="sub">Three reasons teams pick LaunchPad.</p>
    <div class="grid">
      <div class="card"><div class="icon">⚡</div>
        <h3>Instant setup</h3>
        <p>Zero-config projects that deploy on first push. Your idea is live
           before the coffee cools.</p></div>
      <div class="card"><div class="icon">🧩</div>
        <h3>Composable blocks</h3>
        <p>Snap together auth, payments and data like building blocks — no
           boilerplate required.</p></div>
      <div class="card"><div class="icon">📈</div>
        <h3>Built-in analytics</h3>
        <p>Understand what users do from day one with privacy-friendly,
           real-time insights.</p></div>
    </div>
  </section>
</main>
<footer>
  <div class="wrap">
    <span>© 2026 napkin co. All rights reserved.</span>
    <span>Made with ☕ on an actual napkin</span>
  </div>
</footer>
</body>
</html>""",
    "login": """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Welcome back — Sign in</title>
<style>
:root{
  --card:rgba(255,255,255,.07);--line:rgba(255,255,255,.14);
  --ink:#eef1f8;--muted:#9aa3b5;--accent:#8b5cf6;--accent-2:#06b6d4;
}
*{margin:0;padding:0;box-sizing:border-box}
body{min-height:100vh;display:grid;place-items:center;padding:32px 16px;
  font-family:'Inter',system-ui,-apple-system,'Segoe UI',sans-serif;
  background:#0b1020;color:var(--ink);position:relative;overflow-x:hidden}
body::before,body::after{content:"";position:fixed;border-radius:50%;
  filter:blur(90px);opacity:.5;z-index:0;pointer-events:none}
body::before{width:420px;height:420px;top:-120px;left:-100px;
  background:radial-gradient(circle,#7c3aed,transparent 70%)}
body::after{width:460px;height:460px;bottom:-140px;right:-120px;
  background:radial-gradient(circle,#0ea5e9,transparent 70%)}
.card{position:relative;z-index:1;width:100%;max-width:420px;
  background:var(--card);border:1px solid var(--line);border-radius:20px;
  padding:40px 36px;backdrop-filter:blur(18px);
  box-shadow:0 40px 80px -30px rgba(0,0,0,.6)}
h1{font-size:1.7rem;letter-spacing:-.02em;text-align:center}
.sub{color:var(--muted);text-align:center;font-size:.95rem;
  margin:8px 0 28px}
label{display:block;font-size:.82rem;font-weight:600;color:var(--muted);
  letter-spacing:.04em;text-transform:uppercase;margin:0 0 7px}
.field{margin-bottom:18px}
input[type=email],input[type=password]{width:100%;padding:13px 15px;
  border-radius:11px;border:1px solid var(--line);background:rgba(0,0,0,.25);
  color:var(--ink);font-size:1rem;transition:border .2s,box-shadow .2s}
input:focus{outline:none;border-color:var(--accent);
  box-shadow:0 0 0 4px rgba(139,92,246,.25)}
.row{display:flex;justify-content:space-between;align-items:center;
  margin:4px 0 22px;font-size:.9rem;color:var(--muted)}
.row label{display:flex;align-items:center;gap:8px;margin:0;
  text-transform:none;letter-spacing:0;font-weight:500;font-size:.9rem;
  cursor:pointer}
.row input{accent-color:var(--accent);width:16px;height:16px}
button{width:100%;padding:14px;border:0;border-radius:11px;cursor:pointer;
  font-size:1rem;font-weight:700;color:#fff;
  background:linear-gradient(135deg,var(--accent),var(--accent-2));
  box-shadow:0 12px 28px -10px rgba(139,92,246,.6);
  transition:transform .15s,box-shadow .2s}
button:hover{transform:translateY(-2px);
  box-shadow:0 18px 34px -10px rgba(139,92,246,.7)}
button:focus-visible{outline:3px solid rgba(139,92,246,.5);outline-offset:2px}
.forgot{display:block;text-align:center;margin:18px 0 4px;
  color:var(--muted);font-size:.9rem;text-decoration:underline;
  text-underline-offset:4px;transition:color .2s}
.forgot:hover{color:var(--ink)}
.divider{display:flex;align-items:center;gap:14px;color:var(--muted);
  font-size:.85rem;margin:20px 0}
.divider::before,.divider::after{content:"";flex:1;height:1px;
  background:var(--line)}
.social{display:grid;grid-template-columns:1fr 1fr;gap:12px}
.social a{display:flex;align-items:center;justify-content:center;gap:9px;
  padding:12px;border-radius:11px;border:1px solid var(--line);
  color:var(--ink);text-decoration:none;font-weight:600;font-size:.92rem;
  background:rgba(255,255,255,.04);transition:background .2s,transform .15s}
.social a:hover{background:rgba(255,255,255,.1);transform:translateY(-1px)}
.social svg{width:18px;height:18px;fill:currentColor}
@media(max-width:420px){.card{padding:30px 22px}}
</style>
</head>
<body>
<main class="card">
  <h1>Welcome back</h1>
  <p class="sub">Sign in to pick up right where you left off.</p>
  <form onsubmit="event.preventDefault()">
    <div class="field">
      <label for="email">Email</label>
      <input id="email" type="email" placeholder="you@example.com"
             autocomplete="email" required>
    </div>
    <div class="field">
      <label for="pass">Password</label>
      <input id="pass" type="password" placeholder="••••••••"
             autocomplete="current-password" required>
    </div>
    <div class="row">
      <label><input type="checkbox" checked> Remember me</label>
    </div>
    <button type="submit">Log in</button>
  </form>
  <a class="forgot" href="#">Forgot password?</a>
  <div class="divider">or continue with</div>
  <div class="social">
    <a href="#"><svg viewBox="0 0 24 24"><path d="M21.35 11.1H12v2.9h5.4c-.53
      2.5-2.62 3.9-5.4 3.9a6 6 0 1 1 0-12c1.53 0 2.9.55 3.98
      1.54l2.14-2.14A9 9 0 1 0 12 21c4.6 0 8.85-3.3 8.85-9
      0-.3-.03-.6-.08-.9z"/></svg>Google</a>
    <a href="#"><svg viewBox="0 0 24 24"><path d="M12 .5A11.5 11.5 0 0 0 8.4
      22.9c.6.1.8-.3.8-.6v-2c-3.2.7-3.9-1.4-3.9-1.4-.5-1.3-1.3-1.7-1.3-1.7-1-.7.1-.7.1-.7
      1.2.1 1.8 1.2 1.8 1.2 1 1.8 2.8 1.3 3.5 1 .1-.8.4-1.3.7-1.6-2.6-.3-5.3-1.3-5.3-5.7
      0-1.3.4-2.3 1.2-3.1-.1-.3-.5-1.5.1-3.1 0 0 1-.3 3.2 1.2a11 11 0 0 1
      5.8 0C17.3 4.6 18.3 5 18.3 5c.6 1.6.2 2.8.1 3.1.7.8 1.2
      1.8 1.2 3.1 0 4.4-2.7 5.4-5.3 5.7.4.4.8 1.1.8 2.2v3.2c0
      .3.2.7.8.6A11.5 11.5 0 0 0 12 .5z"/></svg>GitHub</a>
  </div>
</main>
</body>
</html>""",
}


# --------------------------------------------------------------------------- #
# Public interface
# --------------------------------------------------------------------------- #

SAMPLES = {
    "landing": {
        "label": "🚀 SaaS landing page",
        "blurb": "Navbar, hero with CTA buttons, feature cards, footer — "
                 "plus a 'make this pop!!' note.",
        "sketch": landing_sketch,
    },
    "login": {
        "label": "🔐 Login screen",
        "blurb": "Centered card with inputs, remember-me, social sign-in — "
                 "and a 'keep it simple' note.",
        "sketch": login_sketch,
    },
}


def demo_result(sample_key: str, theme: str = "✨ Clean & minimal") -> dict:
    """A canned pipeline result so the app works with no API key."""
    key = sample_key if sample_key in DEMO_HTML else "landing"
    layout = DEMO_LAYOUTS[key]
    return {
        "html": DEMO_HTML[key],
        "layout": layout,
        "raw_vision": json.dumps(layout, indent=2),
        "meta": {
            "provider": "Demo mode (no API key)",
            "vision_model": "built-in demo",
            "coder_model": "built-in demo",
            "theme": theme,
            "vision_secs": 0.0,
            "code_secs": 0.0,
            "total_secs": 0.0,
            "demo": True,
        },
    }
