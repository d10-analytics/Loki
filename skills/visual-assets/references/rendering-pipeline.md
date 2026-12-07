# Code-First Rendering & Export Pipeline

Build deterministic, scriptable visual assets from HTML, CSS, inline SVG, and Python generators (plus Python raster synthesis or Matplotlib for data and scientific panels).
Never rely on manual GUI editing or low-resolution browser screenshots.

## 1. Cross-Platform Environment Check (Run Once Per Session)

Check available CLI tools, Chromium binaries, and optional Python packages before starting a build:

```bash
for cmd in inkscape pdftoppm pdfinfo pdffonts gs magick convert node npx python3 \
           google-chrome chromium chromium-browser; do
  printf "%-16s: %s\n" "$cmd" "$(command -v "$cmd" 2>/dev/null || echo MISSING)"
done
# Check Playwright Chromium cache on Linux and macOS
ls -d "$HOME"/.cache/ms-playwright/chromium*/chrome-linux*/chrome \
      "$HOME"/Library/Caches/ms-playwright/chromium*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium \
      2>/dev/null || true
# Check optional Python packages for synthetic panels, plots, and static font instantiation
python3 -c '
for mod in ("fontTools", "numpy", "scipy", "PIL", "matplotlib", "playwright", "weasyprint"):
    try:
        __import__(mod)
        print(f"{mod:12s}: OK")
    except ImportError:
        print(f"{mod:12s}: MISSING")
'
```

Select the best available renderer for the target asset category:

| Need | Primary Renderer | Fallback |
|---|---|---|
| Single- or multi-page flyer or handout PDF (trim or bleed) | Direct headless Chromium `--print-to-pdf` or Playwright `page.pdf()` | WeasyPrint (when a print shop requires native PDF TrimBox/BleedBox crop marks) |
| Pixel-exact PNG (`@2x`/`@3x`) for web, diagrams, social | Playwright (Node or Python) with headless Chromium | Direct Chromium binary (`--headless --screenshot`) |
| Multi-slide PDF carousel | Playwright `page.pdf()` or direct Chromium `--print-to-pdf` | WeasyPrint |
| Outlined vector EPS or exact-DPI TIFF for trade-show print | Inkscape CLI (`--export-text-to-path`) from SVG/PDF | Ghostscript (`gs`) for PDF-to-TIFF or CMYK conversion |
| Synthetic scientific or spatial imaging panels + calibrated callouts | Seeded Python generator (`src/panels.py` → PNGs + `assets/panels.json`) | Embed authentic high-DPI panels from the context directory |
| Data plots (charts, spectra, histograms, box plots) | Inline SVG in HTML / `src/build.py` (exact font match) or Matplotlib (`400–600 DPI` PNG/SVG) | Embed pre-generated panels from the context directory |

> **Subprocess note:** If you invoke Python through `conda run -n <env> python3 ...`, pass saved `.py` files rather than stdin heredocs because `conda run` does not reliably forward stdin.

---

## 2. Project Patterns (Standalone vs. Decoupled Build)

Match the folder layout to deliverable complexity:

- **Simple one-off diagrams or web/social graphics:** A single self-contained `<name>.html` (with inline SVG) plus a render command is enough. No extra scaffold is needed.
- **Multi-panel workflows, two-sided handouts, or calibrated scientific compositions:** Separate data/raster synthesis from layout generation:

```text
<asset_folder>/
  src/
    panels.py           # (optional) seeded raster panels + assets/panels.json geometry sidecar
    make_fonts.py       # (when variable fonts exist) static TrueType weights -> assets/fonts/
    build.py            # takes optional --context-dir; writes HTML, renders PDF/PNG, rasterizes QA previews
  assets/
    panels.json         # pixel dimensions, unit calibration, measurements, callout anchor coordinates
    *.png               # generated or copied raster panels
    fonts/              # instantiated static .ttf weights
  <name>.html           # generated (never hand-edit; edit src/build.py instead)
  <name>.pdf            # deliverable
  <name>_preview-*.png  # rasterized QA previews
  HANDOFF.md            # (optional) rebuild commands, decisions, constraints, preflight output, open items
```

- **Decouple `panels.py` from `build.py`:** Build `panels.py` and `assets/panels.json` first as a layout-independent asset layer. You can then iterate layout drafts across multiple spatial structures without regenerating rasters.
- **Keep builds portable:** When reading external brand or source files, accept `--context-dir` (or `--brand-dir`) as a CLI argument in `build.py` rather than hardcoding user home paths. Inline official SVG logos into generated HTML and load static fonts from relative `assets/fonts/` paths so HTML renders cleanly on any machine.
- **Why `panels.json` matters:** When `panels.py` writes pixel-to-unit calibration, derived measurements, and programmatically computed interior anchors (for example via `distance_transform_edt`) to `assets/panels.json`, `build.py` places scale bars, leaders, chips, and dimension arrows with mathematical consistency. Remove unused keys from `panels.py` when a layout stops reading them.

---

## 3. Eliminating `Type 3` Fonts & Fallback Surprises in Chromium PDFs

Two distinct conditions cause Chromium's Skia PDF backend to emit fragmented **`Type 3`** glyphs (which clip descenders and break text selection):

1. **Variable fonts (`fvar` table):** Many modern system and brand `.ttf` files ship as variable fonts (such as `Font[wght].ttf`).
2. **Faux-bold or faux-italic synthesis on static single-weight fonts:** HTML headings (`h1`–`h6`) default to `font-weight: 700`. When a headline font only ships weight `400`, Chromium synthesizes bold and emits `Type 3`.

**Fix 1 — Instantiate static TrueType weights with distinct PostScript names:**
Run a generic instancer against any variable font in your brand or system font folder.
Update `name` table IDs `1`, `2`, `4`, and `6` so distinct weights do not collide under one `*-Regular` PostScript name in print-shop RIPs:

```python
# src/make_fonts.py <src_ttf> <out_dir> <family_stem> <weight:tag>...
# Example: python3 src/make_fonts.py /path/to/BrandSans[wght].ttf assets/fonts BrandSans 400:Regular 500:Medium 700:Bold
import sys
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

src_ttf, out_dir, stem = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
out_dir.mkdir(parents=True, exist_ok=True)

for spec in sys.argv[4:]:
    weight_s, sub = spec.split(":", 1)
    font = TTFont(src_ttf)
    if "fvar" not in font:
        raise SystemExit(f"{src_ttf} is already static (no fvar table)")
    axes = {a.axisTag: (int(weight_s) if a.axisTag == "wght" else a.defaultValue) for a in font["fvar"].axes}
    inst = instantiateVariableFont(font, axes)
    nt = inst["name"]
    for plat, enc, lang in ((3, 1, 0x409), (1, 0, 0)):
        nt.setName(f"{stem} {sub}", 1, plat, enc, lang)
        nt.setName(sub, 2, plat, enc, lang)
        nt.setName(f"{stem} {sub}", 4, plat, enc, lang)
        nt.setName(f"{stem}-{sub}", 6, plat, enc, lang)
    inst.save(out_dir / f"{stem}-{sub}.ttf")
```

Load the static files via relative `@font-face` rules:

```css
@font-face { font-family: 'BrandSans'; font-weight: 400; src: url('assets/fonts/BrandSans-Regular.ttf') format('truetype'); }
@font-face { font-family: 'BrandSans'; font-weight: 500; src: url('assets/fonts/BrandSans-Medium.ttf') format('truetype'); }
@font-face { font-family: 'BrandSans'; font-weight: 700; src: url('assets/fonts/BrandSans-Bold.ttf') format('truetype'); }
```

**Fix 2 — Prevent faux-bold / faux-italic synthesis on static single-weight headline fonts:**

```css
h1, h2, h3, h4 { font-family: 'BrandDisplay', sans-serif; font-weight: 400; font-style: normal; font-synthesis: none; }
```

**Fix 3 — Avoid dingbat font fallbacks and check `pdffonts`:**
Use inline SVG icons instead of Unicode dingbats (`✉`, `→`, `✓`).
Run `pdffonts output.pdf` after the **final** render and expect only `CID TrueType` (or Type 1/CFF) with **zero `Type 3` rows**.
Inspect any fallback family (such as `DejaVu*` or `Liberation*` triggered by `≥`, `µ`, `α`, or `β`) to check glyph quality.

---

## 4. Unique SVG `<defs>` IDs Across Multi-SVG HTML Documents

Never inject identical `<defs>` IDs (such as `id="arrow"`, `id="grad"`) into multiple inline `<svg>` elements inside one HTML page.
Chromium may tolerate duplicate IDs today, but duplicate DOM IDs are invalid and break markers, gradients, and clip paths in WeasyPrint, Inkscape, and other engines.
Either emit shared `<defs>` once inside a single hidden `<svg width="0" height="0" style="position:absolute">` or namespace every ID per SVG (for example `id="accentGrad-p2"`).

---

## 5. HTML/CSS + SVG → PDF / PNG via Headless Chromium & Playwright

### A. Direct Headless Chromium `--print-to-pdf` (Fast, Zero-Node Default)

Resolve Chromium from `PATH` or the Playwright cache (Linux or macOS):

```bash
CHROME=$(command -v google-chrome || command -v chromium || command -v chromium-browser || \
  ls -d "$HOME"/.cache/ms-playwright/chromium-*/chrome-linux*/chrome \
        "$HOME"/Library/Caches/ms-playwright/chromium-*/chrome-mac*/Chromium.app/Contents/MacOS/Chromium \
        2>/dev/null | tail -n 1)
OUT_PDF=$(python3 -c 'import pathlib, sys; print(pathlib.Path(sys.argv[1]).resolve())' output.pdf)
IN_URL=$(python3 -c 'import pathlib, sys; print(pathlib.Path(sys.argv[1]).resolve().as_uri())' input.html)
"$CHROME" \
  --headless --no-sandbox --disable-gpu \
  --no-pdf-header-footer \
  --allow-file-access-from-files \
  --virtual-time-budget=4000 \
  --print-to-pdf="$OUT_PDF" \
  "$IN_URL"
```

All four print flags matter:
- `--no-sandbox` prevents Linux sandbox startup failures.
- `--no-pdf-header-footer` removes default browser URL and page-number margins.
- `--allow-file-access-from-files` permits local `@font-face` fonts and raster assets.
- `--virtual-time-budget=4000` lets fonts and embedded images settle before printing.

### B. Single-Engine Chromium Print Bleed (`bleed_px`)

Parameterize `bleed_px` in Category 3 `build.py` templates from day 1 (`0` for trim, `12` for `0.125 in` bleed at `96 DPI`) so multi-page layouts never lose bleed parity:

```css
@page { size: /* W + 2*B */ 840px /* H + 2*B */ 1080px; margin: 0; }
.sheet {
  position: relative;
  width: 840px; height: 1080px;
  overflow: hidden;
  page-break-after: always; break-after: page;
  print-color-adjust: exact; -webkit-print-color-adjust: exact;
}
.sheet:last-child { page-break-after: auto; break-after: auto; }
/* Keep overflow visible on .page so full-bleed bands can extend into .sheet's bleed area */
.page { position: absolute; left: 12px; top: 12px; width: 816px; height: 1056px; }
.band { position: absolute; left: -12px; top: -12px; width: calc(816px + 24px); height: calc(116px + 12px); }
```

### C. Playwright Script (Preferred for `@2x`/`@3x` Cropped PNGs & Web/Social Assets)

```javascript
// render.mjs: node render.mjs <input.html> <output.png|pdf> <width> <height> [scale]
import { chromium } from 'playwright';
import path from 'node:path';

const [inputHtml, outputFile, w = '1600', h = '900', scale = '2'] = process.argv.slice(2);
const width = Number(w), height = Number(h), deviceScaleFactor = Number(scale);

const browser = await chromium.launch();
const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor });
const page = await context.newPage();

await page.goto(`file://${path.resolve(inputHtml)}`, { waitUntil: 'networkidle' });
await page.evaluate(() => document.fonts.ready);

if (outputFile.endsWith('.pdf')) {
  await page.pdf({
    path: outputFile,
    width: `${width}px`,
    height: `${height}px`,
    printBackground: true,
    preferCSSPageSize: true,
    margin: { top: 0, right: 0, bottom: 0, left: 0 },
  });
} else {
  const target = (await page.$('.canvas, .sheet, .page, .slide')) ?? page;
  await target.screenshot({ path: outputFile, type: 'png' });
}

await browser.close();
```

Direct Chromium screenshot fallback (when Playwright is unavailable):

```bash
IN_URL=$(python3 -c 'import pathlib, sys; print(pathlib.Path(sys.argv[1]).resolve().as_uri())' input.html)
"$CHROME" --headless --disable-gpu --no-sandbox \
  --allow-file-access-from-files --virtual-time-budget=4000 \
  --window-size=1600,900 --force-device-scale-factor=2 \
  --screenshot=output.png "$IN_URL"
```

For multi-page PDFs (two-sided handouts or carousels), define exact `@page` size and one `.sheet` or `.slide` per page, with `:last-child { page-break-after: auto; break-after: auto; }` to prevent a blank trailing page.

---

## 6. WeasyPrint (When a Print Shop Requires Native Crop Marks)

Use WeasyPrint only when a print shop strictly requires native PDF TrimBox/BleedBox metadata and CSS `marks: crop`:

```css
@page { size: 8.5in 11in; bleed: 0.125in; marks: crop; margin: 0; }
```

```bash
weasyprint flyer.html flyer_print.pdf
```

WeasyPrint does not run JavaScript and supports a subset of modern CSS.
Always inspect visual parity when switching a Chromium template to WeasyPrint.

---

## 7. Large-Format Trade-Show Print Post-Processing (Inkscape CLI & Ghostscript)

When a print vendor requires **outlined fonts** and **EPS** or **exact-DPI TIFF** (no live fonts, no overprints):

```bash
# 1. Convert PDF/SVG to EPS with all text converted to vector paths
inkscape banner.pdf --pdf-poppler --export-text-to-path --export-filename=banner_outlined.eps

# 2. Or export flattened raster TIFF at vendor-specified final-size DPI
#    (150 DPI for vinyl/displayfilm; 72-100 DPI for dye-sublimation fabric)
inkscape banner.pdf --pdf-poppler --export-dpi=150 --export-filename=banner_150dpi.png
IM=$(command -v magick || command -v convert)
"$IM" banner_150dpi.png -compress lzw banner_150dpi.tiff

# 3. Inspect PDF page dimensions and font embedding
pdfinfo banner.pdf
pdffonts banner.pdf
```

If a vendor requires CMYK output, convert via Ghostscript (`-sColorConversionStrategy=CMYK`) or document the RGB-to-CMYK shift risk and physical proof recommendation in `HANDOFF.md`.

---

## 8. Scientific & Data Panels (Python/Matplotlib)

When rendering Matplotlib plots to embed into an HTML/SVG composition:

- Use Matplotlib's object-oriented API (`fig, ax = plt.subplots(figsize=(w_in, h_in), constrained_layout=True)`).
- Export at `400–600 DPI` PNG, or SVG with `svg.fonttype = 'path'` (or a matching installed font).
- Hide top and right spines (`ax.spines[['top', 'right']].set_visible(False)`) and label every axis with units. Use colorblind-safe palettes matching the supplied spec, and add redundant encodings (color plus line style or marker) where helpful.
- Export with `facecolor='none'` or the exact host panel hex so no white box appears on tinted or dark canvases.

---

## 9. Rasterizing & Preflighting PDFs for Stage 6 QA

Run these commands before every Stage 6 inspection pass for PDF deliverables:

```bash
# Delete stale previews so page-count changes leave no old PNGs behind
rm -f output_preview.png output_preview-*.png

# Rasterize every page at 200 DPI (or 300 DPI for fine print inspection)
pdftoppm -png -r 200 output.pdf output_preview

# Preflight dimensions, page count, file size, and embedded fonts
ls -lh output.pdf
pdfinfo output.pdf
pdffonts output.pdf
```

Inspect every generated `output_preview-*.png` with the image reader before finishing.
If an email or web PDF exceeds ~3–5 MB, check embedded raster sizes.
Size synthetic rasters to ~300 DPI at actual print width rather than oversized bitmaps.
Optimize lossless PNGs, and never apply lossy JPEG compression to discrete label maps, heatmaps, or crisp line art.
