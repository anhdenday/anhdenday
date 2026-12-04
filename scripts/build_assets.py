#!/usr/bin/env python3
"""Build the static profile graphics (dark & light) into assets/:

    header-*.svg    banner
    toolbox-*.svg   tech stack, six groups
    btn-*-*.svg     contact buttons

The output is committed, so the README never depends on a third-party image host.
Re-run after changing any text or list below:

    python3 scripts/build_assets.py

The activity card is not built here: it changes daily, so a workflow builds it
(scripts/build_activity.py, .github/workflows/profile-cards.yml).
"""
import math

from brand import ASSETS, MONO, SANS, THEMES, W, brand_icon, esc, mono_width, readable, svg, fetch

NAME = "Desperado"
PROMPT = ("~/anhdenday", " $ whoami")
ROLE = ("AI Engineer", "Full-stack Developer")
TAGLINE = "Building LLM agents, RAG systems and the products around them."
STATUS = "Open to collaboration"
LOCATION = "Based in Vietnam"

# Satellites of the agent diagram on the banner, clockwise from the top.
AGENT_PARTS = ("llm", "tools", "memory", "rag", "api", "ui")

# (group, one-line description, [(simple-icons slug, label), ...]); six per group.
TOOLBOX = [
    ("Languages", "Python first, TypeScript across the stack", [
        ("python", "Python"), ("typescript", "TypeScript"), ("javascript", "JavaScript"),
        ("openjdk", "Java"), ("php", "PHP"), ("c", "C"),
    ]),
    ("AI & LLM", "Agents, tool use, RAG and deep learning", [
        ("langchain", "LangChain"), ("langgraph", "LangGraph"), ("modelcontextprotocol", "MCP"),
        ("pytorch", "PyTorch"), ("tensorflow", "TensorFlow"), ("opencv", "OpenCV"),
    ]),
    ("Backend", "Async APIs, realtime and background jobs", [
        ("fastapi", "FastAPI"), ("flask", "Flask"), ("nodedotjs", "Node.js"),
        ("socketdotio", "Socket.IO"), ("celery", "Celery"), ("nginx", "NGINX"),
    ]),
    ("Data", "Document, cache, vector, graph and object stores", [
        ("mongodb", "MongoDB"), ("redis", "Redis"), ("mysql", "MySQL"),
        ("qdrant", "Qdrant"), ("neo4j", "Neo4j"), ("minio", "MinIO"),
    ]),
    ("Frontend & Apps", "Web apps, dashboards and desktop tools", [
        ("react", "React"), ("redux", "Redux"), ("tailwindcss", "Tailwind"),
        ("vite", "Vite"), ("bun", "Bun"), ("tauri", "Tauri"),
    ]),
    ("Cloud & DevOps", "Containers, Kubernetes, GitOps and CI/CD", [
        ("docker", "Docker"), ("kubernetes", "Kubernetes"), ("argo", "Argo CD"),
        ("githubactions", "GH Actions"), ("linux", "Linux"), ("git", "Git"),
    ]),
]

# Per-glyph fixes, so every logo reads at 22px:
#   color     brand colour to use instead of simple-icons' (black, or not the product's)
#   backdrop  fill behind a glyph whose letters are cut out of a square (JS, TS), drawn
#             as the real logo in both themes; the colour is then used as is
#   viewbox   crop of the 24x24 grid (MySQL: the dolphin without the wordmark)
#   stroke    extra outline width, in grid units, for thin line-art logos
GLYPH_TWEAKS = {
    "openjdk": {"color": "#ED8B00"},
    "bun": {"color": "#FBF0DF"},
    "javascript": {"backdrop": "#1f2328"},
    "typescript": {"backdrop": "#ffffff"},
    "mysql": {"viewbox": "13.4 2.6 10.4 10.4", "stroke": 0.45},
}

OCTICONS = "https://cdn.jsdelivr.net/npm/@primer/octicons@19.15.0/build/svg"
BUTTONS = [
    # (file id, label, icon: "octicon:<name>" or "si:<simple-icons slug>")
    ("email", "Email", "octicon:mail-16"),
    ("facebook", "Facebook", "si:facebook"),
]


# ---- header ------------------------------------------------------------------------

HEADER_CSS = """
.cursor{animation:blink 1.1s steps(1) infinite}
@keyframes blink{50%{opacity:0}}
.orb1{animation:drift1 18s ease-in-out infinite}
.orb2{animation:drift2 14s ease-in-out infinite}
@keyframes drift1{50%{transform:translate(-90px,24px)}}
@keyframes drift2{50%{transform:translate(0,-70px)}}
.pulse{stroke-dasharray:10 110;stroke-dashoffset:10;animation:flow 2.8s cubic-bezier(.4,0,.2,1) infinite}
@keyframes flow{to{stroke-dashoffset:-100}}
.orbit{stroke-dasharray:2 7;animation:spin 40s linear infinite}
@keyframes spin{to{stroke-dashoffset:-180}}
.live{transform-box:fill-box;transform-origin:center;animation:live 2.4s ease-out infinite}
@keyframes live{0%{transform:scale(1);opacity:.55}70%,100%{transform:scale(2.6);opacity:0}}
"""


def build_header(theme):
    t = THEMES[theme]
    H = 264

    # Agent diagram: a hub and six parts on an ellipse.
    cx, cy, rx, ry = 708, 132, 132, 94
    parts = []
    for k, label in enumerate(AGENT_PARTS):
        a = math.radians(-90 + 60 * k)
        parts.append((label, cx + rx * math.cos(a), cy + ry * math.sin(a)))

    edges = "".join(
        f'<line x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" stroke="{t["border"]}" stroke-width="1.2"/>'
        for _, x, y in parts
    )
    pulses = "".join(
        f'<line class="pulse" style="animation-delay:{k * 0.47:.2f}s" x1="{cx}" y1="{cy}" x2="{x:.1f}" y2="{y:.1f}" '
        f'pathLength="100" stroke="url(#accent)" stroke-width="2" stroke-linecap="round"/>'
        for k, (_, x, y) in enumerate(parts)
    )
    pills = []
    for k, (label, x, y) in enumerate(parts):
        w = mono_width(label, 11) + 24
        dot = t["a1"] if k % 2 == 0 else t["a2"]
        pills.append(
            f'<rect x="{x - w / 2:.1f}" y="{y - 12:.1f}" width="{w:.1f}" height="24" rx="12" fill="{t["panel"]}" stroke="{t["border"]}"/>'
            f'<circle cx="{x - w / 2 + 11:.1f}" cy="{y:.1f}" r="2.5" fill="{dot}"/>'
            f'<text x="{x + 4:.1f}" y="{y + 3.8:.1f}" text-anchor="middle" font-family="{MONO}" font-size="11" fill="{t["muted"]}">{esc(label)}</text>'
        )
    hub_w = mono_width("agent", 12) + 34
    hub = (
        f'<rect x="{cx - hub_w / 2:.1f}" y="{cy - 16}" width="{hub_w:.1f}" height="32" rx="16" fill="{t["bg"]}" stroke="url(#accent)" stroke-width="1.6"/>'
        f'<text x="{cx}" y="{cy + 4.3}" text-anchor="middle" font-family="{MONO}" font-size="12" font-weight="700" fill="{t["text"]}">agent</text>'
    )

    prompt_w = mono_width("".join(PROMPT), 14)
    body = f"""<defs>
  <clipPath id="card"><rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16"/></clipPath>
  <pattern id="dots" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1" fill="{t["dot"]}" fill-opacity="{t["dot_op"]}"/></pattern>
  <radialGradient id="orb1"><stop offset="0" stop-color="{t["a1"]}" stop-opacity="{t["orb_op"]}"/><stop offset="1" stop-color="{t["a1"]}" stop-opacity="0"/></radialGradient>
  <radialGradient id="orb2"><stop offset="0" stop-color="{t["a2"]}" stop-opacity="{t["orb_op"]}"/><stop offset="1" stop-color="{t["a2"]}" stop-opacity="0"/></radialGradient>
  <linearGradient id="name" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t["a1"]}"/><stop offset="1" stop-color="{t["a2"]}"/></linearGradient>
  <linearGradient id="accent" gradientUnits="userSpaceOnUse" x1="560" y1="0" x2="860" y2="0"><stop offset="0" stop-color="{t["a1"]}"/><stop offset="1" stop-color="{t["a2"]}"/></linearGradient>
  <linearGradient id="topline" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{t["a1"]}"/><stop offset="1" stop-color="{t["a2"]}"/></linearGradient>
</defs>
<rect x="0.5" y="0.5" width="{W - 1}" height="{H - 1}" rx="16" fill="{t["bg"]}" stroke="{t["border"]}"/>
<g clip-path="url(#card)">
  <rect width="{W}" height="{H}" fill="url(#dots)"/>
  <circle class="orb1" cx="760" cy="20" r="280" fill="url(#orb1)"/>
  <circle class="orb2" cx="880" cy="270" r="230" fill="url(#orb2)"/>
  <rect width="{W}" height="2" fill="url(#topline)"/>
</g>

<text x="48" y="64" font-family="{MONO}" font-size="14"><tspan fill="{t["a1"]}">{esc(PROMPT[0])}</tspan><tspan fill="{t["muted"]}">{esc(PROMPT[1])}</tspan></text>
<rect class="cursor" x="{48 + prompt_w + 4:.1f}" y="52" width="8" height="15" rx="1" fill="{t["a1"]}"/>
<text x="45" y="134" font-family="{SANS}" font-size="60" font-weight="800" letter-spacing="-1.8" fill="url(#name)">{esc(NAME)}</text>
<text x="48" y="174" font-family="{SANS}" font-size="20" font-weight="600" fill="{t["text"]}">{esc(ROLE[0])}<tspan dx="10" fill="{t["subtle"]}" font-weight="400">·</tspan><tspan dx="10">{esc(ROLE[1])}</tspan></text>
<text x="48" y="204" font-family="{SANS}" font-size="15" fill="{t["muted"]}">{esc(TAGLINE)}</text>
<circle class="live" cx="52" cy="232" r="4" fill="{t["ok"]}"/>
<circle cx="52" cy="232" r="4" fill="{t["ok"]}"/>
<text x="64" y="236.5" font-family="{SANS}" font-size="13" font-weight="500" fill="{t["text"]}">{esc(STATUS)}<tspan dx="9" fill="{t["subtle"]}" font-weight="400">·</tspan><tspan dx="9" fill="{t["muted"]}" font-weight="400">{esc(LOCATION)}</tspan></text>

<ellipse class="orbit" cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" fill="none" stroke="{t["border"]}" stroke-width="1"/>
<g>{edges}</g>
<g>{pulses}</g>
<g>{"".join(pills)}</g>
{hub}"""
    title = f"{NAME}: {' · '.join(ROLE)}. {TAGLINE} {STATUS}. {LOCATION}."
    return svg(W, H, title, body, HEADER_CSS)


# ---- toolbox -----------------------------------------------------------------------

def glyph_svg(slug, glyph, t, x, y, size):
    d, color = glyph
    tweak = GLYPH_TWEAKS.get(slug, {})
    color = tweak.get("color", color)
    inner = ""
    if "backdrop" in tweak:
        inner = f'<rect x="1.5" y="1.5" width="21" height="21" fill="{tweak["backdrop"]}"/>'
    else:
        color = readable(color, t["bg"], 3.0)
    stroke = tweak.get("stroke")
    outline = f' stroke="{color}" stroke-width="{stroke}" stroke-linejoin="round"' if stroke else ""
    inner += f'<path fill="{color}"{outline} d="{d}"/>'
    viewbox = tweak.get("viewbox", "0 0 24 24")
    return f'<svg x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}" viewBox="{viewbox}">{inner}</svg>'


def build_toolbox(theme, glyphs):
    t = THEMES[theme]
    cols, gap, pad, tile, glyph = 2, 16, 20, 44, 22
    panel_w = (W - (cols - 1) * gap) / cols
    per_line = max(len(items) for _, _, items in TOOLBOX)
    slot = (panel_w - 2 * pad) / per_line
    head = 52
    panel_h = pad + head + tile + 21 + 16

    parts = []
    for n, (group, desc, items) in enumerate(TOOLBOX):
        row, col = divmod(n, cols)
        gx, gy = col * (panel_w + gap), row * (panel_h + gap)
        parts.append(
            f'<rect x="{gx + 0.5:.1f}" y="{gy + 0.5:.1f}" width="{panel_w - 1:.1f}" height="{panel_h - 1:.1f}" rx="12" fill="{t["panel"]}" stroke="{t["border"]}"/>'
            f'<rect x="{gx + pad:.1f}" y="{gy + pad + 1:.1f}" width="3" height="15" rx="1.5" fill="url(#accent)"/>'
            f'<text x="{gx + pad + 12:.1f}" y="{gy + pad + 13.5:.1f}" font-family="{SANS}" font-size="14" font-weight="600" fill="{t["text"]}">{esc(group)}</text>'
            f'<text x="{gx + pad:.1f}" y="{gy + pad + 36:.1f}" font-family="{SANS}" font-size="12.5" fill="{t["muted"]}">{esc(desc)}</text>'
        )
        for k, (slug, label) in enumerate(items):
            sx = gx + pad + slot * k + slot / 2
            ty = gy + pad + head
            parts.append(
                f'<rect x="{sx - tile / 2 + 0.5:.1f}" y="{ty + 0.5:.1f}" width="{tile - 1}" height="{tile - 1}" rx="11" fill="{t["bg"]}" stroke="{t["border"]}"/>'
                + glyph_svg(slug, glyphs[slug], t, sx - glyph / 2, ty + (tile - glyph) / 2, glyph)
                + f'<text x="{sx:.1f}" y="{ty + tile + 17:.1f}" text-anchor="middle" font-family="{SANS}" font-size="11" font-weight="500" fill="{t["muted"]}">{esc(label)}</text>'
            )

    rows = -(-len(TOOLBOX) // cols)
    H = rows * panel_h + (rows - 1) * gap
    body = (
        f'<defs><linearGradient id="accent" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0" stop-color="{t["a1"]}"/><stop offset="1" stop-color="{t["a2"]}"/></linearGradient></defs>\n'
        + "".join(parts)
    )
    title = "Toolbox. " + " ".join(f"{g}: {', '.join(l for _, l in it)}." for g, _, it in TOOLBOX)
    return svg(W, int(H), title, body, mono=False)


# ---- buttons -----------------------------------------------------------------------

def load_button_icon(ref):
    kind, name = ref.split(":", 1)
    if kind == "si":
        d, _ = brand_icon(name)
        return d, 24
    src = fetch(f"{OCTICONS}/{name}.svg")
    d = src.split(' d="', 1)[1].split('"', 1)[0]
    return d, 16


def build_button(theme, label, icon):
    t = THEMES[theme]
    d, grid = icon
    w, h, size = 124, 38, 16
    body = (
        f'<rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="9" fill="{t["panel"]}" stroke="{t["border"]}"/>'
        f'<path transform="translate(16 {(h - size) / 2}) scale({size / grid:.4f})" fill="{t["text"]}" d="{d}"/>'
        f'<text x="{16 + size + 10}" y="{h / 2 + 4.6:.1f}" font-family="{SANS}" font-size="13.5" font-weight="600" fill="{t["text"]}">{esc(label)}</text>'
    )
    return svg(w, h, label, body, mono=False)


def main():
    glyphs = {slug: brand_icon(slug) for _, _, items in TOOLBOX for slug, _ in items}
    icons = {key: load_button_icon(ref) for key, _, ref in BUTTONS}
    for theme in THEMES:
        (ASSETS / f"header-{theme}.svg").write_text(build_header(theme))
        (ASSETS / f"toolbox-{theme}.svg").write_text(build_toolbox(theme, glyphs))
        for key, label, _ in BUTTONS:
            (ASSETS / f"btn-{key}-{theme}.svg").write_text(build_button(theme, label, icons[key]))
        print(f"built {theme}: header, toolbox, {len(BUTTONS)} buttons")


if __name__ == "__main__":
    main()
