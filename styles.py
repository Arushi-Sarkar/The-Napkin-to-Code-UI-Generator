"""App chrome: custom CSS for the Streamlit UI and the device-frame
wrapper used to show generated pages inside a browser/tablet/phone mockup."""

from __future__ import annotations

import html as html_lib

APP_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Caveat:wght@600;700&family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

/* ---- hero header ---- */
.napkin-hero {
  padding: 1.6rem 2rem 1.5rem;
  border-radius: 18px;
  background:
    radial-gradient(circle at 12% 0%, rgba(232,93,61,.14), transparent 42%),
    radial-gradient(circle at 88% 110%, rgba(79,70,229,.12), transparent 40%),
    #fffdf8;
  border: 2px dashed #d9cdb8;
  margin-bottom: 1.1rem;
  position: relative;
}
.napkin-hero h1 {
  font-family: 'Caveat', cursive;
  font-size: 3rem;
  line-height: 1.05;
  margin: 0 0 .3rem 0;
  color: #2b2d42;
}
.napkin-hero h1 .arrow { color: #e85d3d; }
.napkin-hero h1 .code {
  background: linear-gradient(120deg, #4f46e5, #7c3aed);
  -webkit-background-clip: text; background-clip: text; color: transparent;
  font-family: 'Inter', sans-serif; font-weight: 800;
  font-size: 2.2rem; letter-spacing: -0.02em; vertical-align: middle;
}
.napkin-hero p { color: #6b6455; margin: 0; font-size: 1.02rem; }
.napkin-hero .steps {
  margin-top: .8rem; display: flex; gap: .45rem; flex-wrap: wrap;
}
.napkin-hero .step {
  font-size: .8rem; font-weight: 600; color: #5a5348;
  background: #f4eee2; border: 1px solid #e4dac6;
  padding: .28rem .7rem; border-radius: 999px;
}

/* ---- generic cards / chips ---- */
.napkin-chip {
  display: inline-block; font-size: .8rem; font-weight: 600;
  padding: .25rem .65rem; border-radius: 999px; margin: 0 .3rem .3rem 0;
}
.chip-ok   { background: #e7f6ec; color: #1a7f3c; border: 1px solid #bfe6cc; }
.chip-warn { background: #fdf3e0; color: #9a6b15; border: 1px solid #f0dfba; }
.chip-info { background: #eef0ff; color: #4338ca; border: 1px solid #d8dcff; }

.result-meta {
  font-size: .84rem; color: #77705f; padding: .35rem 0 .1rem;
}

/* ---- buttons ---- */
.stButton > button[kind="primary"], .stButton > button[data-testid="baseButton-primary"] {
  border-radius: 12px;
  font-weight: 700;
  box-shadow: 0 8px 20px -8px rgba(232,93,61,.55);
  transition: transform .12s ease, box-shadow .2s ease;
}
.stButton > button[kind="primary"]:hover {
  transform: translateY(-2px);
  box-shadow: 0 14px 26px -8px rgba(232,93,61,.6);
}
.stButton > button { border-radius: 12px; }
.stDownloadButton > button { border-radius: 12px; font-weight: 600; }

/* ---- file uploader dropzone ---- */
[data-testid="stFileUploaderDropzone"] {
  border: 2px dashed #d9cdb8;
  border-radius: 14px;
  background: #fffdf8;
}

/* ---- tabs ---- */
.stTabs [data-baseweb="tab"] { font-weight: 600; }

/* ---- sidebar ---- */
[data-testid="stSidebar"] {
  border-right: 1px solid #eee6d6;
}
[data-testid="stSidebar"] .stMarkdown h3 { margin-bottom: .2rem; }

/* ---- images get soft frames ---- */
[data-testid="stImage"] img {
  border-radius: 12px;
  border: 1px solid #e8e0cf;
  box-shadow: 0 10px 24px -14px rgba(43,45,66,.35);
}

/* ---- history thumbnails ---- */
.hist-caption { font-size: .78rem; color: #8a836f; margin-top: .15rem; }
</style>
"""

HERO_HTML = """
<div class="napkin-hero">
  <h1>Napkin <span class="arrow">→</span>
      <span class="code">&lt;/code&gt;</span></h1>
  <p>Photograph a hand-drawn wireframe — get a working, styled web page.
     Two open-source models do the work: one reads the sketch, one writes
     the code.</p>
  <div class="steps">
    <span class="step">1 · 📷 Sketch it</span>
    <span class="step">2 · 👁️ VLM reads the layout</span>
    <span class="step">3 · 🤖 LLM writes HTML/CSS</span>
    <span class="step">4 · ⚡ Live preview</span>
  </div>
</div>
"""

DEVICES = {
    "🖥️ Desktop": {"width": "100%", "inner_height": 700},
    "📱 Tablet": {"width": "768px", "inner_height": 740},
    "📲 Phone": {"width": "390px", "inner_height": 720},
}


def device_frame(page_html: str, device: str) -> tuple[str, int]:
    """Wrap generated HTML in a device mockup. Returns (wrapper_html, px_height)."""
    cfg = DEVICES.get(device, DEVICES["🖥️ Desktop"])
    esc = html_lib.escape(page_html, quote=True)
    inner_h = cfg["inner_height"]
    is_desktop = cfg["width"] == "100%"
    radius = "14px" if is_desktop else "30px"
    chrome = (
        """<div style="display:flex;align-items:center;gap:8px;padding:10px 14px;
             background:#23252f;border-radius:{r} {r} 0 0;">
             <span style="width:11px;height:11px;border-radius:50%;background:#ff5f57;"></span>
             <span style="width:11px;height:11px;border-radius:50%;background:#febc2e;"></span>
             <span style="width:11px;height:11px;border-radius:50%;background:#28c840;"></span>
             <span style="flex:1;margin-left:10px;background:#33363f;color:#9aa0ae;
               font:12px/1.9 monospace;border-radius:7px;padding:0 12px;
               white-space:nowrap;overflow:hidden;">napkin.dev/preview</span>
           </div>""".replace("{r}", radius)
        if is_desktop else
        """<div style="display:flex;justify-content:center;padding:12px 0 8px;
             background:#23252f;border-radius:{r} {r} 0 0;">
             <span style="width:86px;height:7px;border-radius:99px;background:#3c3f4a;"></span>
           </div>""".replace("{r}", radius)
    )
    wrapper = f"""
    <div style="display:flex;justify-content:center;background:transparent;">
      <div style="width:{cfg['width']};max-width:100%;border-radius:{radius};
                  box-shadow:0 24px 55px -22px rgba(20,22,35,.55);
                  border:1px solid #2c2e38;background:#23252f;">
        {chrome}
        <iframe srcdoc="{esc}" title="Generated page preview"
                style="display:block;width:100%;height:{inner_h}px;border:0;
                       background:#fff;border-radius:0 0 {radius} {radius};">
        </iframe>
      </div>
    </div>
    """
    return wrapper, inner_h + 60


def codepen_button(page_html: str, title: str = "Napkin-to-Code page") -> str:
    """A form that opens the generated page as a new CodePen (user-triggered)."""
    import json as _json
    payload = _json.dumps({"title": title, "html": page_html,
                           "editors": "100"})
    esc = html_lib.escape(payload, quote=True)
    return f"""
    <form action="https://codepen.io/pen/define" method="POST" target="_blank"
          style="margin:0;">
      <input type="hidden" name="data" value="{esc}">
      <button type="submit" style="width:100%;padding:9px 14px;cursor:pointer;
        border-radius:12px;border:1px solid #d9cdb8;background:#fffdf8;
        font:600 14px 'Inter',sans-serif;color:#2b2d42;
        transition:background .2s;"
        onmouseover="this.style.background='#f4eee2'"
        onmouseout="this.style.background='#fffdf8'">
        ✏️ Open in CodePen
      </button>
    </form>
    """
