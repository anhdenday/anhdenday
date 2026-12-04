"""Design tokens and helpers shared by every profile graphic.

All cards are drawn at the same viewBox width (W) and shown at width="100%", so one
font size means the same rendered size on every card. Fonts are embedded (Inter and
JetBrains Mono, SIL OFL, see assets/fonts/) so text lays out identically everywhere.
"""
import base64
import json
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONTS = ASSETS / "fonts"

W = 880  # viewBox width of every full-width card

SANS = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif"
MONO = "'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
MONO_ADVANCE = 0.6  # JetBrains Mono: every glyph is 600/1000 em wide

# GitHub Primer colours, so the cards sit naturally on github.com in both modes.
THEMES = {
    "dark": dict(
        bg="#0d1117", panel="#161b22", border="#30363d", text="#e6edf3", muted="#9198a1",
        subtle="#6e7681", a1="#58a6ff", a2="#bc8cff", ok="#3fb950",
        dot="#ffffff", dot_op="0.05", orb_op="0.26",
        # Sequential, one hue: empty, then dim -> bright on the dark surface.
        heat=("#0d1117", "#0d419d", "#1f6feb", "#58a6ff", "#a5d6ff"),
    ),
    "light": dict(
        bg="#ffffff", panel="#f6f8fa", border="#d1d9e0", text="#1f2328", muted="#59636e",
        subtle="#818b98", a1="#0969da", a2="#8250df", ok="#1a7f37",
        dot="#1f2328", dot_op="0.06", orb_op="0.12",
        heat=("#e6eaef", "#b6e3ff", "#54aeff", "#0969da", "#0a3069"),
    ),
}

SIMPLE_ICONS = "https://cdn.jsdelivr.net/npm/simple-icons@16.39.0"


def esc(s):
    return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def mono_width(text, size):
    return len(text) * size * MONO_ADVANCE


def font_face(sans=True, mono=True):
    """@font-face rules with the fonts inlined as data URIs (SVG images cannot fetch)."""
    rules = []
    for wanted, family, file, weights in (
        (sans, "Inter", "inter.woff2", "400 800"),
        (mono, "JetBrains Mono", "jetbrains-mono.woff2", "400 700"),
    ):
        if wanted:
            data = base64.b64encode((FONTS / file).read_bytes()).decode()
            rules.append(
                f'@font-face{{font-family:"{family}";font-weight:{weights};font-style:normal;'
                f'src:url(data:font/woff2;base64,{data}) format("woff2")}}'
            )
    return "".join(rules)


def svg(width, height, title, body, css="", sans=True, mono=True):
    style = font_face(sans, mono) + css + "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-labelledby="title">\n'
        f"<title id=\"title\">{esc(title)}</title>\n<style>{style}</style>\n{body}\n</svg>\n"
    )


# ---- colour ------------------------------------------------------------------------

def _rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def _hex(rgb):
    return "#" + "".join(f"{round(max(0, min(1, c)) * 255):02x}" for c in rgb)


def _lum(h):
    def lin(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in _rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def readable(color, bg, minimum=3.0):
    """Keep a brand colour's hue but push it toward white/black until it reads on bg."""
    target = (1.0, 1.0, 1.0) if _lum(bg) < 0.5 else (0.0, 0.0, 0.0)
    c = _rgb(color)
    for step in range(21):
        t = step / 20
        mixed = _hex(tuple(x + (y - x) * t for x, y in zip(c, target)))
        if contrast(mixed, bg) >= minimum:
            return mixed
    return _hex(target)


# ---- brand glyphs (simple-icons, CC0) ----------------------------------------------

_SI_CACHE = {}


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "anhdenday-profile-build"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode()


def brand_icon(slug):
    """Return (path d, brand hex) of a simple-icons glyph drawn on a 24x24 grid."""
    if not _SI_CACHE:
        data = json.loads(fetch(f"{SIMPLE_ICONS}/data/simple-icons.json"))
        for item in data if isinstance(data, list) else data["icons"]:
            if item.get("slug"):
                _SI_CACHE[item["slug"]] = "#" + item["hex"]
    src = fetch(f"{SIMPLE_ICONS}/icons/{slug}.svg")
    d = src.split(' d="', 1)[1].split('"', 1)[0]
    return d, _SI_CACHE[slug]
