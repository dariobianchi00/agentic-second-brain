# Design System: how to use it

Optional. Fill this in for your own entities (companies, products or ventures you present for).

## The rule

Any HTML or PDF for a company or topic uses that entity's design system — **colour, font and logo**. That's it.
1. **Colour + font:** `<entity>/theme.css` (never hand-write either).
2. **Logo:** `<entity>/assets/`, on page 1 / the page header. A product sub-brand may use its own product logo when the document is about one product, else the group wordmark.
3. **Which entity:** the company or topic the doc is about. Personal / no entity → the neutral style (`/brain:gdocs pdf`).

One design system, one theme per entity. Every theme uses **the same token names**, so a page can switch entity by swapping one CSS file. Take values from each entity's live website or brand guide, and mark every value *observed* (with its source) or *proposed* in `tokens.json` → `provenance` and in `BRAND.md`.

**Where things live:** this README and `build.py` ship in the deck skill (`design-system/`); a vault that has entities may keep a copy in `Instructions/Design_System/_build/`. Each vault holds **only its own entities** in `<vault>/Instructions/Design_System/<entity>/`. **An entity that isn't in the current vault → stop and say so; never fall back to another theme.**

## Which file for which entity

Keep a table like this in your vault's copy:

| # | Entity | Load | Brand notes | Default | Confidence |
|---|---|---|---|---|---|
| 1 | Acme | `acme/theme.css` | `acme/BRAND.md` | light | high |
| 2 | Acme × Partner (one document carrying both) | `acme-partner/theme.css` | `acme-partner/BRAND.md` | light | proposed |

Each folder holds: `tokens.json` (source of truth) · `theme.css` (generated) · `preview.html` (open in a browser to approve) · `BRAND.md` · `assets/` (logos).

**Joint theme (optional):** only for a document that carries two entities. Neutral base; ownership via modifier classes on badges, rows, cards, KPIs, quotes and bars. A joint theme folder may hold `_src/` (component CSS + a preview snippet that `build.py` appends via `extra_css` / `preview_extra` in `tokens.json`).

## Editing
1. Edit `<entity>/tokens.json`. Never hand-edit `theme.css` or `preview.html`.
2. Rebuild from the vault root: `python3 -I "Instructions/Design_System/_build/build.py"` (or pass one entity name; `--root <dir>` to run from anywhere). Standard library only, no network; it prints the WCAG table below.
3. Open `<entity>/preview.html` and check it.

## HTML pages
```html
<html lang="en">            <!-- add data-theme="dark" for dark -->
<link rel="stylesheet" href="../../Instructions/Design_System/acme/theme.css">
```
- For pages deployed outside the vault (a static host, GitHub Pages), **copy** `theme.css` + the logo files next to the page, or inline the CSS. A relative path into the vault will not resolve once the page is served.
- Components (same class names in every theme): `.ds-eyebrow`, `.ds-display`, `.ds-lead`, `.ds-card`, `.ds-panel`, `.ds-slide` (+ `--brand`), `.ds-btn-primary|secondary|brand`, `.ds-badge` (+ `is-success|warning|danger`), `table` (+ `td.num`), `.ds-kpis > .ds-kpi` (`-label`, `-value`, `-delta up|down`), `.ds-callout` (+ `is-*`), `.ds-logo-on-light|on-dark`, `.ds-page`, `.ds-page-break`, `.ds-avoid-break`, `.ds-no-print`.
- Charts: use `var(--ds-chart-1)` … `var(--ds-chart-6)` in order. Inline SVG needs `style="fill:var(--ds-chart-1)"`, because the `fill=` attribute does not resolve `var()`.
- Dark mode is **opt-in** (`data-theme="dark"`). It does not follow the OS, so a document always looks the same for every reader.
- Sub-brand accents: `--ds-product-<name>` (from `products` in `tokens.json`). Use them as accents only; the group palette stays the base.

## Decks: Marp / PPT
- **Marp:** put the theme's `:root { … }` variables and the needed component rules into the deck's `style:` block, then target `section` instead of `body`. Fonts come from the same Google Fonts `@import` at the top of `theme.css`.
- **Marp dark decks: never use markdown tables.** The theme forces light cells and this cannot be fixed. Use structured bullets (`- **Name** — Detail — **Deadline**`) or the HTML `.ds-kpi` tiles.
- **Keynotes:** dark, visual slides — `data-theme="dark"` values plus `.ds-slide--brand` for dividers.
- **PPTX (python-pptx or a pptx skill):** read `tokens.json`. The slide master gets `color.light.bg`/`ink`, accents 1 to 6 get `chart.light`, and fonts get `font.display.family` / `font.body.family`. PowerPoint substitutes a font that is not installed; for a licensed font, set an open fallback.

## PDF
- Use the same HTML → PDF route as `/brain:gdocs pdf`: Chrome headless `--print-to-pdf --no-pdf-header-footer`. Add `--virtual-time-budget=5000` so web fonts load before printing.
- `theme.css` ships the print rules: `@page { size: A4; margin: 16mm 16mm 18mm }`. Printing forces light colours, keeps colour fills (`print-color-adjust: exact`), stops headings being stranded at the bottom of a page, repeats table headers, and avoids breaking tables, KPI tiles, callouts, cards, SVGs and images across pages.
- Force a break with `<div class="ds-page-break"></div>`. Keep a block together with `.ds-avoid-break`.
- `.ds-slide` elements print one per page on a 13.333×7.5in (16:9) named page (`@page slide`), so a slide-style HTML page exports as a deck PDF.
- Google Docs import strips custom CSS, so a Google Doc stays plain by design; the *PDF* path uses the entity theme when one applies, and black headings otherwise.

## Screen-font rule
No display fonts that distort at large sizes on screen. Prefer screen-safe sans fonts; test a font at display size before adopting it.

## Fonts and licensing
Record per entity: display / body font, licence (open or commercial), and the open fallback to use where the licensed font is not available.

## Accessibility: WCAG 2.x contrast (computed by `build.py`)
AA needs 4.5:1 for body text and 3:1 for large text (≥24px, or ≥18.7px bold) and graphics. `build.py` checks nine pairs per mode (body ink, muted ink, tinted panels, links, button labels, primary as graphic, secondary and accent fills) and prints the table; paste it here. Rules:
- A brand's own button pairing may pass only for large text; copy it as-is from the live site, but use the brand primary only for fills, bars, large headings and buttons.
- Use `--ds-primary-strong` for small coloured text; make sure every theme's `primary-strong` passes AA.

Each `preview.html` shows the full table.
