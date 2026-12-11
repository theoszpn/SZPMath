# SZPMath v2 — progress

Updated at every commit. A session starts by reading `CLAUDE.md`, then this file.

## Now

**Order changed by the author on 2026-12-11:** the year-2 modules come before the rest of year 1, because the class has exams on them. Optimisation first, then Modèles d'apprentissage, then M6 to M10. Token budget is tight: follow the "Sessions and tokens" rules in `CLAUDE.md`.

- **Current milestone:** MO — Optimisation (year 2). **Session A is done (2026-12-11):** conventions (SPEC §11.6), page specifications (SPEC §12.6), the shared layer, the module visible in the shell, and the model page `programmation-lineaire` complete with its tests. Five pages remain: `modelisation`, `prix-fictifs`, `sans-contrainte`, `descente-gradient-2d`, `lagrange` (they show the under-construction state).
- **Session B (cheaper model, next):** the five remaining pages, one subagent each, as described under "How M4 was built", from the briefs under "MO: briefs for the remaining pages" below. Then set `ready: true`, run every check and the end-to-end specs, capture each page, commit, push. Then MA (Modèles d'apprentissage) the same way, starting with its own short design session.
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
| MO Optimisation (year 2) | in progress | Session A done 2026-12-11: shared layer and `programmation-lineaire`; five pages left for session B |
| MA Modèles d'apprentissage (year 2) | after MO | |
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
| optimisation | modelisation | — |
| optimisation | programmation-lineaire | done |
| optimisation | prix-fictifs | — |
| optimisation | sans-contrainte | — |
| optimisation | descente-gradient-2d | — |
| optimisation | lagrange | — |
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

## MO: briefs for the remaining pages

Common to all five: read SPEC §11.6 and §12.6, the digest sections named, and the model page's five files. Variables are parsed with `DECISION_NAMES`; points use `point_latex`; a final non-integer result adds `decimal_latex`; drawings use `plot`, tables use `table`. Locale file `optimisation.<page>.json` with its own key prefix; reuse the glossary entries of `optimisation.json` and add new ones in `optimisation.<page>.json`. Original data only. Do not edit shared files: if `programmation_lineaire.py` must expose something, import its helpers as they are and report it.

- **`sans-contrainte`** (digest §3.2 M5–M6, §7.2 Ex 1; prefix `sc.`). Input `{task: "two" | "one", f: "x^2 + x*y + ...", }`. Two variables: step 1 `derivees.gradient`; step 2 the system `∇f = 0` written with a brace and solved (`sympy.solve`, real solutions only; when `f` is quadratic show the 2×2 linear system solved by substitution; refuse with a clear result when there are infinitely many or no closed-form solutions), points named `M_1, M_2`; step 3 `derivees.hessian`; step 4, one titled child per point: `hessian_at`, `det(H) = rt − s²` (through `methods/determinant.explain`), `Tr(H) = r + t`, verdict from the table of §11.6, `f` at the point; a `plot` of level curves (`sample`, about six levels around the points) with the points. One variable: `f'`, its zeros, `f''` at each, sign change of `f'` when `f'' = 0`. Summary: points, nature, values. Checkpoints: gradient (`expressions`, one per variable); critical point (`expressions`, first point; any critical point accepted); `det(H)` and `Tr(H)` (`expressions`); nature (`choice`: minimum, maximum, point selle, no conclusion); value (`expression`). Generator: quadratics with integer critical point (levels 1–2), a cubic with two critical points (level 3).
- **`descente-gradient-2d`** (digest §7.4 M19, §2.2 M4; prefix `dg2.`). Input `{f, x0: "0", y0: "0", step: "0,1", iterations: 1}` (1 to 10). Step 1 `derivees.gradient`. Then one top-level step per iteration (titled children from the third on, folded): `gradient_at`, the new point written `(x_k ; y_k) − η ∇f(x_k, y_k)` coordinate by coordinate, `f` before and after, the comparison. Then a `table` `k | (x_k ; y_k) | ∇f | f` and a `plot` with level curves and `path` arrows between iterates. Values stay exact rationals (decimals typed are exact); every point and value shown also in decimal form. Callout when `f` increased (pas too large); remark comparing with the minimum when `∇f = 0` has one solution. Checkpoints: gradient at the start (`expressions`); the new point (`expressions`); the new value of `f` (`number`); did `f` decrease (`choice`). Generator: convex quadratics, starting point with integer coordinates, `η` in {0,1 ; 0,2 ; 0,25 ; 0,5}.
- **`lagrange`** (digest §3.2 M7, §4.2 M12, §5.2 M14, §7.2 Ex 2; prefix `lag.`). Input `{f, constraint: "x*y*z = 1000", convention: "plus" | "minus", positive: true}`; two or three variables from what is typed; the constraint is read with `parse_relation` and must be an equality. Steps: the constraint as `g = c` and `∇g ≠ 0`; `L` in the chosen convention; its partial derivatives (`derivees.gradient` with name `L` and `λ` as last variable, `λ` being a real symbol printed `\lambda`); the system; the resolution (linear in the variables: each variable from `λ`, then the constraint; otherwise eliminate `λ` between pairs of equations to relate the variables, as in the symmetric case, then the constraint; `sympy.solve` gives the truth and the trace explains it, keeping only positive solutions when `positive`); point, value of `f`, `λ`; callout with `λ` in the other convention; meaning of `λ` (positive reading) with the exact re-solve for `c + 1` shown in decimal when it has a closed form; optional folded child for two variables: Hessienne bordée with `methods/determinant.explain`, verdict reversed (`> 0` maximum), note naming `Q(h, k)`; several critical points compared by value; with two variables a `plot`: level curves of `f` (role `level`), the constraint as a contour of `g` at level `c` (role `constraint`), the point. Checkpoints: the equations of `∇L = 0` (`expressions`, one per variable, compared up to a non-zero factor and in either convention); the point (`expressions`); the value (`expression`); `λ` (`expression`; the opposite sign is `valid-alternative` with a note naming the convention); the effect of one more unit (`number`, the absolute value of `λ`). Generator: quadratic objective with a linear constraint (level 1), product objective with a linear constraint (level 2), symmetric three-variable problems such as a surface under a volume (level 3), all with original data.
- **`prix-fictifs`** (digest §4.2 M10–M11, §5.2 M13, §7.2 Ex 4 Q4; prefix `pf.`). Input: the fields of `programmation-lineaire` plus `{task: "resolve" | "ratios", constraint: 1, change: "1"}`. Task resolve: import `_parse`, `_geometry`, `_explain_vertex`, `_figure` from the model page; phase 1 the base programme in short (vertex table, optimum, saturated constraints); phase 2 the changed right-hand side: new intersection by elimination, new table, new optimum; phase 3 the difference of the optimal values and the prix fictif per unit; prix fictif of every constraint in a `table` (zero when not saturated); callout when the optimal vertex moves to other constraints (the prix fictif then only holds for small changes); check `∇f = λ_1 ∇g_1 + λ_2 ∇g_2` as a 2×2 system; a `plot` with both positions of the moved line. Task ratios (one constraint, two or three variables): ratio per variable, the best one, the optimum `b × max(c_i / a_i)`, equal ratios as a non-unique optimum, one more unit of resource. Checkpoints: the new vertex; the new optimal value; the prix fictif of the changed constraint; for ratios: the ratios (`expressions`) and the optimum.
- **`modelisation`** (digest §2.2 M1, §4.2 M9 step 1, §7.2 Ex 4 Q1–Q2; prefix `mod.`). Input `{sense, products: [{name, unit}], gain: ["3", "5"], resources: [{name, use: ["2", "1"], sign: "<=", amount: "16"}]}`, typed in text fields and one `DataTableInput` (names are the student's own words and are echoed with `plain(...)`). Steps: decision variables (what each counts, unit and period); the objective term by term; one child per resource: the constraint in words (a sentence of the locale with the names as parameters), then as an inequality; the sign constraints; the assembled programme as on the model page (reuse `_statement` through a programme built from the table). No resolution here: the conclusion gives the programme as text to type in `programmation-lineaire` (a button to send it needs a slot in `SolverPage`, see Open problems). Built-in examples and generated exercises come with an original statement stored with the example (`statement` field shown above the form; a small addition to the page, not to `SolverPage`). Checkpoints: the objective (`expression`); each constraint (`expressions`, the left-hand sides, compared up to a positive factor together with the amount); the sign constraints (`choice`).

## Open problems

- The full suites were run once at the end of session A on this checkout (see the commit); the desktop packaged-app test was not rerun (no change to the shell or the engine protocol version). Run it at the end of MO.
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
