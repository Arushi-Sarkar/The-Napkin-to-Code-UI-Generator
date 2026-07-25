# 📝 Napkin → Code

Photograph a website wireframe scribbled on a napkin or whiteboard — get a
working, styled, responsive web page with a live preview. Powered by **two
free open-source models**: a vision-language model that reads the sketch,
and a coding LLM that writes the HTML/CSS.

```
┌─────────────┐    ┌──────────────────┐    ┌──────────────────┐    ┌─────────────┐
│ 📷 sketch    │ →  │ 👁️ VLM            │ →  │ 💻 code LLM       │ →  │ ⚡ live       │
│ photo        │    │ layout → JSON     │    │ JSON → HTML/CSS   │    │ preview      │
└─────────────┘    └──────────────────┘    └──────────────────┘    └─────────────┘
     (you)          Qwen-VL / LLaVA…       Qwen-Coder / DeepSeek…    st.iframe
```

## Quick start

```bash
pip install -r requirements.txt
streamlit run app.py
```

That's it — the app opens at http://localhost:8501 and **works immediately
with no API key** via demo mode (pick a built-in sample sketch).

## Going live (free)

To convert *your own* sketches, add a free API key in the sidebar:

| Provider | Get a key | Notes |
|---|---|---|
| **Hugging Face** | [huggingface.co/settings/tokens](https://huggingface.co/settings/tokens) | "Read" token is enough; free monthly inference quota |
| **OpenRouter** | [openrouter.ai/keys](https://openrouter.ai/keys) | Models ending in `:free` cost nothing |

You can also set it once via environment variable (`HF_TOKEN` /
`OPENROUTER_API_KEY`) or by copying
`.streamlit/secrets.toml.example` → `.streamlit/secrets.toml`.

> Free model catalogs rotate over time. If a preset model returns 404, pick
> another preset or paste any current model id using the **Custom…** option.

## Features

- **Four ways in** — upload a photo, snap the whiteboard with your camera,
  draw a wireframe on the built-in canvas, or use a generated sample napkin
  (coffee stain included).
- **Two-stage open-model pipeline** — vision model → structured layout JSON
  (inspect it in the *Layout JSON* tab) → coding model → single-file HTML.
- **Device-frame live preview** — desktop with browser chrome, tablet, or
  phone bezel, with the original napkin side-by-side.
- **6 style directions** — minimal, dark, playful, glassmorphism,
  neo-brutalist, corporate SaaS.
- **Refine with AI** — "make the buttons green", "add a pricing section" —
  the page is rewritten in place.
- **Hand-editable code** — tweak the HTML in-app and re-render instantly.
- **Session history** — every generation/refine/edit is kept; restore any
  version with one click.
- **Export** — download the self-contained HTML, the layout JSON, or open
  the page directly in CodePen.
- **Demo mode** — full end-to-end experience with zero keys, zero cost.

## Files

| File | What it is |
|---|---|
| `app.py` | The Streamlit UI |
| `generator.py` | Two-stage pipeline: prompts, API transport, parsing |
| `demo.py` | PIL-drawn sample sketches + offline demo outputs |
| `styles.py` | App CSS, device-frame preview, CodePen export |

## Troubleshooting

| Symptom | Fix |
|---|---|
| `404 model not found` | Free catalogs rotate — pick another preset or use **Custom…** with a current model id |
| `401` | Re-paste the key (watch for stray spaces); HF tokens start `hf_`, OpenRouter `sk-or-` |
| `429` / very slow | Free tiers throttle; wait a minute or switch provider in the sidebar |
| Drawing canvas tab asks to install | `pip install streamlit-drawable-canvas` (optional — everything else works without it) |
| Vision model returns prose, not JSON | The app falls back to the raw text automatically; results are usually still good |
