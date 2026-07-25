"""Napkin → Code : turn a photo of a hand-drawn wireframe into a live web page.

Pipeline:  sketch photo ──▶ VLM (layout JSON) ──▶ code LLM (HTML/CSS) ──▶
           live preview rendered with st.iframe().

Run with:  streamlit run app.py
"""

from __future__ import annotations

import base64
import io
import os
import re
import time
from datetime import datetime

import streamlit as st
from PIL import Image

import demo
import generator as gen
import styles

# Optional in-browser drawing canvas — the app degrades gracefully without it.
try:
    from streamlit_drawable_canvas import st_canvas
    HAS_CANVAS = True
except Exception:
    HAS_CANVAS = False

st.set_page_config(page_title="Napkin → Code", page_icon="📝",
                   layout="wide", initial_sidebar_state="expanded")
st.markdown(styles.APP_CSS, unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #

def _secret(name: str) -> str:
    try:
        return str(st.secrets.get(name, "") or "")
    except Exception:
        return ""


def choose(label, options, key, default=None, help_text=None):
    """st.pills on newer Streamlit, horizontal radio otherwise."""
    default = default if default in options else options[0]
    if hasattr(st, "pills"):
        val = st.pills(label, options, key=key, default=default,
                       help=help_text)
        return val or default
    idx = options.index(default)
    return st.radio(label, options, horizontal=True, key=key, index=idx,
                    help=help_text)


def set_sketch(raw: bytes, name: str, source: str):
    st.session_state.sketch_bytes = raw
    st.session_state.sketch_name = name
    st.session_state.sketch_source = source


def thumb_b64(raw: bytes, width: int = 260) -> str:
    img = Image.open(io.BytesIO(raw)).convert("RGB")
    img.thumbnail((width, width))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=80)
    return base64.b64encode(buf.getvalue()).decode()


def push_history(result: dict, note: str = ""):
    entry = {
        "html": result["html"],
        "layout": result.get("layout"),
        "raw_vision": result.get("raw_vision", ""),
        "meta": dict(result["meta"]),
        "sketch": result.get("sketch"),
        "note": note,
        "ts": datetime.now().strftime("%H:%M:%S"),
    }
    st.session_state.history.insert(0, entry)
    del st.session_state.history[8:]


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "napkin-page").lower())
    return slug.strip("-") or "napkin-page"


@st.cache_data(show_spinner=False)
def sample_png(key: str) -> bytes:
    return demo.SAMPLES[key]["sketch"]()


DEFAULTS = {
    "sketch_bytes": None, "sketch_name": "", "sketch_source": "",
    "result": None, "history": [], "celebrated": False,
    "last_upload_sig": "", "last_camera_sig": "",
}
for k, v in DEFAULTS.items():
    st.session_state.setdefault(k, v)


# --------------------------------------------------------------------------- #
# Sidebar — engine room
# --------------------------------------------------------------------------- #

with st.sidebar:
    st.markdown("### ⚙️ Engine room")

    provider = st.selectbox("API provider", list(gen.PROVIDERS),
                            help="Both offer free access to open-source "
                                 "models via an OpenAI-compatible API.")
    pcfg = gen.PROVIDERS[provider]

    api_key = st.text_input(
        f"{provider} API key", type="password",
        value=os.environ.get(pcfg["key_env"], "") or _secret(pcfg["key_env"]),
        placeholder=pcfg["key_hint"],
        help=pcfg["key_help"],
    ).strip()

    if api_key:
        st.markdown('<span class="napkin-chip chip-ok">🟢 Live mode — real '
                    'models</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="napkin-chip chip-warn">🟠 Demo mode — no '
                    'key yet</span>', unsafe_allow_html=True)
        st.caption(f"Get a free key → [{pcfg['key_url']}]({pcfg['key_url']})")

    st.divider()

    v_opts = gen.VISION_MODELS[provider] + ["Custom…"]
    vision_model = st.selectbox("👁️ Vision model (reads the sketch)",
                                v_opts, key=f"vm_{provider}")
    if vision_model == "Custom…":
        vision_model = st.text_input("Custom vision model id",
                                     key=f"vm_custom_{provider}",
                                     placeholder=v_opts[0]).strip() or v_opts[0]

    c_opts = gen.CODER_MODELS[provider] + ["Custom…"]
    coder_model = st.selectbox("💻 Code model (writes the page)",
                               c_opts, key=f"cm_{provider}")
    if coder_model == "Custom…":
        coder_model = st.text_input("Custom code model id",
                                    key=f"cm_custom_{provider}",
                                    placeholder=c_opts[0]).strip() or c_opts[0]

    temperature = st.slider("🌶️ Creativity", 0.1, 1.0, 0.4, 0.1,
                            help="Low = faithful to the sketch. "
                                 "High = the models improvise more.")

    st.divider()
    with st.expander("🧠 How it works"):
        st.markdown(
            "1. **You** sketch a page on paper, a whiteboard — or the "
            "canvas tab.\n"
            "2. **Vision model** reads the photo and extracts the layout "
            "as JSON (boxes with an ✕ = images, squiggles = text…).\n"
            "3. **Code model** turns that JSON into a single-file "
            "HTML/CSS page.\n"
            "4. **Streamlit** renders it live with `st.iframe()`.\n\n"
            "Free model catalogs rotate — if a preset 404s, pick another "
            "or paste a current id via *Custom…*."
        )


# --------------------------------------------------------------------------- #
# Hero + input tabs
# --------------------------------------------------------------------------- #

st.markdown(styles.HERO_HTML, unsafe_allow_html=True)

tab_upload, tab_camera, tab_draw, tab_samples = st.tabs(
    ["📤 Upload sketch", "📷 Camera", "✏️ Draw one now", "🖼️ Try a sample"])

with tab_upload:
    up = st.file_uploader(
        "Drop a photo of your napkin / whiteboard sketch",
        type=["png", "jpg", "jpeg", "webp", "bmp"],
        help="Tip: even light, straight-on photos work best — but crooked "
             "coffee-stained napkins are the whole point.")
    if up is not None:
        sig = f"{up.name}|{getattr(up, 'size', len(up.getvalue()))}"
        if sig != st.session_state.last_upload_sig:
            st.session_state.last_upload_sig = sig
            set_sketch(up.getvalue(), up.name, "upload")
            st.toast(f"Loaded **{up.name}** ✏️")

with tab_camera:
    shot = st.camera_input("Point at the whiteboard and snap")
    if shot is not None:
        sig = str(getattr(shot, "size", len(shot.getvalue())))
        if sig != st.session_state.last_camera_sig:
            st.session_state.last_camera_sig = sig
            set_sketch(shot.getvalue(), "camera-shot.jpg", "camera")
            st.toast("Snapshot captured 📷")

with tab_draw:
    if not HAS_CANVAS:
        st.info("The drawing canvas needs an optional package:\n\n"
                "```\npip install streamlit-drawable-canvas\n```\n"
                "…then restart the app. Upload / camera / samples all work "
                "without it.")
    else:
        tcol1, tcol2 = st.columns([3, 1])
        with tcol1:
            tool = choose("Tool", ["✏️ Freehand", "▭ Box", "📏 Line",
                                   "◯ Circle", "🖐 Move"], key="canvas_tool")
        with tcol2:
            pen = st.slider("Pen", 2, 12, 3, key="canvas_pen")
        mode_map = {"✏️ Freehand": "freedraw", "▭ Box": "rect",
                    "📏 Line": "line", "◯ Circle": "circle",
                    "🖐 Move": "transform"}
        try:
            canvas_result = st_canvas(
                fill_color="rgba(0,0,0,0)", stroke_width=pen,
                stroke_color="#2b2d42", background_color="#fdf9f0",
                height=520, width=860, drawing_mode=mode_map[tool],
                key="canvas", display_toolbar=True)
        except Exception as exc:
            canvas_result = None
            st.warning(f"The canvas component hit a snag ({exc}). "
                       "Use upload / camera / samples instead.")
        has_ink = bool(canvas_result is not None
                       and canvas_result.json_data
                       and canvas_result.json_data.get("objects"))
        if st.button("✅ Use this drawing", disabled=not has_ink,
                     help="Draw a wireframe first — boxes for images, "
                          "lines for text, small boxes for buttons."):
            arr = canvas_result.image_data.astype("uint8")
            img = Image.fromarray(arr)
            paper = Image.new("RGB", img.size, (253, 249, 240))
            if img.mode == "RGBA":
                paper.paste(img, mask=img.split()[3])
            else:
                paper.paste(img)
            buf = io.BytesIO()
            paper.save(buf, format="PNG")
            set_sketch(buf.getvalue(), "canvas-drawing.png", "canvas")
            st.toast("Drawing captured ✏️")

with tab_samples:
    st.caption("No sketch handy? These are drawn by the app itself — "
               "jittery lines, coffee stain and all. They also work in "
               "demo mode with **no API key**.")
    scols = st.columns(len(demo.SAMPLES))
    for col, (skey, meta) in zip(scols, demo.SAMPLES.items()):
        with col:
            st.image(sample_png(skey), caption=meta["blurb"],
                     width='stretch')
            if st.button(f"Use {meta['label']}", key=f"sample_{skey}",
                         width='stretch'):
                set_sketch(sample_png(skey), f"{skey}-sample.png", skey)
                st.toast(f"{meta['label']} loaded")


# --------------------------------------------------------------------------- #
# Workbench — sketch loaded, ready to generate
# --------------------------------------------------------------------------- #

sketch = st.session_state.sketch_bytes
if sketch is None:
    st.info("👆 Load a sketch to begin — or hit **Try a sample** for a "
            "one-click demo.")
else:
    st.divider()
    wb_left, wb_right = st.columns([2, 3], gap="large")

    with wb_left:
        st.markdown(f"**🧾 Your sketch** &nbsp;·&nbsp; "
                    f"`{st.session_state.sketch_name}`")
        st.image(sketch, width='stretch')
        if st.button("🗑️ Clear sketch"):
            set_sketch(None, "", "")
            st.session_state.sketch_bytes = None
            st.rerun()

    with wb_right:
        theme = choose("🎨 Style direction", list(gen.THEMES),
                       key="theme_pick",
                       help_text="Sets the visual direction the code model "
                                 "aims for.")
        st.caption(gen.THEMES[theme])

        demo_mode = not api_key
        if demo_mode:
            if st.session_state.sketch_source in demo.SAMPLES:
                st.markdown('<span class="napkin-chip chip-info">🧪 Demo '
                            'mode: instant canned result for this sample'
                            '</span>', unsafe_allow_html=True)
            else:
                st.warning("**Demo mode can't read *your* sketch** — "
                           "without an API key it shows a canned sample "
                           "result instead. Add a free key in the sidebar "
                           "to convert your own drawings.", icon="🟠")
        else:
            st.caption(f"👁️ `{vision_model}` → 💻 `{coder_model}` "
                       f"via **{provider}**")

        go = st.button("✨ Generate my page", type="primary",
                       width='stretch')

        if go:
            with st.status("🧠 Warming up the models…",
                           expanded=True) as status:
                try:
                    if demo_mode:
                        status.update(
                            label="👁️ Vision model is reading your sketch…")
                        st.write("Reading boxes, squiggles and "
                                 "annotations…")
                        time.sleep(0.8)
                        status.update(
                            label="🧩 Layout extracted — writing HTML & CSS…")
                        st.write("Writing semantic HTML and modern CSS…")
                        time.sleep(0.8)
                        skey = st.session_state.sketch_source
                        result = demo.demo_result(
                            skey if skey in demo.SAMPLES else "landing",
                            theme)
                    else:
                        result = gen.run_pipeline(
                            provider, api_key, vision_model, coder_model,
                            sketch, theme, temperature,
                            on_stage=lambda m: (status.update(label=m),
                                                st.write(m)))
                    result["sketch"] = sketch
                    st.session_state.result = result
                    push_history(result, note="generated")
                    secs = result["meta"]["total_secs"]
                    status.update(
                        label=("✅ Demo page ready!" if demo_mode else
                               f"✅ Done in {secs}s"),
                        state="complete", expanded=False)
                    st.toast("Your page is ready ✨")
                    if not st.session_state.celebrated:
                        st.session_state.celebrated = True
                        st.balloons()
                    st.rerun()
                except gen.NapkinError as err:
                    status.update(label="❌ Generation failed",
                                  state="error")
                    st.error(str(err))
                    with st.expander("🛠️ Quick fixes"):
                        st.markdown(
                            "- **404 / model not found** — free catalogs "
                            "rotate; try another preset or a *Custom…* id.\n"
                            "- **401** — re-paste your key (no spaces).\n"
                            "- **429 / busy** — free tiers throttle; wait "
                            "a minute or switch provider in the sidebar.\n"
                            "- Still stuck? Switch provider — the same "
                            "sketch works on both.")


# --------------------------------------------------------------------------- #
# Results — preview, code, layout, refine, export
# --------------------------------------------------------------------------- #

result = st.session_state.result
if result:
    st.divider()
    meta = result["meta"]
    head_l, head_r = st.columns([3, 2])
    with head_l:
        st.markdown("## 🎉 Your page, coded")
    with head_r:
        if meta.get("demo"):
            chip = ('<span class="napkin-chip chip-warn">🧪 demo output'
                    '</span>')
        else:
            chip = (f'<span class="napkin-chip chip-ok">'
                    f'⚡ {meta["total_secs"]}s total</span>')
        st.markdown(
            f'<div class="result-meta" style="text-align:right">{chip} '
            f'<span class="napkin-chip chip-info">👁️ '
            f'{meta["vision_model"].split("/")[-1]}</span>'
            f'<span class="napkin-chip chip-info">💻 '
            f'{meta["coder_model"].split("/")[-1]}</span></div>',
            unsafe_allow_html=True)

    ctrl_l, ctrl_r = st.columns([3, 2])
    with ctrl_l:
        device = choose("Preview as", list(styles.DEVICES), key="device_pick")
    with ctrl_r:
        side_by_side = st.toggle("🧾 Sketch side-by-side", value=True,
                                 help="Show the original napkin next to "
                                      "the live preview.")

    frame_html, frame_h = styles.device_frame(result["html"], device)
    if side_by_side and result.get("sketch"):
        sk_col, pv_col = st.columns([1, 2], gap="medium")
        with sk_col:
            st.image(result["sketch"], caption="The napkin",
                     width='stretch')
        with pv_col:
            st.iframe(frame_html, height=frame_h)
    else:
        st.iframe(frame_html, height=frame_h)

    code_tab, layout_tab, refine_tab, export_tab = st.tabs(
        ["💻 Code", "🧩 Layout JSON", "✨ Refine with AI", "📤 Export"])

    with code_tab:
        st.caption("The generated single-file page — copy it with the "
                   "button in the top-right of the block.")
        st.code(result["html"], language="html")
        with st.expander("✍️ Edit the code by hand"):
            edited = st.text_area("HTML", value=result["html"], height=380,
                                  label_visibility="collapsed",
                                  key=f"editor_{len(st.session_state.history)}")
            if st.button("▶️ Apply my edits & re-render"):
                st.session_state.result = {**result, "html": edited}
                push_history(st.session_state.result, note="hand-edited")
                st.toast("Edits applied 🔧")
                st.rerun()

    with layout_tab:
        st.caption("What the vision model saw in your sketch (stage 1 "
                   "output, fed to the code model).")
        if result.get("layout"):
            st.json(result["layout"])
        else:
            st.warning("The vision model answered in prose instead of "
                       "JSON — the raw reply below was used instead.")
            st.text(result.get("raw_vision", "")[:6000])

    with refine_tab:
        st.caption("Describe a change in plain English — the code model "
                   "rewrites the page.")
        examples = ["Make the primary buttons emerald green",
                    "Add a pricing section with 3 tiers",
                    "Switch the whole page to dark mode",
                    "Make the hero headline much bigger"]
        wish = st.text_input("Your change",
                             placeholder=f"e.g. {examples[0]}")
        st.caption(" · ".join(f"*{e}*" for e in examples[1:]))
        if st.button("✨ Apply change", disabled=not wish.strip()):
            if not api_key:
                st.info("Refining needs a (free) API key — add one in the "
                        "sidebar and this becomes a conversation with "
                        "your page.")
            else:
                with st.status("✨ Rewriting the page…") as rstatus:
                    try:
                        new_html = gen.refine_html(
                            provider, api_key, coder_model,
                            result["html"], wish, temperature)
                        st.session_state.result = {**result,
                                                   "html": new_html}
                        push_history(st.session_state.result,
                                     note=f"refined: {wish[:40]}")
                        rstatus.update(label="✅ Change applied",
                                       state="complete")
                        st.toast("Refined ✨")
                        st.rerun()
                    except gen.NapkinError as err:
                        rstatus.update(label="❌ Refine failed",
                                       state="error")
                        st.error(str(err))

    with export_tab:
        title = (result.get("layout") or {}).get("page_title", "napkin-page")
        fname = slugify(str(title)) + ".html"
        ex1, ex2, ex3 = st.columns(3)
        with ex1:
            st.download_button("⬇️ Download HTML", data=result["html"],
                               file_name=fname, mime="text/html",
                               width='stretch')
        with ex2:
            st.iframe(styles.codepen_button(result["html"], str(title)),
                      height=54)
        with ex3:
            if result.get("layout"):
                import json as _json
                st.download_button("⬇️ Layout JSON",
                                   data=_json.dumps(result["layout"],
                                                    indent=2),
                                   file_name=slugify(str(title)) + ".json",
                                   mime="application/json",
                                   width='stretch')
        st.caption("The HTML file is fully self-contained — open it in any "
                   "browser, host it anywhere, or drop it into CodePen to "
                   "keep tinkering.")


# --------------------------------------------------------------------------- #
# History
# --------------------------------------------------------------------------- #

if st.session_state.history:
    st.divider()
    with st.expander(f"🕘 History — {len(st.session_state.history)} "
                     "version(s) this session"):
        for i, entry in enumerate(st.session_state.history):
            h1, h2, h3 = st.columns([1, 3, 1])
            with h1:
                if entry.get("sketch"):
                    st.image(entry["sketch"], width=120)
                else:
                    st.markdown("📄")
            with h2:
                m = entry["meta"]
                st.markdown(f"**{entry['ts']}** — {entry['note']}")
                st.markdown(
                    f'<div class="hist-caption">👁️ '
                    f'{m["vision_model"].split("/")[-1]} · 💻 '
                    f'{m["coder_model"].split("/")[-1]} · '
                    f'{m["theme"]}</div>', unsafe_allow_html=True)
            with h3:
                if st.button("↩️ Restore", key=f"restore_{i}"):
                    st.session_state.result = {
                        "html": entry["html"], "layout": entry["layout"],
                        "raw_vision": entry["raw_vision"],
                        "meta": entry["meta"], "sketch": entry["sketch"]}
                    st.toast(f"Restored version from {entry['ts']}")
                    st.rerun()

st.divider()
st.caption("📝 **Napkin → Code** · open-source two-model pipeline "
           "(vision-language model → coding LLM) · sketches are sent only "
           "to the API provider you configure · built with Streamlit")
