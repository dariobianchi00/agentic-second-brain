#!/usr/bin/env python3
"""Design System builder.

tokens.json (per entity) is the source of truth. This script regenerates, for each entity:
  <entity>/theme.css    CSS custom properties (identical names across entities) + base components + print CSS
  <entity>/preview.html self-contained specimen page (links ./theme.css)
and prints a WCAG contrast report (markdown) for the README.

Run from a vault root:  python3 -I <deck skill>/design-system/build.py        (all entities in this vault)
                        python3 -I <deck skill>/design-system/build.py acme   (one)
      or anywhere:      ... build.py --root "<vault>/Instructions/Design_System"
Stdlib only. No network.
"""
import json, os, sys, html

# This script lives in the deck skill; each vault holds only its own
# entities in <vault>/Instructions/Design_System/<entity>/. ROOT = that folder of the vault you run it from
# (or --root <dir>); ENTITIES = every subfolder with a tokens.json.
HERE = os.path.dirname(os.path.abspath(__file__))
_args = sys.argv[1:]
if "--root" in _args:
    _i = _args.index("--root"); ROOT = os.path.abspath(_args[_i + 1]); del _args[_i:_i + 2]
else:
    ROOT = os.path.abspath(os.path.join("Instructions", "Design_System"))
sys.argv = sys.argv[:1] + _args
ENTITIES = sorted(d for d in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, d, "tokens.json"))) if os.path.isdir(ROOT) else []

# ------------------------------------------------------------------ WCAG
def _lin(c):
    c = c / 255
    return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

def lum(hexv):
    h = hexv.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    return 0.2126 * _lin(r) + 0.7152 * _lin(g) + 0.0722 * _lin(b)

def contrast(a, b):
    la, lb = sorted((lum(a), lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)

def grade(r, large=False):
    if large:
        return "AA-large" if r >= 3 else "FAIL"
    return "AAA" if r >= 7 else "AA" if r >= 4.5 else "AA-large only" if r >= 3 else "FAIL"

# (fg, bg, use, large?)
PAIRS = [
    ("ink", "bg", "body text", False),
    ("ink_muted", "bg", "secondary text", False),
    ("ink", "surface_alt", "text on tinted panel", False),
    ("ink_muted", "surface_alt", "muted text on tinted panel", False),
    ("primary_strong", "bg", "links / coloured text", False),
    ("primary_ink", "primary", "primary button label", False),
    ("primary", "bg", "primary as graphic / large text", True),
    ("secondary_ink", "secondary", "secondary fill label", False),
    ("accent_ink", "accent", "accent fill label", False),
]

def contrast_rows(tok, mode):
    c = tok["color"][mode]
    rows = []
    # optional "extra_pairs" (list of [fg, bg, use, large]) checks a theme's extra colour keys
    for fg, bg, use, large in PAIRS + [tuple(p) for p in tok.get("extra_pairs", [])]:
        r = contrast(c[fg], c[bg])
        rows.append((fg, bg, c[fg], c[bg], use, r, grade(r, large)))
    return rows

# ------------------------------------------------------------------ CSS
COLOR_KEYS = ["bg", "surface", "surface_alt", "ink", "ink_muted", "border", "primary", "primary_strong",
              "primary_bright", "primary_ink", "primary_soft", "secondary", "secondary_ink", "accent",
              "accent_ink", "success", "warning", "danger"]

def var(k):
    return "--ds-" + k.replace("_", "-")

def color_block(tok, mode):
    c = tok["color"][mode]
    lines = [f"  {var(k)}: {c[k]};" for k in COLOR_KEYS]
    lines += [f"  {var(k)}: {v};" for k, v in c.items() if k not in COLOR_KEYS]  # optional extra colour keys
    for i, v in enumerate(tok["chart"][mode], 1):
        lines.append(f"  --ds-chart-{i}: {v};")
    return "\n".join(lines)

def theme_css(tok):
    t, f, r = tok["type"], tok["font"], tok["radius"]
    sz, wt, tr, lh = t["size"], t["weight"], t["tracking"], t["line_height"]
    static = [
        f"  --ds-font-display: {f['display']['stack']};",
        f"  --ds-font-body: {f['body']['stack']};",
        f"  --ds-font-mono: {f['mono']['stack']};",
    ]
    static += [f"  --ds-size-{k}: {v};" for k, v in sz.items()]
    static += [f"  --ds-weight-{k}: {v};" for k, v in wt.items()]
    static += [f"  --ds-tracking-{k}: {v};" for k, v in tr.items()]
    static += [f"  --ds-leading-{k}: {v};" for k, v in lh.items()]
    static += [f"  --ds-eyebrow-transform: {t['eyebrow_transform']};"]
    static += [f"  --ds-radius-{k}: {v};" for k, v in r.items()]
    static += ["  --ds-radius-pill: 9999px;"]
    static += [f"  --ds-btn-transform: {tok['button']['transform']};",
               f"  --ds-btn-tracking: {tok['button']['tracking']};",
               f"  --ds-btn-weight: {tok['button']['weight']};"]
    static += [f"  --ds-space-{k}: {v};" for k, v in tok["space"].items()]
    static += [f"  --ds-shadow-card: {tok['shadow']['card']};"]
    static += [f"  --ds-gradient-{k}: {v};" for k, v in tok["gradient"].items() if k in ("brand", "hero")]
    static += [f"  --ds-hero-ink: {tok['gradient'].get('hero_ink', '#ffffff')};"]
    for p, spec in tok.get("products", {}).items():
        static.append(f"  --ds-product-{p}: {spec['accent']};")
    licensed = "LICENSED" in f["display"]["license"]
    head = f"""/* ==========================================================================
   {tok['name']} — Design System theme  (generated by _build/build.py from tokens.json — edit tokens, not this file)
   Site: {tok['site']}   Updated: {tok['last_updated']}   Default mode: {tok['default_mode']}
   Display font: {f['display']['family']} — {f['display']['license']}
   Usage: <link rel="stylesheet" href=".../{tok['entity']}/theme.css">  ·  dark: <html data-theme="dark">
   Token names are identical across entities: swap this file to re-brand a page.
   ========================================================================== */
@import url("{f['google_fonts_url']}");
"""
    if licensed:
        head += f"/* {f['display']['family']} is licensed and NOT loaded here. If installed locally it is used first; otherwise the Google fallback renders. */\n"
    css = head + f"""
:root {{
  color-scheme: light;
{color_block(tok, 'light')}
{chr(10).join(static)}
}}

[data-theme="dark"] {{
  color-scheme: dark;
{color_block(tok, 'dark')}
}}
"""
    css += BASE_CSS
    if tok.get("extra_css"):  # optional entity component source, appended verbatim
        with open(os.path.join(ROOT, tok["entity"], tok["extra_css"])) as fh:
            css += "\n" + fh.read()
    return css

BASE_CSS = r"""
/* ---------- base ---------- */
*, *::before, *::after { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; }
body {
  margin: 0; background: var(--ds-bg); color: var(--ds-ink);
  font-family: var(--ds-font-body); font-size: var(--ds-size-body); line-height: var(--ds-leading-body);
  font-weight: var(--ds-weight-body); -webkit-font-smoothing: antialiased;
}
[data-theme="dark"] { background: var(--ds-bg); color: var(--ds-ink); }
h1, h2, h3, h4, .ds-display {
  font-family: var(--ds-font-display); font-weight: var(--ds-weight-heading);
  line-height: var(--ds-leading-heading); letter-spacing: var(--ds-tracking-heading);
  color: var(--ds-ink); margin: 0 0 var(--ds-space-3);
}
.ds-display { font-size: var(--ds-size-display); font-weight: var(--ds-weight-display); letter-spacing: var(--ds-tracking-display); }
h1 { font-size: var(--ds-size-h1); }
h2 { font-size: var(--ds-size-h2); }
h3 { font-size: var(--ds-size-h3); }
h4 { font-size: var(--ds-size-body); font-weight: var(--ds-weight-strong); }
p { margin: 0 0 var(--ds-space-4); }
strong, b { font-weight: var(--ds-weight-strong); }
small, .ds-small { font-size: var(--ds-size-small); }
a { color: var(--ds-primary-strong); text-underline-offset: 2px; }
code, pre, .ds-mono { font-family: var(--ds-font-mono); font-size: .9em; }
hr { border: 0; border-top: 1px solid var(--ds-border); margin: var(--ds-space-6) 0; }
.ds-muted { color: var(--ds-ink-muted); }
.ds-eyebrow {
  display: block; font-family: var(--ds-font-body); font-size: var(--ds-size-eyebrow); font-weight: var(--ds-weight-strong);
  text-transform: var(--ds-eyebrow-transform); letter-spacing: var(--ds-tracking-eyebrow);
  color: var(--ds-primary-strong); margin-bottom: var(--ds-space-2);
}
.ds-lead { font-size: calc(var(--ds-size-body) * 1.2); color: var(--ds-ink-muted); max-width: 62ch; }
.ds-container { max-width: 1120px; margin: 0 auto; padding: var(--ds-space-7) var(--ds-space-5); }

/* ---------- card / surface ---------- */
.ds-card { background: var(--ds-surface); border: 1px solid var(--ds-border); border-radius: var(--ds-radius-lg); padding: var(--ds-space-5); box-shadow: var(--ds-shadow-card); }
.ds-panel { background: var(--ds-surface-alt); border-radius: var(--ds-radius-lg); padding: var(--ds-space-5); }

/* ---------- slide-style title block (16:9) ---------- */
.ds-slide {
  position: relative; aspect-ratio: 16 / 9; width: 100%; overflow: hidden;
  border-radius: var(--ds-radius-lg); padding: 6% 7%;
  display: flex; flex-direction: column; justify-content: flex-end;
  background: var(--ds-bg); color: var(--ds-ink); border: 1px solid var(--ds-border);
}
.ds-slide--brand { background: var(--ds-gradient-hero); color: var(--ds-hero-ink); border: 0; }
.ds-slide--brand h1, .ds-slide--brand .ds-display, .ds-slide--brand .ds-eyebrow { color: var(--ds-hero-ink); }
.ds-slide--brand .ds-lead { color: var(--ds-hero-ink); opacity: .85; }
.ds-slide .ds-slide-logo { position: absolute; top: 6%; left: 7%; height: 28px; width: auto; }
.ds-slide .ds-slide-meta { position: absolute; top: 6%; right: 7%; font-size: var(--ds-size-small); opacity: .75; }

/* ---------- buttons ---------- */
.ds-btn {
  display: inline-flex; align-items: center; gap: .5em; cursor: pointer; text-decoration: none;
  font-family: var(--ds-font-body); font-size: 15px; font-weight: var(--ds-btn-weight);
  text-transform: var(--ds-btn-transform); letter-spacing: var(--ds-btn-tracking);
  padding: 12px 22px; border-radius: var(--ds-radius-button); border: 1px solid transparent; line-height: 1.2;
}
.ds-btn-primary { background: var(--ds-primary); color: var(--ds-primary-ink); }
.ds-btn-primary:hover { background: var(--ds-primary-strong); }
.ds-btn-secondary { background: transparent; color: var(--ds-ink); border-color: var(--ds-border); }
.ds-btn-secondary:hover { border-color: var(--ds-ink); }
.ds-btn-brand { background: var(--ds-gradient-brand); color: #fff; }

/* ---------- badge ---------- */
.ds-badge { display: inline-block; font-size: var(--ds-size-small); font-weight: var(--ds-weight-strong); padding: 2px 10px; border-radius: var(--ds-radius-pill); background: var(--ds-primary-soft); color: var(--ds-primary-strong); }
.ds-badge.is-success { background: color-mix(in srgb, var(--ds-success) 14%, transparent); color: var(--ds-success); }
.ds-badge.is-warning { background: color-mix(in srgb, var(--ds-warning) 14%, transparent); color: var(--ds-warning); }
.ds-badge.is-danger  { background: color-mix(in srgb, var(--ds-danger) 14%, transparent);  color: var(--ds-danger); }

/* ---------- tables ---------- */
table, .ds-table { width: 100%; border-collapse: collapse; font-size: calc(var(--ds-size-body) * .94); margin: 0 0 var(--ds-space-5); }
th { text-align: left; font-weight: var(--ds-weight-strong); color: var(--ds-ink); background: var(--ds-surface-alt); border-bottom: 2px solid var(--ds-primary); padding: 10px 12px; }
td { padding: 10px 12px; border-bottom: 1px solid var(--ds-border); vertical-align: top; }
tbody tr:nth-child(even) td { background: color-mix(in srgb, var(--ds-surface-alt) 45%, transparent); }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }

/* ---------- KPI tiles ---------- */
.ds-kpis { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr)); gap: var(--ds-space-4); margin: 0 0 var(--ds-space-5); }
.ds-kpi { background: var(--ds-surface); border: 1px solid var(--ds-border); border-radius: var(--ds-radius-lg); padding: var(--ds-space-4) var(--ds-space-5); border-top: 3px solid var(--ds-primary); }
.ds-kpi-label { font-size: var(--ds-size-small); color: var(--ds-ink-muted); text-transform: var(--ds-eyebrow-transform); letter-spacing: var(--ds-tracking-eyebrow); }
.ds-kpi-value { font-family: var(--ds-font-display); font-size: 34px; font-weight: var(--ds-weight-strong); letter-spacing: var(--ds-tracking-display); line-height: 1.1; margin: 4px 0; font-variant-numeric: tabular-nums; }
.ds-kpi-delta { font-size: var(--ds-size-small); font-weight: var(--ds-weight-strong); }
.ds-kpi-delta.up { color: var(--ds-success); }
.ds-kpi-delta.down { color: var(--ds-danger); }

/* ---------- callouts ---------- */
.ds-callout { border-left: 4px solid var(--ds-primary); background: var(--ds-primary-soft); color: var(--ds-ink); padding: var(--ds-space-4) var(--ds-space-5); border-radius: 0 var(--ds-radius-md) var(--ds-radius-md) 0; margin: 0 0 var(--ds-space-5); }
.ds-callout > :last-child { margin-bottom: 0; }
.ds-callout-title { font-weight: var(--ds-weight-strong); display: block; margin-bottom: 4px; }
.ds-callout.is-success { border-color: var(--ds-success); background: color-mix(in srgb, var(--ds-success) 10%, var(--ds-bg)); }
.ds-callout.is-warning { border-color: var(--ds-warning); background: color-mix(in srgb, var(--ds-warning) 10%, var(--ds-bg)); }
.ds-callout.is-danger  { border-color: var(--ds-danger);  background: color-mix(in srgb, var(--ds-danger) 10%, var(--ds-bg)); }

/* ---------- logo ---------- */
.ds-logo { height: 28px; width: auto; display: block; }
.ds-logo-on-light { display: block; } .ds-logo-on-dark { display: none; }
[data-theme="dark"] .ds-logo-on-light { display: none; } [data-theme="dark"] .ds-logo-on-dark { display: block; }

/* ---------- document page (A4) ---------- */
.ds-page { background: #fff; color: var(--ds-ink); width: 210mm; max-width: 100%; min-height: 120mm; padding: 16mm 18mm; margin: 0 auto; box-shadow: var(--ds-shadow-card); border: 1px solid var(--ds-border); }
.ds-page-header { display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid var(--ds-primary); padding-bottom: 8px; margin-bottom: 16px; }
.ds-page-footer { border-top: 1px solid var(--ds-border); margin-top: 16px; padding-top: 6px; font-size: 10px; color: var(--ds-ink-muted); display: flex; justify-content: space-between; }
.ds-page-break { break-after: page; page-break-after: always; }
.ds-avoid-break { break-inside: avoid; page-break-inside: avoid; }

/* ---------- print / PDF (Chrome headless --print-to-pdf) ---------- */
@page { size: A4; margin: 16mm 16mm 18mm; }
@page slide { size: 13.333in 7.5in; margin: 0; }
@media print {
  :root, [data-theme="dark"] { color-scheme: light; }
  html, body { background: #fff !important; }
  body { font-size: 10.5pt; line-height: 1.45; -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  h1 { font-size: 22pt; } h2 { font-size: 16pt; } h3 { font-size: 12.5pt; }
  h1, h2, h3, h4 { break-after: avoid; page-break-after: avoid; }
  p, li { orphans: 3; widows: 3; }
  table, .ds-kpis, .ds-kpi, .ds-callout, .ds-card, figure, svg, img { break-inside: avoid; page-break-inside: avoid; }
  thead { display: table-header-group; } tr { break-inside: avoid; }
  a { color: var(--ds-ink); text-decoration: underline; }
  .ds-page { width: auto; min-height: 0; padding: 0; margin: 0; box-shadow: none; border: 0; }
  .ds-slide { page: slide; break-after: page; width: 13.333in; height: 7.5in; aspect-ratio: auto; border-radius: 0; border: 0; }
  .ds-no-print { display: none !important; }
  .ds-card, .ds-kpi { box-shadow: none; }
}
"""

# ------------------------------------------------------------------ preview
def esc(s):
    return html.escape(str(s))

def chart_svg(n=6):
    vals = [62, 48, 35, 27, 18, 10]
    line = [20, 34, 30, 46, 58, 64]
    w, h, pad = 560, 240, 32
    bw = (w - 2 * pad) / n
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%" role="img" aria-label="Sample chart in the chart palette" style="max-width:{w}px;font-family:var(--ds-font-body)">']
    for i in range(5):
        y = pad + i * (h - 2 * pad) / 4
        out.append(f'<line x1="{pad}" x2="{w - pad}" y1="{y:.1f}" y2="{y:.1f}" style="stroke:var(--ds-border)" stroke-width="1"/>')
    for i, v in enumerate(vals):
        x = pad + i * bw + bw * 0.18
        bh = (h - 2 * pad) * v / 70
        out.append(f'<rect x="{x:.1f}" y="{h - pad - bh:.1f}" width="{bw * 0.64:.1f}" height="{bh:.1f}" rx="3" style="fill:var(--ds-chart-{i + 1})"/>')
        out.append(f'<text x="{x + bw * 0.32:.1f}" y="{h - pad + 16}" text-anchor="middle" font-size="11" style="fill:var(--ds-ink-muted)">S{i + 1}</text>')
    pts = " ".join(f"{pad + i * bw + bw / 2:.1f},{h - pad - (h - 2 * pad) * v / 70:.1f}" for i, v in enumerate(line))
    out.append(f'<polyline points="{pts}" fill="none" stroke-width="2.5" style="stroke:var(--ds-ink)"/>')
    for p in pts.split():
        x, y = p.split(",")
        out.append(f'<circle cx="{x}" cy="{y}" r="3.5" style="fill:var(--ds-bg);stroke:var(--ds-ink)" stroke-width="2"/>')
    out.append("</svg>")
    return "".join(out)

def swatches(tok, mode):
    c = tok["color"][mode]
    bg = c["bg"]
    cells = []
    for k in COLOR_KEYS:
        v = c[k]
        r_bg = contrast(v, bg)
        r_w, r_k = contrast(v, "#ffffff"), contrast(v, "#000000")
        label_col = "#ffffff" if r_w >= r_k else "#000000"
        cells.append(f'<div class="sw"><div class="chip" style="background:{v};color:{label_col}">{esc(v)}</div>'
                     f'<div class="meta"><code>{var(k)}</code><br><span class="ds-muted">vs bg {r_bg:.2f}:1</span></div></div>')
    for k, v in c.items():  # optional extra colour keys
        if k in COLOR_KEYS:
            continue
        label_col = "#ffffff" if contrast(v, "#fff") >= contrast(v, "#000") else "#000000"
        cells.append(f'<div class="sw"><div class="chip" style="background:{v};color:{label_col}">{esc(v)}</div>'
                     f'<div class="meta"><code>{var(k)}</code><br><span class="ds-muted">vs bg {contrast(v, bg):.2f}:1</span></div></div>')
    for i, v in enumerate(tok["chart"][mode], 1):
        r_bg = contrast(v, bg)
        label_col = "#ffffff" if contrast(v, "#fff") >= contrast(v, "#000") else "#000000"
        cells.append(f'<div class="sw"><div class="chip" style="background:{v};color:{label_col}">{esc(v)}</div>'
                     f'<div class="meta"><code>--ds-chart-{i}</code><br><span class="ds-muted">vs bg {r_bg:.2f}:1</span></div></div>')
    return "".join(cells)

def _badge(g):
    cls = "is-danger" if g == "FAIL" else "is-warning" if "only" in g else "is-success"
    return '<span class="ds-badge ' + cls + '">' + g + "</span>"

def contrast_table(tok, mode):
    rows = "".join(
        f"<tr><td><code>{var(fg)}</code> on <code>{var(bg)}</code></td><td>{esc(use)}</td>"
        f'<td><span class="pair" style="background:{b};color:{a}">Aa {esc(a)}/{esc(b)}</span></td>'
        f'<td class="num">{r:.2f}:1</td><td>{_badge(g)}</td></tr>'
        for fg, bg, a, b, use, r, g in contrast_rows(tok, mode))
    return f'<table><thead><tr><th>Pair</th><th>Use</th><th>Sample</th><th class="num">Ratio</th><th>WCAG</th></tr></thead><tbody>{rows}</tbody></table>'

def logos_html(tok):
    light = [l for l in tok["logos"] if l["on"] == "light"]
    dark = [l for l in tok["logos"] if l["on"] == "dark"]
    def cell(l, bgvar):
        return (f'<figure class="logo-cell" style="background:{bgvar}"><img src="{esc(l["file"])}" alt="{esc(l["label"])}">'
                f'<figcaption>{esc(l["label"])}<br><span>{esc(l["provenance"])}</span></figcaption></figure>')
    light_bg, dark_bg = tok["color"]["light"]["bg"], tok["color"]["dark"]["bg"]
    return ('<div class="logo-grid">' + "".join(cell(l, light_bg) for l in light) + "</div>"
            '<div class="logo-grid dark-row">' + "".join(cell(l, dark_bg) for l in dark) + "</div>")

def products_html(tok):
    p = tok.get("products")
    if not p:
        return ""
    cells = "".join(
        f'<div class="sw"><div class="chip" style="background:{s["accent"]};color:{"#fff" if contrast(s["accent"], "#fff") >= contrast(s["accent"], "#000") else "#000"}">{esc(s["accent"])}</div>'
        f'<div class="meta"><code>--ds-product-{k}</code><br><span class="ds-muted">{esc(s["provenance"][:110])}</span></div></div>'
        for k, s in p.items())
    return f'<section class="ds-container"><span class="ds-eyebrow">Sub-brands</span><h2>Product accents</h2><p class="ds-muted">Use only as an accent on pages about that product. The group palette stays the base.</p><div class="sw-grid">{cells}</div></section>'

def preview_html(tok):
    f, t = tok["font"], tok["type"]
    first_light = next(l for l in tok["logos"] if l["on"] == "light")
    first_dark = next((l for l in tok["logos"] if l["on"] == "dark"), first_light)
    hero_logo = first_dark if tok["gradient"].get("hero_logo", "dark") == "dark" else first_light
    sizes = "".join(
        f'<div class="type-row"><code>--ds-size-{k} · {esc(v)}</code><div class="{"ds-display" if k == "display" else ""}" style="font-size:var(--ds-size-{k});'
        f'{"font-family:var(--ds-font-display);font-weight:var(--ds-weight-heading);letter-spacing:var(--ds-tracking-heading);" if k in ("h1", "h2", "h3") else ""}'
        f'{"text-transform:var(--ds-eyebrow-transform);letter-spacing:var(--ds-tracking-eyebrow);font-weight:var(--ds-weight-strong);" if k == "eyebrow" else ""}">'
        f'{"Revenue grew 18% in Q3" if k in ("display", "h1", "h2", "h3") else "The quick brown fox jumps over the lazy dog — 0123456789"}</div></div>'
        for k, v in t["size"].items())
    extra = ""
    if tok.get("preview_extra"):  # optional entity HTML snippet shown before Typography
        with open(os.path.join(ROOT, tok["entity"], tok["preview_extra"])) as fh:
            extra = fh.read()
    prov = "".join(f"<tr><td>{esc(k)}</td><td>{esc(v)}</td></tr>" for k, v in tok["provenance"].items())
    page = f"""<!doctype html>
<html lang="en" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(tok['name'])} Design System</title>
<link rel="stylesheet" href="theme.css">
<style>
  .pv-bar {{ position: sticky; top: 0; z-index: 10; display: flex; gap: 12px; align-items: center; justify-content: space-between; padding: 10px 20px; background: var(--ds-surface); border-bottom: 1px solid var(--ds-border); }}
  .pv-bar .ds-logo {{ height: 24px; }}
  .sw-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 12px; }}
  .sw {{ border: 1px solid var(--ds-border); border-radius: var(--ds-radius-md); overflow: hidden; background: var(--ds-surface); }}
  .sw .chip {{ height: 64px; display: flex; align-items: flex-end; padding: 6px 8px; font: 12px var(--ds-font-mono); }}
  .sw .meta {{ padding: 6px 8px; font-size: 12px; line-height: 1.4; }}
  .logo-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 12px; margin-bottom: 12px; }}
  .logo-cell {{ margin: 0; border: 1px solid var(--ds-border); border-radius: var(--ds-radius-md); padding: 24px 16px 12px; display: flex; flex-direction: column; align-items: center; gap: 12px; }}
  .logo-cell img {{ max-height: 56px; max-width: 90%; }}
  .logo-cell figcaption {{ font-size: 11px; text-align: center; color: #666; }}
  .dark-row .logo-cell figcaption {{ color: #bbb; }}
  .logo-cell figcaption span {{ opacity: .8; }}
  .type-row {{ display: grid; grid-template-columns: 200px 1fr; gap: 16px; align-items: baseline; padding: 10px 0; border-bottom: 1px solid var(--ds-border); }}
  .type-row > code {{ font-size: 12px; color: var(--ds-ink-muted); }}
  .pair {{ padding: 2px 8px; border-radius: 4px; font-size: 13px; white-space: nowrap; }}
  .modes {{ display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }}
  .modes > div {{ border-radius: var(--ds-radius-lg); }}
  @media (max-width: 760px) {{ .modes {{ grid-template-columns: 1fr; }} .type-row {{ grid-template-columns: 1fr; gap: 4px; }} }}
  section.ds-container {{ padding-top: 40px; padding-bottom: 8px; }}
</style>
</head>
<body>
<div class="pv-bar ds-no-print">
  <div style="display:flex;align-items:center;gap:12px">
    <img class="ds-logo ds-logo-on-light" src="{esc(first_light['file'])}" alt="{esc(tok['name'])}">
    <img class="ds-logo ds-logo-on-dark" src="{esc(first_dark['file'])}" alt="{esc(tok['name'])}">
    <strong>Design System preview</strong> <span class="ds-muted ds-small">tokens.json · {esc(tok['last_updated'])}</span>
  </div>
  <div style="display:flex;gap:8px">
    <button class="ds-btn ds-btn-secondary" type="button" onclick="var h=document.documentElement;h.dataset.theme=h.dataset.theme==='dark'?'light':'dark'">Toggle dark</button>
    <button class="ds-btn ds-btn-primary" type="button" onclick="window.print()">Print / PDF</button>
  </div>
</div>

<section class="ds-container">
  <span class="ds-eyebrow">{esc(tok['name'])} · source {esc(tok['site'])}</span>
  <h1 class="ds-display">{esc(tok['name'])} design system</h1>
  <p class="ds-lead">Default mode: <strong>{esc(tok['default_mode'])}</strong>. Confidence: {esc(tok['confidence'])}. Display font: {esc(f['display']['family'])} ({esc(f['display']['license'])}). Body: {esc(f['body']['family'])}.</p>
</section>

<section class="ds-container">
  <span class="ds-eyebrow">Logo</span><h2>Logos on light and dark</h2>
  {logos_html(tok)}
</section>

<section class="ds-container">
  <span class="ds-eyebrow">Colour</span><h2>Light palette</h2>
  <div class="sw-grid">{swatches(tok, 'light')}</div>
  <h3 style="margin-top:24px">Contrast checks (light)</h3>
  {contrast_table(tok, 'light')}
</section>

<section class="ds-container" data-theme="dark" style="border-radius:var(--ds-radius-lg)">
  <span class="ds-eyebrow">Colour</span><h2>Dark palette</h2>
  <div class="sw-grid">{swatches(tok, 'dark')}</div>
  <h3 style="margin-top:24px">Contrast checks (dark)</h3>
  {contrast_table(tok, 'dark')}
</section>

{products_html(tok)}{extra}

<section class="ds-container">
  <span class="ds-eyebrow">Typography</span><h2>Type scale</h2>
  <p class="ds-muted">Display/headings: <code>{esc(f['display']['stack'])}</code> · Body: <code>{esc(f['body']['stack'])}</code></p>
  {sizes}
</section>

<section class="ds-container">
  <span class="ds-eyebrow">Slides</span><h2>Slide-style title blocks</h2>
  <div class="modes">
    <div class="ds-slide ds-slide--brand">
      <img class="ds-slide-logo" src="{esc(hero_logo['file'])}" alt="">
      <span class="ds-slide-meta">Q4 review · 2026</span>
      <span class="ds-eyebrow">Strategy update</span>
      <h1 class="ds-display" style="font-size:clamp(24px,3.4vw,44px)">The 2027 plan in one page</h1>
      <p class="ds-lead" style="margin:0">Hero / section-divider slide on the brand gradient.</p>
    </div>
    <div class="ds-slide">
      <img class="ds-slide-logo" src="{esc(first_light['file'])}" alt="">
      <span class="ds-slide-meta">Q4 review · 2026</span>
      <span class="ds-eyebrow">Content slide</span>
      <h1 style="font-size:clamp(22px,3vw,38px)">Retention is the lever, not price</h1>
      <p class="ds-lead" style="margin:0">Light content slide: one message title, evidence below.</p>
    </div>
  </div>
</section>

<section class="ds-container">
  <span class="ds-eyebrow">Components</span><h2>KPI tiles</h2>
  <div class="ds-kpis">
    <div class="ds-kpi"><div class="ds-kpi-label">Revenue</div><div class="ds-kpi-value">$4.2M</div><div class="ds-kpi-delta up">▲ 12% QoQ</div></div>
    <div class="ds-kpi"><div class="ds-kpi-label">Active users</div><div class="ds-kpi-value">38,410</div><div class="ds-kpi-delta up">▲ 4.1%</div></div>
    <div class="ds-kpi"><div class="ds-kpi-label">Churn</div><div class="ds-kpi-value">6.8%</div><div class="ds-kpi-delta down">▲ 0.9 pt</div></div>
    <div class="ds-kpi"><div class="ds-kpi-label">NPS</div><div class="ds-kpi-value">41</div><div class="ds-kpi-delta">flat</div></div>
  </div>
  <p class="ds-small ds-muted">Sample numbers for layout only.</p>

  <h2>Table</h2>
  <table>
    <thead><tr><th>Initiative</th><th>Owner</th><th>Status</th><th class="num">Budget</th></tr></thead>
    <tbody>
      <tr><td>Pricing test</td><td>Growth</td><td><span class="ds-badge is-success">On track</span></td><td class="num">$120k</td></tr>
      <tr><td>Onboarding rebuild</td><td>Product</td><td><span class="ds-badge is-warning">At risk</span></td><td class="num">$340k</td></tr>
      <tr><td>Data platform</td><td>Analytics</td><td><span class="ds-badge is-danger">Blocked</span></td><td class="num">$85k</td></tr>
      <tr><td>Partner channel</td><td>Commercial</td><td><span class="ds-badge">Planned</span></td><td class="num">$60k</td></tr>
    </tbody>
  </table>

  <h2>Callouts</h2>
  <div class="ds-callout"><span class="ds-callout-title">Recommendation</span>Default callout, primary-tinted. Use for the one thing the reader must take away.</div>
  <div class="ds-callout is-warning"><span class="ds-callout-title">Risk</span>Warning callout.</div>
  <div class="ds-callout is-danger"><span class="ds-callout-title">Blocker</span>Danger callout.</div>

  <h2>Buttons</h2>
  <p style="display:flex;gap:12px;flex-wrap:wrap">
    <a class="ds-btn ds-btn-primary" href="#">Primary action</a>
    <a class="ds-btn ds-btn-secondary" href="#">Secondary</a>
    <a class="ds-btn ds-btn-brand" href="#">Brand gradient</a>
  </p>

  <h2>Chart palette</h2>
  <div class="ds-card">{chart_svg()}</div>
  <p class="ds-small ds-muted">Bars use <code>--ds-chart-1…6</code> in order; the line uses <code>--ds-ink</code>.</p>
</section>

<section class="ds-container">
  <span class="ds-eyebrow">Print / PDF</span><h2>Document page sample</h2>
  <p class="ds-muted ds-no-print">This block is what a PDF page looks like. Press <strong>Print / PDF</strong>: the theme forces light colours, A4 margins and avoids breaking tables, KPI tiles and callouts across pages.</p>
  <div class="ds-page">
    <div class="ds-page-header"><img class="ds-logo" src="{esc(first_light['file'])}" alt="" style="height:22px"><span class="ds-small ds-muted">Confidential · 19 Oct 2026</span></div>
    <span class="ds-eyebrow">Memo</span>
    <h2>Answer first: what we recommend</h2>
    <p>Lead with the decision, then the three reasons, then the evidence. Body copy is set in the body font at print size, with headings in the display face.</p>
    <div class="ds-callout ds-avoid-break"><span class="ds-callout-title">Decision needed</span>Approve option B by Friday.</div>
    <table class="ds-avoid-break"><thead><tr><th>Option</th><th class="num">Cost</th><th class="num">Impact</th></tr></thead>
      <tbody><tr><td>A — status quo</td><td class="num">$0</td><td class="num">Low</td></tr><tr><td>B — targeted fix</td><td class="num">$90k</td><td class="num">High</td></tr></tbody></table>
    <div class="ds-page-footer"><span>{esc(tok['name'])}</span><span>Page 1</span></div>
  </div>
</section>

<section class="ds-container">
  <span class="ds-eyebrow">Sources</span><h2>Provenance</h2>
  <table><thead><tr><th>Token / value</th><th>Observed or proposed</th></tr></thead><tbody>{prov}</tbody></table>
</section>
</body>
</html>
"""
    return page

# ------------------------------------------------------------------ main
def main():
    targets = sys.argv[1:] or ENTITIES
    report = []
    for e in targets:
        with open(os.path.join(ROOT, e, "tokens.json")) as fh:
            tok = json.load(fh)
        with open(os.path.join(ROOT, e, "theme.css"), "w") as fh:
            fh.write(theme_css(tok))
        with open(os.path.join(ROOT, e, "preview.html"), "w") as fh:
            fh.write(preview_html(tok))
        for mode in ("light", "dark"):
            for fg, bg, a, b, use, r, g in contrast_rows(tok, mode):
                report.append(f"| {tok['name']} | {mode} | {fg} on {bg} | {a} / {b} | {r:.2f} | {g} |")
        print(f"built {e}", file=sys.stderr)
    print("| Entity | Mode | Pair | Hex | Ratio | WCAG |\n|---|---|---|---|---|---|")
    print("\n".join(report))

if __name__ == "__main__":
    main()
