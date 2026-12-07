# Mandatory Visual QA Rubric

Visually inspect every rendered PNG before handoff. For PDF or EPS deliverables, rasterize every page (`pdftoppm -png -r 200` or `-r 300`, or `inkscape`) and inspect every preview PNG alongside `pdfinfo` and `pdffonts`.
Code inspection alone misses browser font metrics, `Type 3` PDF glyph clipping, fallback fonts, SVG text widths, and aspect-ratio errors.

## 1. Visual Storytelling & Glanceability ("Wordless Test")

- [ ] **Show, do not just tell:** Ignore body prose and inspect the visuals alone. Do embedded panels, schematics, charts, and connectors convey the progression at a glance?
- [ ] **No text-card wall:** For infographics, flyers, and carousels, each major beat has a concrete visual anchor matching the approved Stage 3 storyboard.
- [ ] **Cross-panel continuity:** Shared color coding, role styling, and recurring visual elements stay consistent across cards and pages.
- [ ] **Visual-to-text balance:** Prose stays concise and subordinate to the visual hierarchy.

## 2. Layout, Geometry & Overlay Checks

- [ ] **Zero text clipping or overflow:** No text cut off by container edges, descender clipping, SVG `viewBox` bounds, or `overflow: hidden` boxes.
- [ ] **Zero overlap and clean chip clearance:** No text colliding with borders, arrows, legends, scale bars, badges, or data points. Check heuristic-width SVG label chips for balanced horizontal padding (especially on narrow letters or Unicode superscripts) and clear spacing from adjacent dots or lines.
- [ ] **Overlay legibility (when annotating imagery or maps):** Leader lines have white halos over busy or dark regions. Scale bars sit on dark scrims and match calibrated geometry (`panels.json` or native metadata).
- [ ] **Alignment and spacing:** Columns, cards, baselines, arrows, and margins align cleanly with balanced breathing room.
- [ ] **Aspect ratio and framing:** Embedded panels keep native proportions (`object-fit: contain` unless full-bleed crop is intentional and safe) with scale bars, axes, and zoom boxes intact.
- [ ] **Unique SVG `<defs>` IDs:** No duplicate gradient, marker, or clip-path IDs across multiple inline `<svg>` elements in one HTML document.

## 3. Typography, Font Embedding & Contrast Checks

- [ ] **Final-run PDF font preflight (`pdffonts`, for PDF deliverables):** Run `pdffonts` after the **last** edit. Check for **zero `Type 3` fonts** (from variable `fvar` fonts or faux-bold/italic synthesis on single-weight headline fonts). Check that instantiated static weights carry distinct PostScript names where print-shop RIPs matter.
- [ ] **Fallback glyphs checked:** Inspect any fallback family in `pdffonts` (such as `DejaVu*` or `Liberation*` from `≥`, `µ`, `α`, `β`) for clean glyph rendering. Replace Unicode dingbats (`✉`, `→`) with inline SVG icons if fallback rendering looks jarring.
- [ ] **Target fonts loaded:** Visually check that chosen headline, body, and monospace fonts rendered rather than silently falling back to unintended system fonts.
- [ ] **Hierarchy and legibility:** Headlines, subheads, body text, and footnotes form a clear ladder. Check readability at target scale (phone for carousels, arm's length for flyers, 10–20 ft for trade-show banners).
- [ ] **Print contrast (no washed-out grays):** On light print surfaces, check that body, caption, axis, and footer ink uses `#000000` or the brand's high-contrast dark text token. Avoid muted gray, and use white backing chips or dark scrims over dark imagery.

## 4. Brand, Messaging, Portability & Fidelity Checks

- [ ] **Brand tokens and logo (when branded):** Colors match the supplied spec. Official SVG logo uses the right light/dark variant with clean clear space.
- [ ] **Portable build and HTML:** When using a context directory, `build.py` accepts `--context-dir` with zero hardcoded user home paths, and generated HTML inlines the SVG logo (with relative `assets/fonts/`).
- [ ] **Confidentiality and restricted terms:** Zero internal codenames, restricted implementation details, internal paths, or disallowed terms from the user's brief in visible text, legends, or captions.
- [ ] **Claims and CTAs:** Zero excluded claims or outdated offers. Flag any placeholder CTA for user sign-off.
- [ ] **Terminology, detail level, and lifecycle:** Canonical domain terms are consistent, detail level matches channel, and planned/in-development or synthetic disclosures appear wherever needed.
- [ ] **Attribution:** Every required third-party dataset or imagery credit (authors, year, DOI/URL, license, processing credit) is present, accurate, and readable.

## 5. Print & Export Preflight (Categories 3–5)

- [ ] **Exact dimensions and page count:** Check dimensions and page count via `pdfinfo` (PDF) or pixel size (PNG/TIFF). Remove stale preview PNGs and check for zero trailing blank pages.
- [ ] **PDF file-size budget:** Check `ls -lh` / `pdfinfo` on email and web PDFs (flag files above ~3–5 MB). Size embedded rasters to ~300 DPI at actual print width and optimize PNGs without lossy JPEG compression on discrete label maps or crisp diagrams.
- [ ] **Bleed and safe zones:** Full-bleed bands extend cleanly through bleed while critical text, logos, and attributions stay strictly inside safe margins. On retractable stands, keep key content above the bottom 4–6 in cassette zone.
- [ ] **Large-format print compliance (Category 5):** Outline text via `--export-text-to-path` and embed or flatten images at target DPI (150 DPI vinyl, 72–100 DPI fabric). Remove overprints and record the RGB-to-CMYK proof caveat in your handoff notes (`HANDOFF.md`).

## 6. Fix-and-Reinspect Loop & Handoff

If **any** check fails:

1. List every visual or preflight defect found in the rendered PNG, `pdfinfo`, or `pdffonts` output.
2. Patch the source generator (`src/build.py`, `src/panels.py`, `src/make_fonts.py`) or HTML/CSS/SVG.
3. Clean stale preview files, re-render the deliverable and QA PNGs, and re-run `pdfinfo` and `pdffonts` (for PDFs).
4. Re-inspect every modified page until all applicable checks pass.
5. For kept or multi-round deliverable folders, write or update `HANDOFF.md` with rebuild commands, settled decisions, active constraints, **final-run** `pdffonts` and `pdfinfo` results (when applicable), and any open user decisions.
