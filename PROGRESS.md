# SZPMath v2 — progress

Updated at every commit. A session starts by reading `CLAUDE.md`, then this file.

## Now

- **Current milestone:** M1 — risk spike (not started).
- **Next action:** scaffold the npm workspaces (`app`, `desktop`, `e2e`) and the Python package `core`; fetch and vendor Pyodide, SymPy and mpmath; prove the engine loads offline in the packaged Electron app (SPEC §14, M1).
- **Waiting on the author:** go-ahead to start the build.

## Milestones

| Milestone | Status | Notes |
|---|---|---|
| M0 Planning | done 2026-12-11 | Digests written, curriculum map and UI direction approved, SPEC.md and CLAUDE.md written |
| M1 Risk spike (hard stop if it fails) | not started | |
| M2 Shell and design system (planned stop for approval) | not started | |
| M3 `pivot-gauss` template | not started | |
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

None yet. M1 records: engine cold-start time, warm 3×3 solve time, installer size.

## Environment (build machine, 2026-12-11)

Windows 11; Node 24.20, npm 12; uv 0.12; Python 3.14 system (use uv for 3.13); WebView2 present; Visual Studio 18 installed. Not installed: Rust, GitHub CLI, pnpm. Remote: `origin` = github.com/theoszpn/SZPMath, branch `v2`.

## Open problems

- `reference/exam_2025.pdf`, cited by the earlier spec, is lost. The four real tests recorded in the digests replace it.
- macOS packages can only be built and smoke-tested through GitHub Actions; nothing can be checked visually on a Mac from this machine.
- The ReactBits licence (MIT + Commons Clause) allows use inside an application but forbids redistributing the components themselves; the author chose to use them with their notice kept next to the copied files.

## Deviations and decisions log

- 2026-12-11: stack decided in SPEC §4 (Electron instead of Tauri, TypeScript, no SciPy). See SPEC §17 for all departures from the earlier spec.
