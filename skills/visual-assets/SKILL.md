---
name: visual-assets
description: >-
  Create publication-grade technical infographics, data and scientific figure
  compositions, one- or two-page flyers, social media graphics, and trade-show
  print assets. Uses a code-first HTML, CSS, SVG, and Python rendering pipeline
  with mandatory visual QA and PDF font preflight.
---

# Visual Assets & Technical Collateral

Produce publication-grade visual assets with a **code-first vector and layout pipeline**.
Use deterministic Python build scripts or self-contained HTML, CSS, and inline SVG.
Render outputs through headless Chromium, Playwright, WeasyPrint, or Inkscape CLI.
Add Python raster synthesis or Matplotlib when data panels, charts, or scientific imagery require them.

This skill covers **five asset categories**:

1. **Technical infographics and workflow diagrams** — web, documentation, slides, and explainers.
2. **Data and scientific figure compositions** — experimental imaging, benchmarks, simulations, or data panels with callouts, legends, captions, and source credits.
3. **Marketing flyers, sell sheets, and two-sided handouts** — US Letter or A4 single- or two-page print and email collateral.
4. **Social media graphics** — single-image posts, banners, and multi-slide PDF carousels (LinkedIn and other platforms).
5. **Trade-show and large-format print assets** — retractable banners and backdrops with outlined fonts, bleed, safe zones, and vendor compliance.

## Inputs & Context Directory (Optional)

This skill never hardcodes brand colors, logos, messaging documents, or machine-specific paths.
When producing branded, product, or data-backed collateral, ask whether the user has a **context directory** (or set of files) containing:

- A `README.md` or brief stating the goal, audience, channel, claims or disclaimers, attribution text, and accuracy rules.
- Brand materials for the task: hex color tokens, local font files, SVG logos, and design-system or layout precedents.
- Messaging and terminology rules: style guide, tone of voice, approved or restricted phrasing, active offers/CTAs, and canonical terms.
- Source inputs: product or architecture notes, figures, screenshots, raw data, or print vendor templates.

If the user has no context directory (for example, for an unbranded diagram or standalone graphic), proceed with clean neutral defaults agreed on in Stage 1.
**Stop and ask** only when an input essential to the requested deliverable is missing (such as a print vendor template for large-format print, source data or attribution for third-party figures, or official logos/brand colors when the user asked for branded collateral).

## Non-Negotiable Guardrails

1. **Confidentiality and terminology hygiene:** Follow any confidentiality, compliance, or restricted-terminology rules from the user's brief. Keep internal codenames, unreleased implementation details, and restricted claims out of external assets unless explicitly requested. Follow [references/brand-and-messaging.md](references/brand-and-messaging.md).
2. **Audience-matched voice and claim accuracy:** Match the user's style guide or agreed audience and tone. Keep claims concrete and supported by supplied sources, omit any claims or offers the brief excludes, and flag any agent-proposed placeholder CTA for user sign-off.
3. **Fidelity, lifecycle status, and attribution:** Clearly separate shipped capabilities, planned or in-development work, and illustrative or synthetic visuals. Preserve every required third-party source credit and license string. Follow [references/scientific-fidelity.md](references/scientific-fidelity.md).
4. **Portable builds without hardcoding:** When a context or brand directory is supplied, read tokens, fonts, logos, and assets at runtime via a CLI argument (such as `--context-dir`). Avoid hardcoded user home paths in scripts or generated HTML.
5. **Mandatory visual QA (and PDF preflight):** Never hand off an uninspected output. Visually inspect every rendered PNG against [references/visual-qa-rubric.md](references/visual-qa-rubric.md). Whenever a PDF is produced, also rasterize every page with `pdftoppm`, run `pdfinfo` and `pdffonts`, and verify zero `Type 3` fonts.

## Workflow (6 Stages — Scale to Scope)

Run these stages in order and load the linked reference file for each stage.
Scale ceremony to task complexity: skip interview questions already answered or irrelevant to the deliverable, use a single HTML/SVG file for straightforward one-off diagrams, and reserve multi-script scaffolds and `HANDOFF.md` for complex or multi-round deliverables.

### Stage 1 — Intake, Context Discovery & Creative Interview

Read the user's request and inspect any supplied context directory (`README.md` or brief first, then brand, messaging, precedent, and source files).
Run a focused **creative interview** for any detail the user did not specify:

1. **Purpose, audience, and format:** Confirm asset category (1–5), target audience and tone, channel, theme (dark or light), page count, orientation, and output formats.
2. **Detail level:** Ask whether the visual should stay high-level and conceptual (focusing on concepts and outcomes) or mirror exact product UI, technical specifications, or architecture details.
3. **Structure and reading flow:** Propose 2–3 spatial layouts suited to the content rather than defaulting to stacked text cards — for example, a horizontal pipeline, comparison grid, two-column card flow, hub-and-spoke diagram, or role-based swimlanes when handoffs matter.
4. **Visual ingredients:** Identify what the reader should *see* at each step — supplied imagery or screenshots, Matplotlib or inline SVG plots, bespoke SVG schematics, or calibrated synthetic rasters when illustrating imaging or spatial data.
5. **Copy density:** Confirm whether text should stay glanceable (1–2 short sentences per beat) or act as a denser technical reference.

Load [references/brand-and-messaging.md](references/brand-and-messaging.md) to extract brand tokens, fonts, logos, and messaging rules.

### Stage 2 — Copy, Claims & Fidelity Check

Draft the exact copy before writing layout or panel code, then verify five checks (skipping any that do not apply to the deliverable):

1. **Confidentiality and restricted terms:** Remove internal codenames, unreleased implementation details, internal paths, and any restricted terms named in the brief.
2. **Claims and CTAs:** Remove excluded claims or outdated offers. Mark any placeholder CTA or unconfirmed copy as an open decision for the user.
3. **Terminology, detail level, and lifecycle:** Use consistent canonical terminology, enforce the Stage 1 detail level, and add clear disclosures for planned, in-development, or synthetic visuals. Load [references/scientific-fidelity.md](references/scientific-fidelity.md) for Categories 1–2 and technical Categories 3–5.
4. **Attribution:** Extract exact credits, DOIs/URLs, and license strings for any third-party data or imagery and assign their footer or caption placement.
5. **Voice and accuracy:** Align tone to the target audience and supplied style guide, with zero unsupported claims.

### Stage 3 — Visual Storyboard & Layout Approval Gate

Load [references/format-specs.md](references/format-specs.md) for dimensions, margins, typography scales, contrast rules, and layout patterns.

Present a concise **Visual Storyboard** and **wait for approval** (skip pausing only if the user asks to render immediately):

- **Canvas and flow:** Exact dimensions, page count, orientation, bleed and safe zones, and reading path.
- **Beat-by-beat visual plan:** Map each step or section in a compact table to its concrete visual and short accompanying copy.
- **Typography, color roles, and renderer:** Color token mapping plus renderer choice:
  - **HTML/CSS + inline SVG (standalone or via `src/build.py`) → headless Chromium or Playwright** for diagrams, infographics, handouts (with parameterized bleed), web graphics, and carousels.
  - **WeasyPrint** when a print shop requires native CSS Paged Media `@page` TrimBox/BleedBox crop marks.
  - **Inkscape CLI** when a print vendor requires outlined fonts (`--export-text-to-path`), EPS, or exact-DPI TIFF.
  - **Python raster synthesis (`src/panels.py` → `assets/panels.json`) or Matplotlib** when calibrated synthetic imagery or publication plots are needed.
- **Optional 2-variant layout proof:** When two spatial structures compete (such as swimlanes vs. a two-column card grid), offer a quick side-by-side draft so the user can choose visually before final polish.

### Stage 4 — Code-First Build

Build the deliverable as clean, deterministic source code following [references/rendering-pipeline.md](references/rendering-pipeline.md):

- **Match structure to complexity:** Use a single self-contained HTML/SVG file or lightweight script for simple one-off diagrams. For complex, multi-panel, or multi-page deliverables, separate data/raster generation (`src/panels.py` + `assets/panels.json`) from layout generation (`src/build.py`), and edit the generator rather than generated HTML.
- **Keep builds portable:** When using a context directory, pass it as a CLI argument (`--context-dir`) instead of hardcoding user home paths. Inline SVG logos and use relative paths for local static fonts so HTML renders identically across machines.
- **Prevent `Type 3` PDF fonts:** Instantiate static weights from variable fonts (`src/make_fonts.py`). Set explicit weights (`font-weight: 400` or `font-synthesis: none`) on single-weight display fonts.
- **Wire print bleed early:** Parameterize `bleed_px` in Category 3 print templates from day 1 so trim and print-bleed PDFs share one source.
- **Clean craft:** Avoid heavy shadows, cluttered borders, decorative clipart, and low-contrast muted gray ink on light print backgrounds. Use unique SVG `<defs>` IDs, crisp contrast over imagery (such as white-haloed leaders and dark-scrim scale bars when annotating rasters), and exact aspect ratios. Avoid `html2canvas` when native vector rendering is available.

### Stage 5 — Render & Export

Load [references/rendering-pipeline.md](references/rendering-pipeline.md) and run the export command for the target category:

- **Web or social PNG:** Render at exact target dimensions with `2×` or `3×` pixel scale.
- **Multi-slide carousel PDF:** Put one fixed-size `.slide` container per page with exact `@page` dimensions and `printBackground: true`.
- **Flyer or two-sided handout PDF:** Render vector PDF at exact trim size, plus a parameterized bleed variant (`0.125 in` / `3 mm`) when going to a print shop.
- **Large-format print:** Export at vendor-specified scale and DPI, outline all text via Inkscape CLI, embed or flatten images, and remove overprints.
- **Preflight and QA rasterization:** Remove stale preview PNGs before re-rendering. For PDFs, rasterize every page with `pdftoppm -png -r 200` (or `-r 300` for fine print), then run `pdfinfo` and `pdffonts`.

### Stage 6 — Visual QA Loop & Handoff

Inspect every rendered PNG (and, for PDFs, the final `pdfinfo` and `pdffonts` outputs) against [references/visual-qa-rubric.md](references/visual-qa-rubric.md):

- Check glanceability, overflow, clipping, collision, chip clearance, alignment, print contrast, font embedding (zero `Type 3` in PDFs), PDF file size, logo clarity, messaging and fidelity rules, attribution, and bleed geometry.
- If **any** defect appears, patch the source script or HTML/SVG, re-render, and re-inspect until every applicable check passes.
- **Optional handoff note (`HANDOFF.md`):** For kept, reusable, or multi-round deliverable folders, write or update `HANDOFF.md` beside the deliverable with exact rebuild commands, settled decisions, active constraints, final-run `pdffonts` and `pdfinfo` evidence (when applicable), and any open user decisions.

## Reference Routing

| Need | Reference |
|---|---|
| Context directory, brand tokens, fonts, logos, voice, and external release hygiene | [references/brand-and-messaging.md](references/brand-and-messaging.md) |
| Dimensions, margins, typography scales, contrast, and layouts for all 5 categories | [references/format-specs.md](references/format-specs.md) |
| Environment check, Chromium/Playwright, static fonts, project patterns, SVG IDs, bleed, WeasyPrint, Inkscape, and Matplotlib | [references/rendering-pipeline.md](references/rendering-pipeline.md) |
| Terminology, detail level, lifecycle status, fidelity, raster-vs-vector boundary, and attribution | [references/scientific-fidelity.md](references/scientific-fidelity.md) |
| Render-and-inspect checklist, `pdffonts`, PDF file-size budget, and preflight gates | [references/visual-qa-rubric.md](references/visual-qa-rubric.md) |

## Open-Source Pattern Attributions

This skill adapts workflow patterns from public open-source agent skills:

- Design-brief workflow, token discipline, and anti-generic layout rules from `anthropics/skills` (`canvas-design`, `brand-guidelines`, `frontend-design`, Apache-2.0).
- Publication Matplotlib defaults and iterative visual QA loop from `K-Dense-AI/scientific-agent-skills` (`scientific-visualization`, MIT).
- Self-contained HTML and inline SVG technical diagramming from `nicobailon/visual-explainer` (MIT) and `cathrynlavery/diagram-design` (MIT).
- Headless Playwright `@2x` PNG export and fixed-stage HTML slide layout from `lovstudio/skill-card` (MIT) and `zarazhangrui/frontend-slides` (MIT).
