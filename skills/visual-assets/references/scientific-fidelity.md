# Technical & Scientific Figure Fidelity, Terminology & Attribution Rules

Apply this checklist whenever an asset shows product workflows, software or system architecture, experimental data, simulations, or technical benchmarks (Categories 1–2 and technical Categories 3–5).

## 1. Terminology & Detail-Level Gate

Before writing labels, node titles, or captions for a technical or workflow visual:

1. **Identify the terminology source:** Read any glossary, brief, specification, or documentation provided by the user to establish canonical names before drafting copy.
2. **Enforce the Stage 1 detail level for the channel:**
   - **High-level or external collateral (flyers, handouts, social, executive overviews):** Keep the story conceptual — what the system does, what the user decides, and why the outcome matters. Use canonical user-facing nouns across every card, caption, and legend, and omit internal UI mechanics, implementation jargon, or screen-level controls unless a UI walkthrough was requested.
   - **Technical or product documentation diagrams:** Mirror the exact user-facing control names, states, transitions, component names, and action verbs from the authoritative specification.
3. **One term per concept:** Keep terminology strictly consistent across titles, nodes, chips, legends, and captions. Audit the draft so synonyms or outdated aliases from earlier notes do not mix with current canonical terms.
4. **Current scope only:** Depict only the requested version or design state unless the brief explicitly asks for a before/after comparison or roadmap. Omit declined alternatives or superseded drafts.

## 2. Lifecycle Status, Claims & Fidelity Gate

Never blur the line between shipped behavior, planned or in-development work, and illustrative or synthetic visuals:

- **Read scope and release-status notes** in the brief or context directory before drafting any claim, chart, or caption.
- **Distinguish three states explicitly:**
  1. **Shipped behavior:** Runs in released software or verified hardware under documented conditions.
  2. **In-development or planned capability:** Label clearly using the user's preferred convention (for example, a prominent `IN DEVELOPMENT` or `PLANNED` badge and an explicit footer note stating details may change). Avoid ambiguous tags like `Preview` alone when readers could mistake planned work for shipped capability.
  3. **Proof-of-concept, scripted, or synthetic illustration:** State explicitly what came from custom scripts, prototypes, or synthetic data (for example, *"Illustrative synthetic data."* in the footer).
- **Excluded or unapproved claims:** Omit any claim, metric, or capability the brief marks as excluded or unapproved — including any chart or branch illustrating it — rather than softening the wording.
- **Accurate attribution of agency:** Clearly distinguish automated system steps from manual human steps. Never imply manual refinement if a figure came from a single automated run, and never credit software for a manual step. When a source leaves ownership of a step ambiguous, flag it for the user to confirm.
- **Zero fabricated metrics or UI:** Never invent benchmark numbers, speed multipliers, dataset counts, or UI controls absent from the cited source. Attach runtime, accuracy, or sampling claims to their documented conditions.
- **Confidentiality reminder:** Even for shipped behavior, strip internal codenames, restricted implementation details, and disallowed terms before external release (see [brand-and-messaging.md](brand-and-messaging.md)).

## 3. Dataset & Figure Source Attribution Gate

Whenever an asset uses third-party, public, or collaborator data or imagery:

1. **Locate the attribution block** in the user's brief, context directory (`README.md`), or dataset metadata.
2. **Keep every required license element verbatim** (authors, year, repository or institution, DOI or URL, license identifier such as `CC BY 4.0`, and any processing credit):
   - Compact footer pattern: `Data: <Authors> (<Year>), <Source/Institution>, <DOI>, <License>. Processed and visualized by <Organization>.`
3. **Multi-dataset compositions:** Credit each dataset clearly (for example, `Top:` / `Bottom:` or `(A–B)` / `(C–D)`).
4. **Legibility:** Keep attribution text crisp, high-contrast, unclipped, and strictly inside safe print margins.

## 4. Raster-vs-Vector Boundary & Scientific Visual Integrity

- **Choose rasters for imaging, inline SVG for true vectors:**
  - **Do not draw cartoonish geometric SVG polygons** to mimic experimental imaging, microscopy, photography, or continuous spatial fields — flat vector blobs undermine technical credibility.
  - **Use authentic rasters or seeded synthetic rasters (`src/panels.py`)** when showing imaging or spatial data. If generating synthetic panels for illustration, use physically plausible textures and realistic noise/blur appropriate to the domain rather than flat geometric shapes, and label the imagery as synthetic.
  - **Reserve inline SVG** for true vector graphics: diagrams, architecture schematics, layer stacks carrying embedded rasters, graphs, charts, icons, and calibrated callout overlays.
- **Shared geometry and calibrated metadata sidecars (when generating sequential panels):**
  - When showing sequential processing stages on spatial or imaging data, derive related panels from **one shared seeded geometry** so the reader can track the same region across steps.
  - Store pixel dimensions, unit calibration, derived measurements, and callout anchor coordinates in a JSON sidecar (such as `assets/panels.json`) so scale bars, labels, and reported measurements stay mathematically consistent.
  - Compute interior callout anchor points programmatically (for example via Euclidean distance transform `distance_transform_edt` on region masks) rather than guessing SVG coordinates by eye.
- **Scale bars and zoom boxes:** Never crop, obscure, or distort scientific panels in a way that invalidates scale bars or inset zoom rectangles. Place scale bars on dark translucent scrims so they stay readable over bright or dark regions.
- **Discrete vs. continuous maps:** Keep discrete categorical or label maps crisp (avoid blurry upscaling or lossy JPEG compression). Use perceptually uniform or semantically clear colormaps and accurately label contrast stretches, axes, or diagnostic bands.
- **Honest comparisons and color sync:** Keep reference and processed views matched in field of view and scale, and explain any masked or uncolored regions. Match every HTML/SVG swatch, chip border, and legend pill to the exact hex color of the embedded panel.
