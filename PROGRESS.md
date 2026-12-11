# SZPMath v2 — progress

Updated at every commit. A session starts by reading `CLAUDE.md`, then this file.

## Now

- **Current milestone:** M3 — `pivot-gauss`, completely finished, as the template page (in progress).
- **Next action:** see the M3 checklist below; work top to bottom.
- **Waiting on the author:** nothing. The visual design was approved on 2026-12-11 after two rounds of changes (log at the bottom).

### M3 checklist

- [x] Core: trace model (`core/szpmath_core/trace/model.py`), schema, Gauss solver with `check` and `generate` (`solvers/algebre/pivot_gauss.py`). Committed.
- [x] Core tests: 58 passing (invariants, random systems cross-checked with SymPy, every pivot rule, practice checks, generator).
- [ ] **In progress (work saved in a WIP commit, 2026-12-11):** UI for the page. Done so far: protocol types for the new trace (`app/src/engine/protocol.ts`), `engine.check` / `engine.generate`, `template()` in `app/src/i18n/index.ts`, French strings (`app/locales/fr/algebre.json`), glossary entries (`app/content/fr/glossary/algebre.json`, loader `app/src/content/glossary.ts`), examples (`app/content/fr/examples/pivot-gauss.json`).
  Still to write, in this order:
  1. `app/src/trace/RichText.tsx`: renders a `TextRef` (placeholders `{{name}}` from params; `[[shown text|concept-id]]` as a `ConceptLink`; `count` param selects the `.one` form).
  2. `app/src/trace/Explanation.tsx`: intro, phases, top-level steps (numbered, with titles), blocks mapped to shared components; `system` blocks shown as `MatrixDisplay` or `SystemDisplay` according to the display setting; cells and values open the inspector.
  3. `app/src/trace/InspectorHost.tsx`: stack of views (value: its derivation and the step that produced it; concept: the glossary entry), back button, uses `components/Inspector`.
  4. `app/src/pages/algebre/pivot-gauss/index.tsx` and a page registry so `ModulePage` (in `shell/App.tsx`) renders built pages; set `ready: true` in the curriculum registry.
  5. Glossary page listing the entries; `scripts/lint-concepts.mjs`.
- [ ] Practice mode UI: checkpoints from `trace.questions`, decomposition into row operations through `engine.check("gauss.row_operation")` continuing from `nextState`, `Nouvel exercice` through `engine.generate`.
- [ ] Input history (IndexedDB), typed copy and paste, export PNG/PDF, statistics recording.
- [ ] End-to-end test of the page; "How to add a page" in CLAUDE.md; SPEC §6.3 updated (sentences are keys with typed parameters and concept links in the locale, not token lists).

## Milestones

| Milestone | Status | Notes |
|---|---|---|
| M0 Planning | done 2026-12-11 | Digests written, curriculum map and UI direction approved, SPEC.md and CLAUDE.md written |
| M1 Risk spike (hard stop if it fails) | done 2026-12-11 | All acceptance criteria met; see Measurements |
| M2 Shell and design system (planned stop for approval) | done 2026-12-11, design approved by the author | Tokens, 50 shared components, shell, gallery, lints, 18 web tests, desktop offline test |
| M3 `pivot-gauss` template | in progress | |
| M4 Algèbre A | not started | |
| M5 Algèbre B | not started | |
| M6 Analyse A | not started | |
| M7 Analyse B | not started | |
| M8 Statistique descriptive | not started | |
| M9 Probabilités | not started | |
| M10 Statistique inférentielle | not started | |
| M11 Finish | not started | |

## Pages (38)

Status: `—` not started, `core` solver done, `ui` page done, `done` contract and tests complete.

| Module | Page | Status |
|---|---|---|
| algebre | calcul-matriciel | — |
| algebre | pivot-gauss | — |
| algebre | determinant | — |
| algebre | inverse | — |
| algebre | cramer | — |
| algebre | sous-espaces | — |
| algebre | familles-vecteurs | — |
| algebre | applications-lineaires | — |
| algebre | diagonalisation | — |
| algebre | transformations | — |
| analyse | traceur | — |
| analyse | derivation | — |
| analyse | etude-fonction | — |
| analyse | convexite | — |
| analyse | limites | — |
| analyse | continuite | — |
| analyse | integrales | — |
| analyse | descente-gradient | — |
| analyse | plusieurs-variables | — |
| analyse | points-critiques | — |
| stat-descriptive | tableaux-graphiques | — |
| stat-descriptive | tendance-centrale | — |
| stat-descriptive | dispersion | — |
| stat-descriptive | forme | — |
| stat-descriptive | correlation-regression | — |
| probabilites | denombrement | — |
| probabilites | variable-discrete | — |
| probabilites | lois-discretes | — |
| probabilites | lois-continues | — |
| probabilites | khi2-student-fisher | — |
| probabilites | moyenne-echantillon | — |
| stat-inferentielle | estimation | — |
| stat-inferentielle | tests-conformite | — |
| stat-inferentielle | deux-echantillons | — |
| stat-inferentielle | normalite | — |
| stat-inferentielle | khi2-adequation | — |
| stat-inferentielle | khi2-independance | — |
| stat-inferentielle | anova | — |

## Measurements

Milestone 1, on the build machine (Windows 11), all with every external request refused:

| Target | Engine ready | of which runtime / archives / import | Warm 3×3 solve | Notes |
|---|---|---|---|---|
| Packaged Electron app | 3.5 s | 2.4 s / 0.1 s / 1.0 s | 5 ms | launch to ready 4.3 s; zero external requests attempted |
| Web build, Chromium | 3.9 s | 2.8 s / 0.1 s / 1.0 s | 7 ms | |
| Web build, WebKit | 4.0 s | 2.9 s / 0.1 s / 1.1 s | 20 ms | |

- Before precompiling to bytecode archives: 13.2 s (Chromium) and 14.3 s (WebKit), of which 8.5 s importing SymPy. Do not go back to unpacking wheels.
- Windows installer: 128 MB. Unpacked app: 334 MB. Web build: 24 MB.
- Limits from SPEC M1: ready ≤ 10 s (target 6), warm solve ≤ 500 ms. Both met with margin.
- CI (GitHub Actions) passed for M1 on windows-latest and macos-latest: the packaged Mac app starts the engine offline and the WebKit run is green.
- M2, packaged app with the full shell: engine ready 4.2 s, launch to ready 6.8 s.

## Environment (build machine, 2026-12-11)

Windows 11; Node 24.20, npm 12; uv 0.12; Python 3.14 (matches Pyodide 314, pinned in `core/.python-version`); WebView2 present; Visual Studio 18 installed. Not installed: Rust, GitHub CLI, pnpm. Remote: `origin` = github.com/theoszpn/SZPMath, branch `v2`.

## What M2 built (for whoever resumes)

- `app/src/design/tokens.css` is the only place with raw values; `[data-theme]` switches theme, `[data-module]` sets `--accent` and its derived tint and ink.
- Shared components in `app/src/components/` (controls, fields, surfaces, feedback, `math/` displays and inputs, `charts/`, `Inspector`, `InputActions`, `PracticeStepper`). Overlays share one stack (`overlay.ts`) so Escape closes the topmost.
- Shell in `app/src/shell/`: `App` (routes, shortcuts), `Sidebar` (search, favourites, recents, modules), `PillBar` (ReactBits Pill Nav with a "Plus" overflow), `PageScaffold` (`PageHeader`, `PageBody`, `BuildingPage`), `Home`, `Settings`.
- `app/src/curriculum/registry.ts` declares the 38 pages (`ready: false` until built) and the 15 later ones (hidden).
- The engine answers `preview` requests (`core/szpmath_core/parsing.py`): the safe parser for numbers, matrix entries and expressions.
- Vendored ReactBits components carry `// @ts-nocheck`; they take real colours through props or `--pn-*` variables (see `PillBar.tsx`, `PracticeStepper.tsx`, `useToken.ts`).

## Open problems

- `reference/exam_2025.pdf`, cited by the earlier spec, is lost. The four real tests recorded in the digests replace it.
- macOS packages can only be built and smoke-tested through GitHub Actions; nothing can be checked visually on a Mac from this machine.
- The ReactBits licence (MIT + Commons Clause) allows use inside an application but forbids redistributing the components themselves; the author chose to use them with their notice kept next to the copied files.

## Deviations and decisions log

- 2026-12-11 (M2 review, second round): module cards grow by a couple of pixels on hover again; the matrix size is set from one small button opening a grid to click plus fields to type (the author chose this over always-visible steppers).
- 2026-12-11 (M2 review, author's requests, all applied): Arial everywhere (serif titles and Inter dropped); home shows the static logo and name, no typed greeting; no label on the Reprendre card and a neutral button; no glow on module cards; Menu is an ordinary sidebar item with a blue house icon; pills only outline on hover and glide on click; pointer cursor on every clickable element; value highlights without underline and a little taller; result boxes without side border; darker augmented bar; variation-table arrows long, thin, in the text colour; matrix and vector inputs between parentheses with flat cells; data table input as a ruled table; charts with two solid axes, a grid setting and a hover readout; main buttons use a muted accent; ReactBits Stepper replaced by our own `PracticeStepper`. ReactBits list is now Pill Nav, Text Type, Fade Content, Count Up.
- 2026-12-11 (M2): titles use a serif face (Source Serif 4) and module hues were darkened in the light theme for contrast: both to be confirmed by the author at the gallery stop.
- 2026-12-11 (M2): `exactOptionalPropertyTypes` dropped from the TypeScript config (too strict for third-party prop types); settings live in localStorage, history and results will use IndexedDB (M3).
- 2026-12-11 (M2): the 3D canvas and the contour chart are deferred to the pages that need them (M5, M7).
- 2026-12-11 (M2): search keywords live in `app/locales/fr/search.json`, not in the registry, to keep French text out of code.
- 2026-12-11 (M1): Pyodide's current release is 314.0.8 on Python 3.14, so the core targets 3.14 (the spec first said 3.13). TypeScript 7, Vite 8, React 19, Electron 45.
- 2026-12-11 (M1): Python code ships as precompiled bytecode archives loaded with zipimport (SPEC §4).
- 2026-12-11 (M1): a CI workflow was added early (`.github/workflows/ci.yml`) to get a macOS signal on the riskiest piece; M11 extends it to build installers.
- 2026-12-11: stack decided in SPEC §4 (Electron instead of Tauri, TypeScript, no SciPy). See SPEC §17 for all departures from the earlier spec.
