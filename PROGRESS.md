# SZPMath v2 — progress

Updated at every commit. A session starts by reading `CLAUDE.md`, then this file.

## Now

**Order changed by the author on 2026-12-11:** the year-2 modules come before the rest of year 1, because the class has exams on them. Optimisation first, then Modèles d'apprentissage, then M6 to M10. Token budget is tight: follow the "Sessions and tokens" rules in `CLAUDE.md`.

- **Current milestone:** MO is **done** (2026-12-12): the six Optimisation pages are complete.
- **Next:** MA — Modèles d'apprentissage (year 2). It starts with its own short design session (strongest model): conventions, page specifications, shared layer and one model page, as MO session A did. The page batch then runs on a cheaper model.
- **Later, in this order:** M6 to M10 (year 1), M11. Backlog after the exams: restyle `transformations` (dark canvas in both themes, faint original grid under a bright transformed grid, one fixed colour per basis vector shared with the matrix columns, the unit square filled with its area written inside, autoplay when the matrix changes; then dragging the basis vectors; a real 3D engine only if the restyled 3D still disappoints).
- **Waiting on the author:** nothing.

## Milestones

| Milestone | Status | Notes |
|---|---|---|
| M0 Planning | done 2026-12-11 | Digests written, curriculum map and UI direction approved, SPEC.md and CLAUDE.md written |
| M1 Risk spike (hard stop if it fails) | done 2026-12-11 | All acceptance criteria met; see Measurements |
| M2 Shell and design system (planned stop for approval) | done 2026-12-11, design approved by the author | Tokens, 50 shared components, shell, gallery, lints, 18 web tests, desktop offline test |
| M3 `pivot-gauss` template | done 2026-12-11 | Page complete with practice, inspector, glossary, formula sheet, history, export; 58 core tests, 10 unit tests, 12 web tests per browser, packaged-app test with export |
| M4 Algèbre A | done 2026-12-11 | Four pages; shared matrix layer, determinant method, `SolverPage`; 195 core tests, 20 new web tests per browser |
| M5 Algèbre B | done 2026-12-11 | Five pages (one visual, with the 2D/3D scene); Gauss reuse; 405 core tests, about 45 new web tests per browser |
| MO Optimisation (year 2) | done 2026-12-12 | Six pages; shared layer for relations, tables, plane drawings and derivatives; 601 core tests; 256 web runs (both browsers) |
| MA Modèles d'apprentissage (year 2) | next | |
| M6 Analyse A | not started | after the year-2 modules |
| M7 Analyse B | not started | |
| M8 Statistique descriptive | not started | |
| M9 Probabilités | not started | |
| M10 Statistique inférentielle | not started | |
| M11 Finish | not started | |

## Pages (44)

Status: `—` not started, `core` solver done, `ui` page done, `done` contract and tests complete.

| Module | Page | Status |
|---|---|---|
| algebre | calcul-matriciel | done |
| algebre | pivot-gauss | done |
| algebre | determinant | done |
| algebre | inverse | done |
| algebre | cramer | done |
| algebre | sous-espaces | done |
| algebre | familles-vecteurs | done |
| algebre | applications-lineaires | done |
| algebre | diagonalisation | done |
| algebre | transformations | done |
| optimisation | modelisation | done |
| optimisation | programmation-lineaire | done |
| optimisation | prix-fictifs | done |
| optimisation | sans-contrainte | done |
| optimisation | descente-gradient-2d | done |
| optimisation | lagrange | done |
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
- M3, packaged app: engine ready 3.4 s, launch to ready 5.6 s; a 3×3 system solved and fully rendered 0.35 s after the click (first solve of the session). The exported PDF of that explanation is 3 pages, 120 kB; the PNG is 1548×5024.

## Environment (build machine, 2026-12-11)

Windows 11; Node 24.20, npm 12; uv 0.12; Python 3.14 (matches Pyodide 314, pinned in `core/.python-version`); WebView2 present; Visual Studio 18 installed. Not installed: Rust, GitHub CLI, pnpm. Remote: `origin` = github.com/theoszpn/SZPMath, branch `v2`.

## What M2 built (for whoever resumes)

- `app/src/design/tokens.css` is the only place with raw values; `[data-theme]` switches theme, `[data-module]` sets `--accent` and its derived tint and ink.
- Shared components in `app/src/components/` (controls, fields, surfaces, feedback, `math/` displays and inputs, `charts/`, `Inspector`, `InputActions`, `PracticeStepper`). Overlays share one stack (`overlay.ts`) so Escape closes the topmost.
- Shell in `app/src/shell/`: `App` (routes, shortcuts), `Sidebar` (search, favourites, recents, modules), `PillBar` (ReactBits Pill Nav with a "Plus" overflow), `PageScaffold` (`PageHeader`, `PageBody`, `BuildingPage`), `Home`, `Settings`.
- `app/src/curriculum/registry.ts` declares the 38 pages (`ready: false` until built) and the 15 later ones (hidden).
- The engine answers `preview` requests (`core/szpmath_core/parsing.py`): the safe parser for numbers, matrix entries and expressions.
- Vendored ReactBits components carry `// @ts-nocheck`; they take real colours through props or `--pn-*` variables (see `PillBar.tsx`, `PracticeStepper.tsx`, `useToken.ts`).

## What M3 built (for whoever resumes)

- **Trace pipeline.** `core/szpmath_core/trace/model.py` builds traces; `app/src/trace/RichText.tsx` renders sentences (key + typed parameters, `[[text|concept]]` links); `Explanation.tsx` maps blocks to shared components; `InspectorHost.tsx` holds the inspector's navigation stack (value provenance, glossary entries); `FormulaSheet.tsx` shows `content/fr/formulas/<page>.json` in a side sheet; `practice/Practice.tsx` runs the checkpoints of a trace, with a page-provided guide for questions that decompose.
- **Page plumbing.** `app/src/pages/usePageState.ts` (input remembered per page), `useSolve.ts` (engine call and its states). Pages, locale files, glossary files, formula sheets and solvers are all discovered from their folders (`import.meta.glob`, `pkgutil.walk_packages`): adding a page edits no shared file except its registry line.
- **Local records.** `app/src/platform/storage.ts` (IndexedDB: input history per field type, practice attempts with their concepts), `state/records.ts` (hooks). The typed clipboard lives in the store and is not persisted. `platform/export.ts` exports PNG (html-to-image) and PDF (print stylesheet in `design/base.css`, driven by `data-print` attributes; always light theme); the desktop shell saves both through native dialogs (`desktop/src/main.ts`).
- **Pages outside modules.** `shell/Glossary.tsx` (searchable, entries link to each other) and `shell/Statistics.tsx` (totals and a table per page; the full view of SPEC §8.10 is M11).
- **Checks added.** `scripts/lint-concepts.mjs`, ruff (`npm run core:lint`), Vitest unit tests (`app/tests/`, `npm run unit`), `e2e/tests/web.gauss.spec.ts`, and the packaged-app test now solves a page and exports both formats. Review tools: `e2e/tools/gauss-shot.mjs`, `e2e/tools/print-shot.mjs`.

## How M4 was built (the pattern for M5 to M10)

1. Main session: read the specs and the digest sections, write what the pages share (block types, core helpers, shared methods, glossary entries, any shared UI), and build the smallest page of the batch as a second model.
2. One cheaper-model subagent per remaining page, in parallel, each with a brief naming the files to read, the files to create (its own only: solver, tests, locale file, examples, formula sheet, page folder, end-to-end spec), the trace design, the checkpoints and the checks to run. Subagents never build, never run end-to-end tests and never touch git or shared files, so they cannot collide.
3. Main session: set `ready: true` in the registry, run every check, run the new end-to-end specs, look at each page, fix what is shared in the shared layer, then commit and push.
In M4 the three delegated pages passed 18 of their 20 end-to-end tests on the first run; the two failures were a popover running off the window (fixed in `Popover`) and an ambiguous heading in a test.

## What MO session A built (for whoever resumes)

- **Input.** `parsing.parse_relation` reads a constraint (`<=`, `>=`, `=`, also `≤ ≥`; strict inequalities are refused) and `parsing.DECISION_NAMES` are the variable names of the module (`x, y, z, x1, x2, x3`; `x1` prints as `x_1`). `ExpressionField` takes `kind="relation"` (live preview through the engine).
- **Notation.** `printing.point_latex` writes a point with semicolons; `printing.decimal_latex` gives the decimal writing of a non-integer rational and whether it is exact (SPEC §11.6).
- **Blocks.** `trace/figures.py`: `table(head, rows, highlight)` with `cell(latex)` and `words(key, ...)`; `plot(...)` for a drawing of the plane (region, lines, level curves from `sample(expr, x, y, window)`, arrows, points that open the inspector); `clip` and `window_polygon` for a region. Rendered by `DataTableDisplay` (now accepts ready content and `align="start"`) and by the new `components/charts/Plane.tsx` (`PlaneChart`, shown in the gallery with level curves and arrows).
- **Method.** `methods/derivees.py`: `gradient`, `gradient_at`, `hessian`, `hessian_at` add the partial derivatives, the gradient and the Hessian to a step as values (the Hessian is a `Grid`, so `methods/determinant.explain` works on it). Strings in `optimisation.shared.json` (`deriv.*`, `role.*`); glossary entries for the whole module in `content/fr/glossary/optimisation.json`.
- **Model page.** `solvers/optimisation/programmation_lineaire.py` (exact geometry in `_parse`, `_geometry`, `_window`, `_region`; explanation in `_explain_lines`, `_explain_vertex`, `_figure`), `tests/test_programmation_lineaire.py` (cross-checked against SymPy's simplex), `pages/optimisation/programmation-lineaire/`, `e2e/tests/web.programmation-lineaire.spec.ts`.
- **Tests on another port.** `SZP_ORIGIN=http://localhost:4273 npm run e2e:web` runs the web tests on this checkout's own preview server. Needed in a worktree when the main checkout already serves port 4173: Playwright would otherwise reuse that server and test its old build.

## Open problems

- `modelisation` has no button that sends its programme to `programmation-lineaire` (SPEC §12.6 says it "can be sent"); it needs the same page-action slot in `SolverPage` as `diagonalisation`.
- `lagrange` writes partial derivatives in SymPy's order (`3λ + 2x` rather than `2x + 3λ`). Cosmetic.
- `lagrange` accepts polynomials, quotients, rational powers and logarithms with exponents up to 4. A system with radicals or logarithms for which SymPy silently finds nothing would be reported as having no critical point (only polynomial systems are double-checked, with a Groebner basis).
- `sans-contrainte` says it cannot solve exactly for trigonometric functions, absolute values, roots of `x`, and some exponential cases (`exp(x) - 2x`).
- At the end of MO (2026-12-12): `npm run test` green; web suite run once (245 passed, 10 failed from three pages, fixed, and the specs of those three pages rerun green); packaged-app test rebuilt and passed on Windows.
- `e2e/tools/` and the web specs read `SZP_ORIGIN`; `npm run gallery` and the screenshots in `docs/gallery/` were not re-captured after the plane drawing was added to the gallery.
- `PlaneChart` has no hover readout yet (the other charts have one); labels of two lines that end close together can overlap.
- The core test suite now takes about four minutes (405 tests, many with hypothesis and generators). Fine for a milestone, slow for a quick check: run one page's file while working on it; consider a smaller hypothesis profile for the default run at M11.
- `diagonalisation` does not yet have the button that sends its matrix to `transformations` (SPEC §12.1); the typed copy and paste does the same in two clicks. To add when `SolverPage` gets a slot for page actions.
- `diagonalisation` refuses a matrix whose characteristic polynomial has an irreducible factor of degree 3 or 4 with real roots (no usable closed form), with a clear message.
- `reference/exam_2025.pdf`, cited by the earlier spec, is lost. The four real tests recorded in the digests replace it.
- macOS packages can only be built and smoke-tested through GitHub Actions; nothing can be checked visually on a Mac from this machine.
- PDF export cannot be opened for visual review on this machine (no PDF renderer installed); it is checked by its header, size and page count, and the same print layout is reviewed as a screenshot.
- The Formulaire and glossary contents are not yet in the search index (SPEC §8.8); planned with the complete index in M11.
- The ReactBits licence (MIT + Commons Clause) allows use inside an application but forbids redistributing the components themselves; the author chose to use them with their notice kept next to the copied files.

## Deviations and decisions log

- 2026-12-12 (MO, `descente-gradient-2d`): only polynomials with rational coefficients, degree at most 6; the iterations stop early, with a remark, when the gradient is zero or a fraction passes 10^40; the comparison with the minimum is shown only for quadratics.
- 2026-12-12 (MO, `modelisation`): variables are `x_1, x_2` with objective `z` (practice also accepts `x, y`); optional period, and in margin mode a price, a material cost and one other cost; resource names are text fields because `DataTableInput` would flag accented words; generated exercises take their words from the locale.
- 2026-12-12 (MO, `prix-fictifs`): each prix fictif is the exact marginal value for a small increase, with a callout on a degenerate optimum; the constraint is chosen by its number in the form; the page reuses helpers and some `pl.*` strings of the model page.
- 2026-12-12 (MO, `sans-contrainte`): a quadratic gets a remark that its local extremum is global; five checkpoints.
- 2026-12-12 (MO): `methods/derivees` no longer splits `exp(a + b)` into a product when expanding a derivative.
- 2026-12-11 (MO, author's answers): points with semicolons; fractions in computations and the decimal writing added to final results; « région admissible »; on `lagrange` the nature of the point is an optional folded step with the Hessienne bordée (two variables, one constraint), nothing with three variables.
- 2026-12-11 (MO): the model page is `programmation-lineaire`, the skill the real test weighs most (two exercises out of four). Vertices are named `O, A, B, …` counter-clockwise and lines `D_1, D_2, …` (the digest names only the optimal vertex); intersections that are not vertices are listed with the constraint they break, because taking a wrong intercept is the usual mistake. The objective is called `z` with `x_1, x_2` and `f(x, y)` with `x, y`, following what is typed.
- 2026-12-11 (MO): an equality constraint is refused on `programmation-lineaire` with a message pointing to Lagrange; a region without vertex (all boundaries parallel, no sign constraints) is a result saying that the vertex method does not apply.
- 2026-12-11 (MO): for year 2 the nature of a critical point uses `det(H)` then `Tr(H)`, the teacher's table, instead of the sign of `r` of SPEC §11.3 (same verdicts).
- 2026-12-11 (MO): level curves are drawn in the interface with `d3-contour` from a grid of values sampled by the core; the grid is screen geometry, like the 3D scene of `transformations`.
- 2026-12-11 (M5): `sous-espaces` really verifies the three conditions with the actual coefficients; an affine set stops at the zero vector; for a non-linear equation it searches a concrete counter-example among small integer points and, when it finds none, says that the page cannot decide instead of guessing (v1 declared any set containing the zero vector a sub-space).
- 2026-12-11 (M5): in `familles-vecteurs` the dependency relation gives the value 1 to the first secondary unknown (a larger integer when that avoids fractions); `applications-lineaires` extracts a basis of the image from the columns at the principal positions of the kernel's elimination.
- 2026-12-11 (M5): the four delegated pages passed their 37 end-to-end tests on the first run; review fixed a clipped task selector, labels in a font without the double-struck R, a system displayed twice, and set braces that did not scale.
- 2026-12-11 (M5): 3D is drawn by our own SVG `Scene` component (`app/src/components/charts/Scene.tsx`), not `three` as SPEC §4 first said: the scenes are small, SVG keeps them on the design tokens and makes them testable, and the bundle stays light. To revisit only if `plusieurs-variables` (M7) needs shaded surfaces that SVG cannot draw well.
- 2026-12-11 (M5): `transformations` is the first `visual` page: no practice mode, the drawing follows the matrix as it is typed, and screen geometry (animation, projection, the combination of columns under sliders) is computed in the page; the determinant, the kept directions and every number read in the explanation come from the engine. For a cubic characteristic polynomial that does not factor, the kept direction is found numerically and shown with "≈".
- 2026-12-11 (M5): the Gauss elimination is reused by other pages through `pivot_gauss.explain_system`, which writes its steps as foldable children of the host step (families of vectors, kernels, eigenspaces, sub-spaces).
- 2026-12-11 (M4): `inverse` by a system reuses the Gauss elimination on `(A | b)` with literal `b_i` (the Gauss steps appear as on the Gauss page), then reads the inverse from the coefficients of the `b_j`. Its Gauss-Jordan method on `(A | I)` is labelled "Hors programme".
- 2026-12-11 (M4): `cramer` with `D = 0` stops with an explained result that points to the Gauss page; with a parameter it carries on "for the values that do not cancel D" and does not ask the yes/no question. `calcul-matriciel` treats an undefined operation as a result with its reason, and details a product coefficient by coefficient in foldable steps.
- 2026-12-11 (M4): popovers open upward when there is no room below; matrix columns are sized one by one from their entries.
- 2026-12-11 (M4): the generic wiring of a page moved out of the Gauss page into `app/src/pages/SolverPage.tsx` and `MatrixField.tsx`; a page is now one `SolverPage` with its fields. The Gauss page was rebuilt on it (same tests, all green).
- 2026-12-11 (M4): minors are titled child steps shown under the expansion as foldable details (open for the minors of the matrix asked, folded for minors of minors), and each minor's value opens the inspector on its own computation. This is how "every minor is a child step" (SPEC §11.2) is shown.
- 2026-12-11 (M4): before expanding, one operation is used only with an integer factor (`L2 <- L2 - 2L1`), never a fraction: its purpose is to save work. Formula lines of an explanation are left-aligned, like a written solution.
- 2026-12-11 (author, after seeing the Gauss page): the module colour is kept only on the home page, in the sidebar and in the top bar. Page content uses the brand blue in every module (`data-accent="brand"` on the content area in `shell/App.tsx`); SPEC §9.2 updated.
- 2026-12-11 (M3): sentences are an i18n key with typed parameters, and the French template carries the placeholders and the glossary links (`[[text|concept]]`). This replaces the token lists first described in SPEC §6.3 and keeps word order in the locale. SPEC §6 was rewritten to match what is built (no `detail` request: traces are computed whole).
- 2026-12-11 (M3): a question that decomposes is worked through with a guide the page provides (for Gauss: one row operation at a time, any valid operation accepted, with a note when the course method would do otherwise), instead of a generic list of sub-questions.
- 2026-12-11 (M3): the last pivot gets its own short sentence ("dernier pivot, rien à éliminer") instead of the general pivot-choice explanation, which read oddly when no choice was left.
- 2026-12-11 (M3): the Gauss page has a small formula sheet (elementary operations, elimination formulas, reading the echelon form) so that the mechanism exists and is tested from the template on.
- 2026-12-11 (M3): ESLint is not set up; TypeScript strict, ruff and the three project lints are the static checks (SPEC §13.3 updated). An unreadable practice answer is reported inline and not counted as an attempt.
- 2026-12-11 (M3): matrix displays size their columns from the longest entry; the inspector opens larger by default (360×420).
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
