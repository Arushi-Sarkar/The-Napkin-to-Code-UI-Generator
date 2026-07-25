"""Napkin-to-Code pipeline.

Stage 1  (Vision-Language Model): sketch image -> structured JSON layout.
Stage 2  (Code LLM):              JSON layout  -> single-file HTML/CSS page.

Both stages talk to an OpenAI-compatible chat-completions endpoint
(Hugging Face Inference Providers router, or OpenRouter), so any hosted
open-source model can be dropped in via the custom-model fields.
"""

from __future__ import annotations

import base64
import io
import json
import re
import time

import requests
from PIL import Image, ImageOps


class NapkinError(RuntimeError):
    """Pipeline error carrying a message safe to show in the UI."""


# --------------------------------------------------------------------------- #
# Providers & model presets
# --------------------------------------------------------------------------- #

PROVIDERS = {
    "Hugging Face": {
        "endpoint": "https://router.huggingface.co/v1/chat/completions",
        "key_env": "HF_TOKEN",
        "key_hint": "hf_...",
        "key_url": "https://huggingface.co/settings/tokens",
        "key_help": "Free token: huggingface.co → Settings → Access Tokens → "
                    "New token (type: Read is enough for inference).",
    },
    "OpenRouter": {
        "endpoint": "https://openrouter.ai/api/v1/chat/completions",
        "key_env": "OPENROUTER_API_KEY",
        "key_hint": "sk-or-...",
        "key_url": "https://openrouter.ai/keys",
        "key_help": "Free key: openrouter.ai → Keys. Models ending in "
                    "':free' cost nothing.",
    },
}

VISION_MODELS = {
    "Hugging Face": [
        "Qwen/Qwen2.5-VL-7B-Instruct",
        "Qwen/Qwen3-VL-8B-Instruct",
        "Qwen/Qwen2.5-VL-72B-Instruct",
    ],
    "OpenRouter": [
        "qwen/qwen2.5-vl-72b-instruct:free",
        "qwen/qwen-2.5-vl-7b-instruct:free",
        "google/gemini-2.0-flash-exp:free",
    ],
}

CODER_MODELS = {
    "Hugging Face": [
        "Qwen/Qwen2.5-Coder-32B-Instruct",
        "deepseek-ai/DeepSeek-V3-0324",
        "meta-llama/Llama-3.3-70B-Instruct",
    ],
    "OpenRouter": [
        "deepseek/deepseek-chat-v3-0324:free",
        "qwen/qwen-2.5-coder-32b-instruct:free",
        "meta-llama/llama-3.3-70b-instruct:free",
    ],
}

THEMES = {
    "✨ Clean & minimal": (
        "Minimal and airy: lots of whitespace, near-white background, one "
        "restrained accent color, thin borders, subtle shadows, Inter-style "
        "typography."
    ),
    "🌙 Dark mode": (
        "Sleek dark UI: deep slate/charcoal background (#0b1020-ish), soft "
        "glowing accent gradients, high-contrast light text, glassy cards, "
        "neon-tinged buttons."
    ),
    "🎨 Playful & colorful": (
        "Playful and vibrant: bold saturated colors, big rounded corners, "
        "chunky buttons, fun gradients, generous emoji-flavored icons, "
        "bouncy hover animations."
    ),
    "🧊 Glassmorphism": (
        "Glassmorphism: colorful blurred gradient background, frosted "
        "translucent cards (backdrop-filter blur), thin light borders, soft "
        "glow shadows."
    ),
    "🖤 Neo-brutalist": (
        "Neo-brutalist: flat bold colors, thick black borders, hard offset "
        "box-shadows (no blur), uppercase display headings, raw honest "
        "layout."
    ),
    "💼 Corporate SaaS": (
        "Polished B2B SaaS: white and light-gray surfaces, professional blue "
        "accents, crisp cards, trust badges, clean data-friendly typography."
    ),
}


# --------------------------------------------------------------------------- #
# Image handling
# --------------------------------------------------------------------------- #

def prep_image(raw_bytes: bytes, max_dim: int = 1400) -> str:
    """Normalise a sketch photo and return it as a base64 JPEG data URI."""
    try:
        img = Image.open(io.BytesIO(raw_bytes))
    except Exception as exc:  # pragma: no cover - PIL raises many types
        raise NapkinError(f"Could not read that image file ({exc}).") from exc
    img = ImageOps.exif_transpose(img)
    if img.mode not in ("RGB", "L"):
        img = img.convert("RGB")
    img.thumbnail((max_dim, max_dim))
    buf = io.BytesIO()
    img.convert("RGB").save(buf, format="JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


# --------------------------------------------------------------------------- #
# Chat-completions transport
# --------------------------------------------------------------------------- #

_RETRYABLE = {429, 500, 502, 503, 524}

_FRIENDLY_ERRORS = {
    401: "The API key was rejected (401). Double-check the key in the sidebar.",
    402: "The provider says you're out of credits (402). On OpenRouter, pick "
         "a model ending in ':free'; on Hugging Face check your quota.",
    403: "Access denied (403). Some models are gated — accept the model's "
         "license on the provider's site, or pick another model.",
    404: "Model not found (404). Free model catalogs change often — pick "
         "another preset or paste a current model id in the custom field.",
    429: "Rate-limited (429) even after retries. Free tiers throttle "
         "aggressively — wait a minute and try again.",
}


def chat(provider: str, api_key: str, model: str, messages: list, *,
         max_tokens: int = 4096, temperature: float = 0.4) -> str:
    """Call an OpenAI-compatible endpoint, with retries for transient errors."""
    cfg = PROVIDERS[provider]
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "X-Title": "Napkin-to-Code",
    }
    payload = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }

    last_err = ""
    for attempt in range(3):
        try:
            resp = requests.post(cfg["endpoint"], headers=headers,
                                 json=payload, timeout=180)
        except requests.RequestException as exc:
            last_err = f"Network error: {exc}"
            time.sleep(2 * (attempt + 1))
            continue

        if resp.status_code == 200:
            try:
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
            except (KeyError, IndexError, ValueError) as exc:
                raise NapkinError(
                    f"{provider} returned an unexpected response shape: "
                    f"{resp.text[:300]}"
                ) from exc
            if isinstance(content, list):  # some providers return parts
                content = "".join(
                    p.get("text", "") for p in content if isinstance(p, dict)
                )
            if not (content or "").strip():
                raise NapkinError(
                    f"'{model}' returned an empty reply. Try again or pick "
                    "a different model."
                )
            return content

        if resp.status_code in _RETRYABLE and attempt < 2:
            last_err = f"HTTP {resp.status_code}: {resp.text[:200]}"
            time.sleep(3 * (attempt + 1))
            continue

        friendly = _FRIENDLY_ERRORS.get(resp.status_code)
        detail = resp.text[:300]
        raise NapkinError(
            friendly or f"{provider} error HTTP {resp.status_code}: {detail}"
        )

    raise NapkinError(f"Gave up after 3 attempts. Last error — {last_err}")


# --------------------------------------------------------------------------- #
# Response cleanup helpers
# --------------------------------------------------------------------------- #

def strip_think(text: str) -> str:
    """Remove <think>...</think> blocks emitted by reasoning models."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


def extract_json(text: str):
    """Pull the first JSON object out of a model reply, or None."""
    text = strip_think(text)
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    candidates = [fenced.group(1)] if fenced else []
    start, end = text.find("{"), text.rfind("}")
    if start != -1 and end > start:
        candidates.append(text[start:end + 1])
    for cand in candidates:
        try:
            return json.loads(cand)
        except json.JSONDecodeError:
            continue
    return None


def extract_html(text: str) -> str:
    """Pull an HTML document out of a model reply."""
    text = strip_think(text)
    fenced = re.search(r"```(?:html)?\s*(<!DOCTYPE.*?|<html.*?)```",
                       text, re.DOTALL | re.IGNORECASE)
    if fenced:
        return fenced.group(1).strip()
    m = re.search(r"<!DOCTYPE\s+html.*", text, re.DOTALL | re.IGNORECASE)
    if m:
        html_doc = m.group(0)
        close = html_doc.lower().rfind("</html>")
        return html_doc[: close + 7] if close != -1 else html_doc
    m = re.search(r"<html.*?</html>", text, re.DOTALL | re.IGNORECASE)
    if m:
        return m.group(0)
    if "<" in text and ">" in text:  # bare fragment — wrap it
        body = re.sub(r"^```\w*|```$", "", text.strip(), flags=re.MULTILINE)
        return ("<!DOCTYPE html><html><head><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width, "
                "initial-scale=1'></head><body>" + body + "</body></html>")
    raise NapkinError(
        "The code model didn't return HTML. Its reply started with: "
        + text[:200]
    )


# --------------------------------------------------------------------------- #
# Prompts
# --------------------------------------------------------------------------- #

_VISION_PROMPT = """\
You are an expert frontend developer looking at a photo of a hand-drawn \
website wireframe (a "napkin sketch"). Reverse-engineer the intended page \
structure.

Rules:
- Boxes with an X or diagonal lines = image placeholders.
- Horizontal squiggles/lines = text; larger/underlined = headings.
- Small rectangles with a word inside = buttons; long thin rectangles = \
text inputs.
- Read every handwritten label/annotation and use it (labels, notes like \
"make this pop", arrows).
- Infer sensible content from context; keep the section order top-to-bottom \
as drawn.

Respond with ONLY a JSON object, no prose, in exactly this shape:
{
  "page_title": "short page name",
  "page_type": "landing | dashboard | form | portfolio | blog | app | other",
  "vibe": "one-line description of the intended feel",
  "color_hints": ["#hex or color names if the sketch suggests any"],
  "annotations": ["handwritten notes seen in the sketch"],
  "sections": [
    {
      "kind": "navbar | hero | features | gallery | form | content | sidebar \
| table | cta | testimonial | pricing | footer | other",
      "layout": "row | column | grid-2 | grid-3 | grid-4",
      "description": "what this section shows",
      "elements": [
        {"type": "heading | text | button | link | input | textarea | select \
| checkbox | search | image | logo | icon | card | avatar | badge | divider \
| video", "label": "visible text or best guess", "hint": "styling/behaviour \
notes"}
      ]
    }
  ]
}"""


def _code_prompt(layout_json: str, theme_direction: str) -> str:
    return f"""\
You are a senior frontend engineer. Build a complete, production-quality web \
page from this wireframe analysis (extracted from a hand-drawn sketch):

{layout_json}

Visual direction: {theme_direction}

Hard requirements:
- ONE self-contained HTML file: all CSS in a single <style> block in <head>; \
optional minimal vanilla JS in one <script> before </body> (e.g. mobile menu \
toggle). No frameworks, no CDNs.
- No external images. Placeholders = CSS gradients or small inline SVG; \
icons = inline SVG or emoji.
- Fonts: font-family stacks with system fallbacks (a Google Fonts <link> is \
allowed but the page must look right without it).
- Modern CSS: custom properties for the palette, flexbox/grid, hover & focus \
states, smooth transitions, border-radius, layered shadows.
- Responsive: sensible breakpoints; must look right at 390px, 768px and \
1200px wide.
- Semantic HTML5 (<header> <nav> <main> <section> <footer>), accessible \
(alt text, labels on inputs, visible focus rings, AA color contrast).
- Write realistic microcopy from the sketch's labels — never lorem ipsum.
- Honor the sketch's handwritten annotations and color hints.

Respond with ONLY the HTML document — no explanations, no markdown fences."""


_REFINE_PROMPT = """\
You are a senior frontend engineer. Here is the current single-file HTML page:

{html}

Apply this change requested by the user: "{instruction}"

Keep everything else intact. Keep it a single self-contained HTML file with \
inline <style> (no frameworks, no external images). Respond with ONLY the \
full updated HTML document — no explanations, no markdown fences."""


# --------------------------------------------------------------------------- #
# Pipeline stages
# --------------------------------------------------------------------------- #

def analyze_sketch(provider: str, api_key: str, model: str,
                   image_bytes: bytes, temperature: float):
    """Stage 1: VLM turns the sketch photo into a structured layout."""
    data_uri = prep_image(image_bytes)
    messages = [{
        "role": "user",
        "content": [
            {"type": "text", "text": _VISION_PROMPT},
            {"type": "image_url", "image_url": {"url": data_uri}},
        ],
    }]
    raw = chat(provider, api_key, model, messages,
               max_tokens=2048, temperature=min(temperature, 0.5))
    return extract_json(raw), strip_think(raw)


def layout_to_html(provider: str, api_key: str, model: str,
                   layout, raw_fallback: str, theme_direction: str,
                   temperature: float) -> str:
    """Stage 2: code LLM turns the layout JSON into a full HTML page."""
    if layout is not None:
        layout_str = json.dumps(layout, indent=2)
    else:  # vision model rambled instead of emitting JSON — still usable
        layout_str = raw_fallback[:6000]
    messages = [{"role": "user",
                 "content": _code_prompt(layout_str, theme_direction)}]
    raw = chat(provider, api_key, model, messages,
               max_tokens=8192, temperature=temperature)
    return extract_html(raw)


def refine_html(provider: str, api_key: str, model: str,
                current_html: str, instruction: str,
                temperature: float) -> str:
    """Apply a natural-language tweak to already-generated HTML."""
    prompt = _REFINE_PROMPT.format(html=current_html[:24000],
                                   instruction=instruction.strip())
    raw = chat(provider, api_key, model,
               [{"role": "user", "content": prompt}],
               max_tokens=8192, temperature=temperature)
    return extract_html(raw)


def run_pipeline(provider: str, api_key: str, vision_model: str,
                 coder_model: str, image_bytes: bytes, theme: str,
                 temperature: float, on_stage=None) -> dict:
    """Run both stages and return {html, layout, raw_vision, meta}."""
    notify = on_stage or (lambda _msg: None)
    t0 = time.time()

    notify("👁️ Vision model is reading your sketch…")
    layout, raw_vision = analyze_sketch(
        provider, api_key, vision_model, image_bytes, temperature)
    t1 = time.time()

    notify("🧩 Layout extracted — writing HTML & CSS…")
    html_doc = layout_to_html(
        provider, api_key, coder_model, layout, raw_vision,
        THEMES.get(theme, next(iter(THEMES.values()))), temperature)
    t2 = time.time()

    return {
        "html": html_doc,
        "layout": layout,
        "raw_vision": raw_vision,
        "meta": {
            "provider": provider,
            "vision_model": vision_model,
            "coder_model": coder_model,
            "theme": theme,
            "vision_secs": round(t1 - t0, 1),
            "code_secs": round(t2 - t1, 1),
            "total_secs": round(t2 - t0, 1),
            "demo": False,
        },
    }
