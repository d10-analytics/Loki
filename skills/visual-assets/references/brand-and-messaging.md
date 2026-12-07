# Brand, Context Directory & Messaging Guardrails

This skill never hardcodes brand palettes, logos, or machine-specific document paths.
Read brand identity and messaging inputs at runtime from a **user-supplied context directory** when available, or use clean user-approved defaults for unbranded assets.

## 1. Optional Context Directory Structure

When the user supplies a context directory, inspect it before drafting.
Read `README.md` or the brief first, then locate the relevant inputs:

| Input Group | Typical Contents | Used For |
|---|---|---|
| **Brief / README** | `README.md` or brief stating the goal, audience, channel, asset inventory, attribution text, compliance/claim rules, and fidelity notes | All categories |
| **Brand identity** | Hex color spec (light/dark UI and print), official SVG logo variants (light, dark, transparent), and local font files (`.ttf`, `.otf`, `.woff2`) | Branded deliverables |
| **Messaging and voice** | Writing style guide, audience playbook, key messages, approved vs. restricted terminology, active offers/CTAs, and canonical terms | Deliverables with copy |
| **Visual precedents** | Existing HTML/CSS flyers, SVG diagrams, slide decks, or design-system files to match visual continuity | Categories 1, 3, 4 |
| **Source content** | Product or architecture notes, data figures, imagery, raw data, screenshots, or print vendor templates | Category-specific |

**When to stop and ask:**
- If no context directory is supplied, ask whether the user wants to point to an existing brand/project folder or proceed with clean neutral defaults.
- Stop and ask before building whenever an input essential to the requested output is missing (for example, an official logo SVG or color spec for branded collateral, a print vendor template for large-format print, or license/attribution metadata for third-party data).

## 2. Loading Brand Tokens, Fonts & Logos Portably

- **Pass the context path as a CLI argument:** Never hardcode a user home directory inside `src/build.py` or generated HTML. Pass `--context-dir` (or `--brand-dir`) at build time so scripts run across machines.
- **Color tokens:** Read hex values directly from the supplied color spec and map them into CSS `:root` properties or Python constants. Avoid inventing off-brand accents. When data figures supply a specific palette, preserve those exact hex values for data encodings and use brand tokens for chrome, headers, and callouts.
- **Fonts and both Chromium `Type 3` traps:** Load local fonts via `@font-face` using relative paths (such as `assets/fonts/...`) or URL-encoded local `file://` URLs so renderers work offline:
  ```css
  @font-face {
    font-family: 'BrandDisplay';
    src: url('assets/fonts/Display-Regular.ttf') format('truetype');
    font-weight: 400;
    font-style: normal;
  }
  ```
  - **Trap 1 — Variable fonts (`fvar`):** Many system and brand `.ttf` files are variable fonts (for example `Font[wght].ttf`). Headless Chromium embeds variable fonts into PDFs as fragmented `Type 3` glyphs that often clip descenders. Instantiate static TrueType weights with `fontTools` (see [rendering-pipeline.md](rendering-pipeline.md)) before building PDFs.
  - **Trap 2 — Faux-bold or faux-italic synthesis on static single-weight fonts:** HTML headings (`h1`–`h6`) default to `font-weight: 700`. If a display font only ships weight `400`, Chromium synthesizes faux bold and embeds it as `Type 3`. Always set explicit `font-weight: 400` and `font-style: normal` on headings that use a single-weight display face, or set `font-synthesis: none`.
  - **Fallback glyphs and dingbats:** Specify a clean fallback stack (for example `'BrandSans', system-ui, sans-serif`). Prefer crisp inline SVG icons over Unicode dingbats (`✉`, `→`, `✓`) to avoid unpredictable system fallback fonts. Inspect `pdffonts` in Stage 6 for any fallback family triggered by math or Greek symbols (`≥`, `µ`, `α`, `β`).
- **Logos:** Pick the SVG logo variant that matches the canvas background (light or transparent lockup on dark headers, dark lockup on light headers). Follow any supplied logo guidelines for clear space and tagline rules. **Inline the official SVG** in generated HTML (or embed it cleanly at build time) so moving the deliverable folder never breaks logo links. Never redraw or approximate a logo by hand.

## 3. Voice, Tone & Audience Framing

Follow any writing style guide, brand voice doc, or audience playbook in the user's context directory or brief.
When no style guide is supplied, apply these flexible defaults:

- **Confirm audience and register in Stage 1:** Match vocabulary and framing to who will read the asset (for example, engineers, researchers, executives, customers, or a general audience).
- **Concrete, verifiable copy:** Prefer specific, accurate descriptions of capabilities and outcomes over vague hype, superlatives, or unsubstantiated performance claims.
- **Scannable microcopy:** Keep headlines, labels, captions, and callouts concise and visually structured so the reader can absorb the core message at a glance.
- **Offers and CTAs:** Use only active offers, pricing, URLs, and calls to action supplied by the user. Never invent commercial offers; if you draft a placeholder CTA, clearly flag it for user sign-off.

## 4. External Release, Confidentiality & Terminology Scrub

Source folders often hold internal specs, benchmark notes, collaborator memos, or historical drafts.
When creating external or public-facing assets from internal sources:

- **Respect explicit constraints:** Honor every confidentiality rule, NDA boundary, compliance/claim restriction, and banned-term list in the user's brief or context directory.
- **Keep internal implementation details out of external copy:** Strip internal project codenames, unreleased architectural or proprietary implementation details, internal file or module paths, and developer-only jargon — unless the asset's explicit purpose is internal engineering documentation or a public technical deep-dive approved by the user.
- **Remove excluded claims cleanly:** When a brief flags a claim, metric, or message as excluded or unapproved, remove both the wording and any chart or branch illustrating it rather than softening the phrasing.
- **Focus on user-facing outcomes:** Frame external product copy around what the system does for the reader and why the result is reliable, using the exact approved terminology from the user's brief.
- **Audit quoted text from older notes:** Do not copy legacy lines verbatim from internal drafts if they conflict with current terminology, release status, or confidentiality rules.
