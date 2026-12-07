# Asset-Format Specifications (5 Categories)

Use these geometry, typography, contrast, and layout specs during Stage 3 (Visual Storyboard).
If the supplied context directory contains a vendor template or existing HTML precedent, **follow the supplied template** over these defaults.

---

## Category 1 — Technical Infographics & Workflow Diagrams

**Use cases:** Product workflow visual aids, system architecture overviews, documentation figures, slide diagrams, and web explainers.

| Target | Recommended Canvas | Export |
|---|---|---|
| Web or docs (landscape) | `1600 × 900 px`, `1440 × 810 px` (16:9), or content-fitted height | Source HTML/generator + `.svg` + `@2x` `.png` |
| Slide embed (16:9) | `1920 × 1080 px` (or `1280 × 720 px` at `2×`) | `.svg` + `@2x` `.png` |
| Tall explainer or Letter infographic | `816 × 1056 px` (US Letter @ 96 DPI) or `1200 × 1600–2200 px` | Source HTML/generator + `.pdf` + `200–300 DPI` `.png` |

**Layout, visual storytelling, and overlay rules:**

- **Show, do not just tell:** Pair every major step or concept with a concrete visual — an authentic panel or screenshot, a data plot, a crisp inline SVG schematic, or a calibrated synthetic raster. Aim for **at least 50% visual area** relative to prose rather than a stack of text-only cards.
- **Choose layout structure from the content (propose in Stage 1, lock in Stage 3):**
  - *Two-column grid with short card-to-card arrows:* Works well for multi-step or multi-role workflows. Short directional arrows across gutters preserve card width better than long decorative meandering lines. When distinct roles or actors matter, color-code them with distinct soft tints and borders.
  - *Horizontal stage pipeline (landscape or slides):* Place visual thumbnails left-to-right above concise step labels, tucking optional branches cleanly beside their trigger node.
  - *Before / After or multi-panel comparison:* Put paired visuals side-by-side with synchronized callouts and a shared legend.
  - *Continuous vertical S-curve spine:* Use only for short, wide-margin explainers where a flowing path adds clarity without cramping panel widths.
- **Annotated imagery and map overlays (when applicable):**
  - Use **white-haloed leader lines** so pointers stay crisp over busy rasters or color maps (a thick `#FFFFFF` stroke under a thin dark stroke, ending in a white-haloed dot).
  - Place **color-bordered white label chips** directly on spatial maps when 2–5 key regions need identification, avoiding eye jumps to a separate legend below.
  - Put **dark-scrim scale bars** (`rgba(0,0,0,0.65–0.75)` rounded backing) in a consistent corner of every spatial panel.
  - Maintain **cross-panel visual continuity** by reusing exact category colors and a shared field of view across related steps.
- Use an explicit grid with consistent gutters (`20–32 px` vertical, `24–60 px` horizontal when carrying arrows) and safe outer margins (`40–56 px`).
- Build a clear type ladder: Title (`24–36 px`), subtitle (`13–18 px`), card titles (`14–18 px`), and body/annotations (`11–14 px`). Keep body text at or above `11 px` on print Letter and `12 px` on web at `1×`.
- Add a compact legend whenever color, stroke style (solid vs. dashed), or role badges carry meaning.

---

## Category 2 — Data & Scientific Figure Compositions

**Use cases:** Annotated compositions built from experimental imaging, simulations, spectroscopy, microscopy, or benchmark panels, plus web heroes, white-paper inserts, and technical explainers.

| Target | Recommended Canvas | Export |
|---|---|---|
| Web or white-paper figure | `1600–2400 px` wide (matched to panel grid aspect) | `.html` + `@2x` `.png` (300–400 DPI equiv.) + vector `.pdf` |
| Print white-paper insert | `170–180 mm` wide (full Letter or A4 column) | Vector `.pdf` (300–600 DPI embedded raster panels) |

**Composition rules:**

- **Respect native data and imaging panels:** Never stretch, distort, or crop off embedded scale bars, axes, or zoom boxes. Match light-theme panels to light canvases and dark-theme panels to dark canvases.
- **Labeling and legends:** Place panel letters (`A`, `B`, `C`, `D`) in consistent corners, use white-haloed leaders or color-matched chips, and write concise callouts.
- **Attribution and fidelity footer:** Reserve a dedicated footer band (`10–12 px` high-contrast ink) for dataset credits, licenses, and synthetic or prototype scope notes.
- **Data plots:** Export Matplotlib plots at `300–600 DPI` (PNG) or vector SVG with matching background, hidden top and right spines, colorblind-safe palettes, and units on every axis. For crisp print flyers where exact font matching matters, native inline SVG charts often integrate more cleanly than bitmaps.

---

## Category 3 — Marketing Flyers, Sell Sheets & Two-Sided Handouts

**Use cases:** Conference handouts, customer leave-behinds, and single- or two-page technical product sheets.

| Target | Trim Size | Bleed (for print shops) | Safe Margin |
|---|---|---|---|
| US Letter | `8.5 × 11 in` (`816 × 1056 px` @ 96 DPI) | `0.125 in` (`12 px` @ 96 DPI / `3 mm`) all sides | `0.5 in` (`48 px`) inside trim |
| A4 | `210 × 297 mm` (`794 × 1123 px` @ 96 DPI) | `3 mm` (`11.3 px` @ 96 DPI) all sides | `12–15 mm` inside trim |

**Layout archetypes (choose in Stage 1 based on content):**

- **Single-page sell sheet:** Branded header band, one focal visual, 2–3 structured takeaways, and a concrete CTA/contact footer with 25–35% breathing room.
- **Two-sided technical handout (front and back):** Pair an overview or workflow story on Page 1 with supporting proof, comparisons, specifications, or case examples on Page 2. Match header and footer chrome across both sides (`PAGE 1 OF 2`, `PAGE 2 OF 2`), adapting grid counts and proportions to the actual content rather than forcing a fixed card count.

**Typography and print-contrast rules:**

- Match any existing flyer precedent in the context directory. Use fixed-size `.sheet` containers with `overflow: hidden`, `page-break-after: always` (and `.sheet:last-child { page-break-after: auto; }`), and `print-color-adjust: exact`.
- **High-contrast ink on light print surfaces:** Use pure black (`#000000`) or the brand's high-contrast dark ink token for body copy, captions, axis ticks, and footers. Avoid muted gray text, which washes out under event-hall lighting and office printers.
- **Typography scale (96 DPI CSS px):** Set headline `24–32 px`, subhead `13–16 px`, card headers `13.5–16 px`, body copy `10.5–12 px` (never under `10 px`), and footnotes `8.5–10 px`. Keep line-height at `1.38–1.45` so descenders breathe.

---

## Category 4 — Social Media Graphics

**Use cases:** Single-image posts, multi-slide PDF document carousels, and profile or header banners (LinkedIn, X, Instagram, and similar platforms).

| Format | Common Dimensions | Safe Padding | Export |
|---|---|---|---|
| Landscape post (16:9 / link card) | `1600 × 900 px` or `1200 × 627 px` (`1200 × 675 px` on X) | `48–60 px` | `@2x` `.png` |
| Square post (1:1) | `1080 × 1080 px` (or `1200 × 1200 px`) | `64 px` | `@2x` `.png` |
| Portrait carousel (4:5, recommended for mobile) | `1080 × 1350 px` | `72–80 px` | Multi-page `.pdf` (1 slide/page) + optional per-slide `.png` |
| Square carousel (1:1) | `1080 × 1080 px` | `64–72 px` | Multi-page `.pdf` |
| Profile / company banner | LinkedIn company `1128 × 191 px`, personal `1584 × 396 px`, X header `1500 × 500 px` | Leave bottom-left clear for avatar overlap | `@2x` `.png` |

**Carousel rules:**

- **Slide 1:** Clear thesis hook and visual anchor readable on a mobile phone without zooming.
- **Middle slides:** One idea or one visual comparison per slide, a consistent progress indicator (`02 / 06`), and a subtle brand mark if branded.
- **Final slide:** Concrete takeaway, required attribution, and a low-friction next step.
- **Mobile type floor:** Keep body text at `24–28 px` minimum and headlines at `44–64 px` on `1080 × 1350 px` slides.

---

## Category 5 — Trade-Show & Large-Format Print Assets

**Use cases:** Retractable banner stands (for example `33.5 × 80 in`), tabletop stands, and 8–10 ft booth backdrops.

**Always read the vendor's print guidelines and product template first.**
Apply these defaults when preparing print-ready files:

| Property | Standard Rule |
|---|---|
| **Scale and DPI** | Build at 1:1 physical size (or vendor-specified scale like 1:2 at 2× DPI). Final raster resolution: **150 DPI** for vinyl or banner film (1–3 ft viewing) and **72–100 DPI** for fabric backdrops (10–20 ft viewing). Keep logos, icons, and text as vectors. |
| **Bleed and safe zones** | Follow the vendor template (often 0 bleed if specified, or `0.5–1 in` vinyl and `2–3 in` fabric). Keep critical text and logos at least **2 in** inside trim. On retractable stands, reserve the **bottom 4–6 in** as cassette roll-in space and place key messages in the **top two-thirds** (eye level, 4–6.5 ft). |
| **Viewing-distance typography** | Aim for 3-second aisle comprehension. Primary headline: **1.5–2+ in cap height (~150–220 pt)**. Subhead: **0.75–1.25 in (~75–120 pt)**. Body and callouts: **0.35–0.5 in (~36–50 pt)** minimum. Use high contrast because hall lighting washes out subtle grays. |
| **Fonts and overprints** | Convert all text to vector outlines (`inkscape --export-text-to-path`) because vendors reject live fonts. Embed all linked images and strip overprints. |
| **Print formats** | Follow the vendor spec (commonly vector `.eps`/`.ai`, flattened `.tiff`/`.psd`, or print-ready `.pdf`). Never deliver Office files. |
| **Color space** | RGB-to-CMYK conversion at a print shop can shift saturated teals, blues, and purples. Document this risk in your handoff notes (`HANDOFF.md`) and recommend a physical proof or PMS spot match when color fidelity matters. |
