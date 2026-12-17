# SZPMath v2 — progress

Updated at every commit. A session starts by reading `CLAUDE.md`, then this file.

## Now

**Order changed by the author on 2026-12-11:** the year-2 modules come before the rest of year 1, because the class has exams on them. Optimisation first, then Modèles d'apprentissage, then M6 to M10. Token budget is tight: follow the "Sessions and tokens" rules in `CLAUDE.md`.

- **Current milestone:** M8 — Statistique descriptive is **done** (2026-12-16): `tableaux-graphiques`, `tendance-centrale`, `dispersion`, `forme`, `correlation-regression`, the shared data input and the `chart` block. The Analyse module and both year-2 modules are complete too.
- **Next:** M9 — Probabilités, in a fresh session, once the author gives his go. `v2.0.0-beta.2` (both year-2 modules) contains neither M6, M7 nor M8.
- **Later, in this order:** M9 and M10 (year 1), M11. Backlog after the exams: restyle `transformations` (dark canvas in both themes, faint original grid under a bright transformed grid, one fixed colour per basis vector shared with the matrix columns, the unit square filled with its area written inside, autoplay when the matrix changes; then dragging the basis vectors; a real 3D engine only if the restyled 3D still disappoints).
- **Released:** `v2.0.0-beta.2` (pre-release, 2026-12-16, both year-2 modules complete; `beta.1` was 2026-12-12). To release again: bump the version (`npm version <v> --workspaces --include-workspace-root --no-git-tag-version`), write `docs/releases/v<v>.md`, commit, push, then push the tag `v<v>`.
- **Waiting on the author:** four convention questions of MA were asked on 2026-12-12 and the work went on with the defaults (see the log below, "MA, defaults"). An answer that differs changes `methods/decimales.py` or one page, not the structure.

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
| MA Modèles d'apprentissage (year 2) | done 2026-12-16 | Conventions, page specifications, shared layer and the nine pages. Full test command green (760 core tests); web suite on both browsers 339 passed, 1 skipped, 2 WebKit timeouts that passed when rerun |
| M6 Analyse A | done 2026-12-16 | Five pages (one visual, `traceur`, with pan, zoom and readout); full suites and packaged app run |
| M7 Analyse B | done 2026-12-16 | Five pages; full suites and packaged app run |
| M8 Statistique descriptive | done | 2026-12-16 |
| M9 Probabilités | not started | |
| M10 Statistique inférentielle | not started | |
| M11 Finish | not started | |

## Pages (53)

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
| modeles-apprentissage | regression-simple | done |
| modeles-apprentissage | regression-multiple | done |
| modeles-apprentissage | qualite-modeles | done |
| modeles-apprentissage | inference-regression | done |
| modeles-apprentissage | matrice-confusion | done |
| modeles-apprentissage | regression-logistique | done |
| modeles-apprentissage | descente-gradient-logistique | done |
| modeles-apprentissage | bayes-naif | done |
| modeles-apprentissage | arbres-decision | done |
| analyse | traceur | done |
| analyse | derivation | done |
| analyse | etude-fonction | done |
| analyse | convexite | done |
| analyse | limites | done |
| analyse | continuite | done |
| analyse | integrales | done |
| analyse | descente-gradient | done |
| analyse | plusieurs-variables | done |
| analyse | points-critiques | done |
| stat-descriptive | tableaux-graphiques | built |
| stat-descriptive | tendance-centrale | built |
| stat-descriptive | dispersion | built |
| stat-descriptive | forme | built |
| stat-descriptive | correlation-regression | built |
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

## What MA session A built (for whoever resumes)

- **Decimal writing.** `methods/decimales.py`: `Decimals(options)` holds `rounding` (final results, 2) and `precision` (intermediate values, 4; sent by the interface from the "probability" rounding setting). `dec.value(owner, expr, role, derivation, final=…, style="rounded" | "exact")` creates a value whose writing is a decimal while `exact` stays the SymPy object (`approx` is set when it is rounded); `dec.tail(expr)` writes `= 8`, `= \frac{5}{3} \approx 1,67` or `\approx 0,0474` at the end of a derivation; `dec.shown(trace, id)` writes `=` or `≈` before a clickable value; `dec.exact(expr)` is the never-rounded writing (`1,5`, or the fraction). Rounding is half away from zero. `grade(dec, typed, expected)` grades typed numbers: correct, `valid-alternative` within one unit of the last decimal (note `ma.check.rounding`), or the list of wrong ids. `Trace.value` and `Step.value` accept `latex=` and `approx=`; a `Grid` item now shows each entry as its value is written.
- **Data input.** `parsing.parse_table(value, width, field, min_rows, max_rows)` reads the rows of a data table (empty rows skipped, a bad cell named `data.r.c`). `app/src/pages/DataTableField.tsx` is the field every page of the module uses (label, history, copy and paste shared with matrix fields, hint, the refused cell marked); a glossary entry's `short` is plain text (no inline mathematics); `DataTableInput` got `invalid` and `free` (cells with words, for `bayes-naif`).
- **Statistics.** `methods/descriptive.py`: `Series` (name, exact numbers, value ids), `columns(trace, dec, names, rows)`, `mean`, `variance`, `std`, `covariance`, `correlation` (each a value with its computation, divisor `"n"` or `"n-1"`), `describe` (table Variable, Moyenne, Variance, Écart-type) and `correlations` (the correlation matrix), plus the notation helpers (`indexed`, `mean_name`, `number`, `total`).
- **Least squares.** `methods/moindres_carres.py`: `design` (`X` with its column of ones, `Y`), `normal` (`X^TX`, `X^TY`, every entry a sum), `invert` (comatrice up to order 3 through the new `methods/inverse.py`, given beyond), `coefficients`. `methods/inverse.explain(step, grid, name)` writes determinant, comatrice and division as foldable children of any step (strings `inv.*` in `algebre.shared.json`).
- **Quality of a model.** `methods/qualite.py`: `predict`, `substituted`, `equation`, `fitted` (table `y_i, ŷ_i, e_i, e_i², |e_i|` with its sums; returns a `Fit`), `residual_check`, `decomposition` (SST, SSR, SSE and whether the check holds, with the explanation when it does not), `determination` (`R²`, adjusted), `metrics` (MAE, MSE, RMSE, MAPE).
- **Classification.** `methods/classification.py`: `sigmoid`, `is_positive_class` (exact at `p = 0,5`), `scores` (table `x, y, z_i, p_i`, class, VP/VN/FP/FN, with the three calculator steps), `counts`, `confusion` (the course's layout), `metric` and `metrics` (table Métrique, Formule, Calcul, Valeur for any of nine metrics), `log_loss` (individual losses and `J`). Tested on a small model; no page uses them yet.
- **Strings and glossary.** `modeles-apprentissage.shared.json` (`ma.*`, `role.*`), table errors in `ui.json`, 31 glossary entries in `content/fr/glossary/modeles-apprentissage.json` (statistics, regression, quality, classification). A page adds its own entries in `modeles-apprentissage.<page>.json`.
- **Model page.** `solvers/modeles_apprentissage/regression_multiple.py` (`_parse`, `_reference` for `check`, eleven step kinds, generator with whole coefficients and residuals), `tests/test_regression_multiple.py` (page and shared layer, 24 tests), `pages/modeles-apprentissage/regression-multiple/`, `e2e/tests/web.regression-multiple.spec.ts`. Strings start with `rm.`.

## Briefs for MA session B (the eight remaining pages)

Common to all: read "How to add a page" in `CLAUDE.md`, SPEC §11.7 and the page's entry in §12.7, the model page's five files, and the digest sections named in SPEC §2.2. Solver in `core/szpmath_core/solvers/modeles_apprentissage/<page>.py`, strings in `modeles-apprentissage.<page>.json` with their own prefix, numbers through `Decimals` only (never `to_latex` on a result, never a float), `InvalidInput` on the faulty cell, practice graded with `grade`. A subagent creates only its page's files, never builds and never touches shared files; a missing shared piece is reported, not patched. Data in examples and tests are original, never the teachers'. No drawing is a checkpoint.

- **`regression-simple`** (prefix `rs.`). Input `{task: "droite" | "linearisable", model?: "exponentiel" | "puissance" | "logarithmique", data: [[x, y]], divisor, predict}`, 3 to 15 rows. Trace: `rs.table` (the table `x_i, y_i, x_i − x̄, y_i − ȳ`, products, squares, with sums, built with `figures.table`), `rs.statistics` (`descriptive.mean/variance/std/covariance/correlation`, reading of the sign and of `|r|`), `rs.line` (`â = cov/V(x)`, `b̂ = ȳ − â x̄`, the equation `ŷ = âx + b̂`, interpretation), `rs.residuals` (`qualite.fitted`, `residual_check`), `rs.quality` (`decomposition`, `determination`, the check `R² = r²`, `metrics`), `rs.prediction` (extrapolation remark), and a `plot` block with the points and the line (`lines` takes `a x + b y = c`). Linearisable task: a first step with the change of variable (new columns `ln x`, `ln y` written at 4 decimals, exact values kept as `log`), the line on the transformed data, the return to `y = k e^{αx}`, `k x^α` or `α ln x + β`, and `R²` recomputed on `y`. Constant `x` is a result (no line). Checkpoints: `cov` (number), `r` (number), the line (expressions `a`, `b`), `R²` (number), the prediction (number).
- **`qualite-modeles`** (prefix `qm.`). Input `{variables: 1..3, data, models: [{coefficients: [β0..βp]}, {coefficients} | {sse}], predict}`; the second model is optional and may use fewer variables (an empty coefficient means the variable is absent) or be given by its SSE only. Trace per model (titled `M_1`, `M_2`): `qm.fitted` (`qualite.fitted`, `residual_check`: both outcomes are explained), `qm.decomposition` (`qualite.decomposition`: when it fails the callout says the model is not the least squares one), `qm.r2` (`determination`), `qm.metrics`, `qm.normal_equation` (`Σy_i = nβ0 + β1Σx_i1 + …`, holds or not); then `qm.comparison` (table Modèle, SSE, R², R² ajusté, RMSE with the kept row marked; the rule: smaller SSE and larger R², the adjusted R² deciding when the numbers of variables differ) and `qm.prediction` with the model kept. With one model the comparison is skipped. Checkpoints: the residuals of `M_1` (expressions keyed by observation, at most six asked), SSE, `R²`, the model kept (choice).
- **`inference-regression`** ◆ (prefix `ir.`). Input `{variables: 1..3, data}`, at least `p + 2` rows. Reuse `moindres_carres` for `(X^TX)^{-1}` and the coefficients inside one folded step, `qualite.fitted` for SSE. Then `ir.sigma` (`σ̂² = SSE/(n − p − 1)`), `ir.errors` (`s(β̂_j) = sqrt(σ̂² [(X^TX)^{-1}]_jj)`, table Coefficient, Erreur standard, `t_j`), `ir.student` (each `|t_j|` against `t_{0,975}(n − p − 1)`, decision), `ir.fisher` (`F` against `F_{0,95}(p ; n − p − 1)`, and the remark when `F` is significant and no `t_j` is: multicolinéarité), `ir.correlation` when `p = 1` (`t_r`, equal to `t_â`), `ir.normality` (Jarque-Bera on the residuals, `1/n` moments, threshold 5,99). Quantiles: computed with `mpmath` (bundled with SymPy) by inverting the Student and Fisher distribution functions, shown at 3 decimals; do not embed a table. Label « Bonus » comes from the registry. Checkpoints: `σ̂²`; one standard error; the decision on one coefficient (choice); the decision on the model (choice).
- **`matrice-confusion`** (prefix `mc.`). Input `{mode: "effectifs" | "classes" | "probabilites", counts: {vn, fp, fn, vp}, data: [[y, ŷ or p]], threshold}`. Trace: in the two list modes a table with the class predicted (`p ≥ s`) and the case VP/VN/FP/FN of each row (`classification.label`, `counts`), then `mc.matrix` (`classification.confusion`), `mc.metrics` (`classification.metrics` with all nine names; an undefined metric is shown as such), `mc.checks` (rappel + TFN = 1, spécificité + TFP = 1), `mc.baseline` (the model that always answers the majority class: its exactitude, and why exactitude alone misleads), `mc.reading` (which error is more frequent). In probability mode a callout tells how rappel and spécificité move when the threshold goes down. Checkpoints: the four counts (expressions `vn, fp, fn, vp`); exactitude; précision; rappel.
- **`regression-logistique`** (prefix `rl.`). Input `{variables: 1..3, coefficients: [β0..βp], data: [[x…, y]], threshold, predict}`. Trace: `rl.model` (the model with its numbers), `rl.scores` (`classification.scores`, with the remark on a row where `p = 0,5` exactly), `rl.confusion` (`confusion`, `metrics` with exactitude and précision, the other metrics in a folded child), `rl.logloss` (`log_loss`, compared with `ln 2`), `rl.boundary` (`z = 0`: `x* = −β0/β1`, or `x_2 = a x_1 + b`; for another threshold `z = ln(s/(1 − s))`; with `p ≤ 2` a `plot` block: points of the two classes with roles `point` and `optimum`, the boundary as a line; with one variable the curve of `σ` as a `contours` item of level 0 of `y − σ(β0 + β1 x)`), `rl.odds` (folded: `e^{β_j}` and the percentage `(e^{β_j} − 1) × 100`), `rl.prediction`. Checkpoints: `z_1` and `p_1` (expressions); the classes (choices: the observations classified 1); the four counts; `J`; the boundary (expressions `a`, `b`, or `x*`).
- **`descente-gradient-logistique`** (prefix `dg.`). Input `{data: [[x, y]] or [[x1, x2, y]], start: [β0, β1(, β2)] (zeros by default), alpha, iterations: 1..3, final?: [β0, β1]}`. Values after the first iteration are nested exponentials: keep them as SymPy expressions and let `Decimals` write them; compare signs with `N(expr, 30)`; three iterations at most. Trace: `dg.cost` (`J` written, the start: all `p_i = 0,5` and `J = ln 2` when the start is zero), then per iteration a step `dg.iteration` with the table `x_i, y_i, z_i, p_i, p_i − y_i, (p_i − y_i)x_i` and its row « Moyenne » (a `figures.table`, last row highlighted as `result`), the two partial derivatives, the update of both coefficients from the old values, `J` at the new coefficients and whether it decreased (warning callout when it increased: `α` too large); `dg.summary` (table Itération, `β0`, `β1`, `J`); when `final` is given, `dg.final` evaluates that model with `classification.scores`, `confusion`, `metrics`, `log_loss`, and a folded `dg.least_squares` gives `J_MC = (1/2n) Σ (p_i − y_i)²` with the reason to prefer the log-loss; a callout when the data are séparables. Checkpoints: the probabilities at the start (number); the two partial derivatives (expressions); the new coefficients (expressions); the new `J` (number).
- **`bayes-naif`** ◆ (prefix `bn.`). Input `{columns: [{name, kind: "qualitative" | "quantitative"}] (1 to 3), data: rows of words and numbers with the class last, observation: [...], divisor: "n-1" | "n"}`; the table uses `DataTableField` with `free`, and the solver validates each cell itself (a class or a modality is a short word; echo them with `plain`, never translate them). Trace: `bn.priors` (`P(Y = k) = n_k/n`, table), one step per variable: `bn.frequency` (qualitative: counts and `P(X = α | Y = k)`; a zero frequency gets a remark: the product of that class is zero, the course applies no smoothing) or `bn.density` (quantitative: mean and variance inside each class with `descriptive.mean/variance` on the sub-series, then the normal density at the value, an exact SymPy expression written at 4 decimals), `bn.products` (the product for each class, table), `bn.decision` (largest product; a folded child gives the normalised probabilities, marked as an addition to the course). Two or three classes. Checkpoints: the class proportions (expressions); one conditional frequency or density (number); the products (expressions); the class predicted (choice).
- **`arbres-decision`** ◆ (prefix `ad.`). Input `{task: "separation" | "arbre", criterion: "gini" | "entropie", parent: [counts per class], children: [[…], […]], second?: [[…], […]], data: [[x1(, x2), class]], observation}`. Separation task: `ad.node` (`p_i`, `g = 1 − Σ p_i²` as a fraction then a decimal, or `e` with `log(…, 2)`), `ad.children`, `ad.weighted` (`(n_1/n) g_1 + (n_2/n) g_2`), `ad.gain` (changement d'impureté, or gain d'information), and with a second separation the comparison. Tree task (quantitative variables, 4 to 12 rows, two or three classes): `ad.candidates` (for each variable the midpoints of consecutive distinct sorted values, table Seuil, effectifs à gauche et à droite, impureté pondérée, best row marked; the callout says the midpoint rule is the app's, the course gives none), `ad.split`, then the same on each impure child down to depth 2, `ad.tree` (table Nœud, Test, Effectifs par classe, Impureté, Classe), `ad.prediction` (the path followed, majority class at an impure leaf, a tie named as such). Checkpoints: the impurity of the root (number); the weighted impurity of the first separation (number); the best separation (choice among the candidates); the class predicted (choice).

Order suggested by the test: `regression-logistique`, `qualite-modeles`, `descente-gradient-logistique`, `matrice-confusion`, `regression-simple`, then the three bonus pages.

## What M6 session A built (for whoever resumes)

- `methods/fonctions.py`: functions of one variable, exact. `parse_function`, `check_studiable` (refuses trigonometry, absolute values, odd roots, variable exponents), `domain` (with an optional study interval), `zeros` (complete, or `Unsupported`), `sign_study`, `value_at`, `limit_at`, `sample_curve`. A function it cannot study ends as an explained result (`fn.unsupported.<reason>`), never a partial table.
- `methods/derivation.py`: the derivative explained by the course's rules, each piece that needs a rule being a foldable child (`explain(step, f, x, name)`); `forms` (one denominator, factorised); `same` to mark a typed derivative. Trigonometric functions are differentiated here.
- `methods/etude.py`: `shown`, `value_of`, `interval_latex`, `domain_latex`, `explain_domain`, `sign_table`, `positive_reason`, `window`.
- New block `variation-table` (`trace/variations.py`), also for convexity (`stretch(sign, "convex" | "concave")`). `plot` gained `curves` and the line roles `tangent` and `asymptote`.
- Strings shared by the module: `analyse.shared.json` (`diff.*`, `fn.*`); glossary `analyse.json`. `derivee-seconde`, `point-critique` and `extremum-local` come from `optimisation.sans-contrainte.json`.
- Conventions recorded: extrema by the sign change of `f'` only (SPEC §11.3); "global" when no value or limit on the domain goes further; a zero without a simple writing is named `α`, `β` and given in decimals with `≈`, and practice accepts it within 0,005; limits are computed by the engine and stated (the techniques belong to `limites`, M7).

## What M6 session B built

- `derivation`: `derivation.explain` and `forms`; the definition for polynomials of degree 3 at most and `k/(x + c)`; the tangent with its drawing (field `a` only).
- `convexite`: `f''` by two derivations, sign table, table of convexity, inflections with their tangents. `etude.letter` (names `α`, `β`) moved there from `etude-fonction`.
- `integrales` (hors programme): its own primitive finder in the solver (`u'uⁿ`, `u'/u`, `u'eᵘ`, develop, parts), every primitive checked by differentiation.
- `traceur` (visual): up to four functions; the engine samples them and finds roots, extrema and intersections; the drawing is `summary.plot`, rendered by the page. `PlaneChart` gained `onViewChange`, `onViewReset` and `readout`; `plot.curves` gained the roles `third` and `fourth` (tokens `--curve-third`, `--curve-fourth`).

## What M7 built

- `limites`: the form is named, then one technique (substitution, factorisation, conjugué, changement de variable, l'Hôpital, degrees, sign of `k/0`); the value shown is the engine's. A second expression (`g`) makes a two-piece function for one-sided limits.
- `continuite`: three tasks. Pieces (two or three, with who gives `f(a)`; the letters `k, m, b, c, p` are constants to find, two at most), an expression on its domain (excluded points classified, repair), théorème des valeurs intermédiaires.
- `descente-gradient`: one variable (table, analytic minimum, factor `1 - 2aδ` for a quadratic), Newton (tangents), two variables (the trace of `optimisation/descente-gradient-2d`, with its `dg2.*` strings).
- `plusieurs-variables`: domain, partial derivatives, gradient at a point, level curve (line or circle recognised), tangent plane, linear approximation; two or three variables.
- `points-critiques`: two variables (`det H` and `∂²f/∂x²`), three (signs of the eigenvalues, counted exactly by Descartes' rule), rectangle. The two-variable system is explained by the code of `optimisation/sans_contrainte`, imported from there.
- `methods/reponses.py`: verdicts, typed answers with `+inf` / `-inf`, exact comparison.

## What M8 built

- **Shared data input.** `app/src/pages/SeriesField.tsx`: raw series, values with counts, classes, and modalities (tables and graphs only). `SolverPage` has a `shared` prop that keeps those fields from one page of the module to the next. A one-line list pasted into a one-column table fills the rows.
- **Series.** `methods/serie.py`: `parse_serie`, `Serie` (median, quartiles by « médiane des moitiés » or interpolation, variance with both divisors, densities in percent per unit as in the course, modes), the values with their computations, the charts, `generate_input`, `check_number`.
- **Charts.** New `chart` block (`trace/charts.py`, `ChartView`): bars, histogram, pie (new), cumulative curve with the reading of the median, box plot, scatter with a line or curve.
- Conventions chosen where the course decks disagree: quartiles by « médiane des moitiés » without the median when n is odd; the écart absolu médian e' is the mean of the deviations from the median; `forme` uses divisor n (the slides' n − 1 values are given too); classes are written `]a ; b]`.
- Model page `tendance-centrale`; the four others were built by Sonnet subagents. `correlation-regression` has its own table of pairs and does not use the shared series.

## Open problems

- At the end of M8 (2026-12-17): `npm run test` green (1007 core tests), web suite on both browsers 445 passed, 1 skipped, packaged app rebuilt and its test passed on Windows.
- M8: one screenshot per page looked at (light; dispersion also dark). `plain` parameters written between dollar signs print their name (seen as « n = n », fixed in this module); `assert_valid_trace` only refuses formula and value parameters, and two sentences of `algebre.sous-espaces.json` (`sousespaces.search.sum` and `.scalar`, `${{low}}$`) may have the same defect: not checked.
- `forme`: with divisor `n` the excess kurtosis is never below −2, so « platikurtique » cannot occur; the page keeps the course threshold and says so.
- `correlation-regression`: the p-value function is local to the solver (`methods/quantiles.py` has none; M10 will want it shared). The best-model solve with 20 pairs takes 1,7 s natively, not measured in the browser.

- At the end of M7 (2026-12-16): `npm run test` green; web suite on both browsers 403 passed, 1 skipped, 2 failed on one `prix-fictifs` test whose key word was under the floating inspector (most likely since the pinned drawing; the test now closes the inspector first, and that spec passed, 10 of 10). Packaged desktop app rebuilt, its test passed on Windows.
- M7 (2026-12-16): the dark screenshots of `limites`, `descente-gradient` and `points-critiques` and the light one of `plusieurs-variables` were captured, not looked at. The drawing of a two-piece or repaired function shows no open circle at an excluded value (the `plot` block has none).

- At the end of M6 (2026-12-16): `npm run test` green; web suite on both browsers 367 passed, 1 skipped, 4 failed: `programmation-lineaire` used `traceur` as its example of an unbuilt page (now `limites`, fixed) and two `applications-lineaires` tests timed out on slow loads in WebKit; both spec files then passed (38 of 38). Packaged desktop app rebuilt, its test passed on Windows.
- M6 session B (2026-12-16): one screenshot per page looked at (derivation and integrales light, convexite and traceur dark). On `derivation` and `convexite` the derivative of a quotient is first written as the engine gives it (a difference of two fractions), then reduced in the next step; the rules are the shared layer's.
- `traceur`: with trigonometry, absolute values or an equation the analysis module cannot solve, roots and intersections are searched numerically in the window, so a point where a curve touches without crossing can be missed (the page says so); at most 12 points of each kind per function or pair.
- `etude-fonction` (2026-12-16): checked with its core tests, ruff, type check, lints, unit tests, build, its end-to-end spec, the shell spec and the two pages with drawings, in both browsers; the full suites and the packaged app were not run. Only the light screenshot was looked at.
- At the end of MA (2026-12-16): `npm run test` green; the web suite ran once (339 passed, 1 skipped, 2 failed on slow loads in WebKit, `diagonalisation` and `familles-vecteurs`, then 34 of 34 rerun green). The packaged desktop app was not rebuilt or tested: none of the nine pages, nor the quantiles computed with mpmath, has run in it. Dark screenshots of the eight session B pages were captured, not looked at.
- A formula or value parameter placed between dollar signs in a sentence prints its name (`${{classes}}$`). Fixed in 18 places, two of them on `diagonalisation`; `assert_valid_trace` now refuses it, for the branches the tests reach.
- `arbres-decision`: where SPEC is silent, a tree stops splitting a node when no threshold lowers its impurity (so a XOR layout stays a leaf), and the first of tied thresholds is kept.
- `bayes-naif` (2026-12-12): same checks as the other pages of MA session B; the dark screenshot was not looked at. Choices of the page where SPEC is silent: a number below 0,001 is written with a power of ten; densities and products are accepted within 2 % in practice; a class where a numeric variable is constant ends the explanation.
- `inference-regression` (2026-12-12): same checks as the other pages of MA session B; the dark screenshot was not looked at. The Student and Fisher quantiles are symbolic functions inverted with mpmath (`methods/quantiles.py`), to be reused by the statistics modules; checked against table values, not run in the packaged app.
- `descente-gradient-logistique` (2026-12-12): same checks as the other pages of MA session B; the dark screenshot was not looked at. Data are limited to 10 rows: three iterations with two variables on 10 rows give a 1,4 MB trace and take 4,6 s natively (more in the browser); a usual case is far below.
- `regression-simple` (2026-12-12): same checks as the other pages of MA session B; the dark screenshot was not looked at. The power and logarithmic curves take 4 to 5 s in the browser (the power example) and give a trace of several hundred kB. Nested logarithms first took 31 s natively: the class `Kept` in the solver wraps each shared quantity so that it is evaluated and serialised once, and brings it to about 1 s. `Kept` now lives in `methods/kept.py`, shared with `descente-gradient-logistique`.
- `qualite-modeles` (2026-12-12): same checks as `regression-logistique`; the dark screenshot was not looked at. A second model given by its SSE takes its number of variables (the data's by default) for the adjusted `R²`. A glossary link cannot contain a formula (`[[$R^2$ ajusté|…]]` showed its dollar signs): such texts now write `R²`; lint does not catch it.
- `matrice-confusion` (2026-12-12): same checks as `regression-logistique` (own tests and spec, shell spec, lints, type check, build); the dark screenshot was not looked at. When the four counts are given, they are not asked in practice (three questions instead of four).
- `regression-logistique` (2026-12-12): checked with its core tests, lints, type check, build, its own end-to-end spec and the shell spec in both browsers; the full suites wait for the end of MA. The dark screenshot was not looked at. Its refusal of a score beyond 40 in absolute value is a choice of the app (SPEC is silent).
- At the end of MA session A (2026-12-12): `npm run test` green (625 core tests); web suite run once on both browsers (265 passed, 4 failed: two expectations of the new spec and the module count of the shell test, fixed and rerun green); the packaged-app test was not rerun. Port 4273 was held by another worktree's preview server, so the run used 4373.
- `methods/determinant` writes its expansion on one line, which overflows the column for a 3×3 matrix with three-digit entries (seen on `regression-multiple`).

- MA: the Inverse page and `methods/inverse.py` both explain the comatrice method (the page in more detail, with minors as sub-steps); they could share one implementation later. With decimal data, the determinant written by `methods/determinant` shows fractions where the rest of the page shows decimals.
- MA: `DataTableField` saves and reads history entries of type "table", which no page listed before; copy and paste use the matrix clipboard so that a table can go to a matrix field and back.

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

- 2026-12-16 (M7): `descente-gradient` accepts polynomials and quotients of polynomials only, so that every iterate stays an exact fraction (no `exp` or `ln`); it stops when fractions pass 10^60.
- 2026-12-16 (M7): `plusieurs-variables` draws level curves, not a surface (SPEC §12.2 asked for both): a surface would need a new block type.
- 2026-12-16 (M7): choices where SPEC is silent: `k/0` is named as a form with infinite limits though the course names only `0/0` and `∞/∞`; a jump in `continuite` with an infinite limit is « essentielle »; the uniqueness remark of the TVI appears only when `f'` has no zero inside the interval.
- 2026-12-16 (author's request after M6): the drawing of an explanation is pinned at its top while it scrolls, on every page with a `plot` (`components/charts/Pinned.tsx`; the first drawing when there are several), and on `traceur`; on by default, detached from the drawing or in the settings (`pinGraph`). M7 pages get it from the shared renderer. The wheel zoom of `PlaneChart` is now proportional to the travel (a trackpad sends dozens of small events, which each zoomed by 15 %), a sideways swipe pans, and an answer older than the gesture no longer makes the drawing jump back. `traceur` samples one window further on every side.
- 2026-12-16 (M6): the tangent slider of `derivation` (SPEC §12.2) is not built, the point is a field.
- 2026-12-16 (M6): `traceur` is sampled by the core, not by a TypeScript evaluator, and drawn in SVG, not on a canvas (SPEC §4 updated): no expression is evaluated outside the engine. During a gesture the drawing moves what it has; the engine is asked again when it ends. The pointer readout is interpolated between samples and written with `≈`.
- 2026-12-16 (M6): `integrales` needs both bounds or none, the lower one first, and refuses a bound outside the interval of the domain (no improper integrals); it recognises no trigonometric form; when `f` changes sign a warning says the integral is not the area.
- 2026-12-12 (author's report on `v2.0.0-beta.1`): two shell fixes, not yet released. (1) Dark theme: the list of a native select was white under light text (Windows) because the options had a transparent background; `base.css` now colours options from the tokens and the select has an opaque background. (2) The "Plus" pill was read as extra settings: pills now use short titles (`page.<module>.<id>.short` in `nav.json`), every module fits at 1280 px with the sidebar open, and in narrower windows the overflow pill reads « + N pages ». Pill widths are measured instead of estimated. Not checked: the packaged desktop app and the opened native list by eye. One WebKit run of "the pill bar switches pages and the module is remembered" failed once and passed 16 times on repeat.
- 2026-12-12 (author's request): a public pre-release `v2.0.0-beta.1` is published from `v2` with 17 pages built and the others shown as under construction. `.github/workflows/release.yml` builds the Windows installer (x64) and one macOS disk image (Apple Silicon only, ad-hoc signed, the author's choice) on a tag `v2…`, runs the packaged-app test on both, and publishes them with the notes in `docs/releases/<tag>.md`. The name `v2.0.0` is kept for the complete version (M11). Work stops here for the week (token budget); next is MA session B.
- 2026-12-12 (MA, defaults taken while the author's answers are awaited): (1) regression keeps exact fractions for matrices and coefficients with the decimal writing added, per-observation tables in decimals, nothing re-rounded between steps; (2) final results at 2 decimals, intermediate values at 4, practice accepts one unit of the last decimal as a valid alternative; (3) the test's conventions everywhere (`1/n` with a switch, SST / SSR / SSE, `ŷ = âx + b̂`, sigmoïde, `ln`, log-loss, class 1 when `p ≥ 0,5`), the bonus pages keeping their decks' conventions; (4) `regression-multiple` covers the whole first exercise of the test, `qualite-modeles` the supplied models and the comparison.
- 2026-12-12 (MA): the model page is `regression-multiple`: the first exercise of the contrôle continu in full, and the page that exercises most of the shared layer. Two explanatory variables are called redundant from `|r| ≥ 0,8` (the course gives no threshold). A 4×4 `X^TX` is inverted by the engine and given, as the course leaves it to software. The transpose is written `X^T` in this module.
- 2026-12-12 (MA): the nine pages are in scope in the registry (`year: 2`, type `data`); the `later` helper is gone since no page is hidden any more. No new block type was needed: clouds of points, lines and the sigmoïde curve fit the existing `plot` block.
- 2026-12-12 (MA): a value may now be written in decimals (`latex` and `approx` on a value); rule 4 holds because `exact` is unchanged and nothing is computed from a rounded number.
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
