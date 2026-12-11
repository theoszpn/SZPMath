# SZPMath v2 — progress

Updated at every commit. A session starts by reading `CLAUDE.md`, then this file.

## Now

- **Current milestone:** M2 — shell and design system (not started).
- **Next action:** design tokens and themes, then the shared component library and the shell (SPEC §9, §14 M2). M2 ends with the planned stop: show the gallery and wait for approval.
- **Waiting on the author:** nothing.

## Milestones

| Milestone | Status | Notes |
|---|---|---|
| M0 Planning | done 2026-12-11 | Digests written, curriculum map and UI direction approved, SPEC.md and CLAUDE.md written |
| M1 Risk spike (hard stop if it fails) | done 2026-12-11 | All acceptance criteria met; see Measurements |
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

Milestone 1, on the build machine (Windows 11), all with every external request refused:

| Target | Engine ready | of which runtime / archives / import | Warm 3×3 solve | Notes |
|---|---|---|---|---|
| Packaged Electron app | 3.5 s | 2.4 s / 0.1 s / 1.0 s | 5 ms | launch to ready 4.3 s; zero external requests attempted |
| Web build, Chromium | 3.9 s | 2.8 s / 0.1 s / 1.0 s | 7 ms | |
| Web build, WebKit | 4.0 s | 2.9 s / 0.1 s / 1.1 s | 20 ms | |

- Before precompiling to bytecode archives: 13.2 s (Chromium) and 14.3 s (WebKit), of which 8.5 s importing SymPy. Do not go back to unpacking wheels.
- Windows installer: 128 MB. Unpacked app: 334 MB. Web build: 24 MB.
- Limits from SPEC M1: ready ≤ 10 s (target 6), warm solve ≤ 500 ms. Both met with margin.

## Environment (build machine, 2026-12-11)

Windows 11; Node 24.20, npm 12; uv 0.12; Python 3.14 (matches Pyodide 314, pinned in `core/.python-version`); WebView2 present; Visual Studio 18 installed. Not installed: Rust, GitHub CLI, pnpm. Remote: `origin` = github.com/theoszpn/SZPMath, branch `v2`.

## Open problems

- `reference/exam_2025.pdf`, cited by the earlier spec, is lost. The four real tests recorded in the digests replace it.
- macOS packages can only be built and smoke-tested through GitHub Actions; nothing can be checked visually on a Mac from this machine.
- The ReactBits licence (MIT + Commons Clause) allows use inside an application but forbids redistributing the components themselves; the author chose to use them with their notice kept next to the copied files.

## Deviations and decisions log

- 2026-12-11 (M1): Pyodide's current release is 314.0.8 on Python 3.14, so the core targets 3.14 (the spec first said 3.13). TypeScript 7, Vite 8, React 19, Electron 45.
- 2026-12-11 (M1): Python code ships as precompiled bytecode archives loaded with zipimport (SPEC §4).
- 2026-12-11 (M1): a CI workflow was added early (`.github/workflows/ci.yml`) to get a macOS signal on the riskiest piece; M11 extends it to build installers.
- 2026-12-11: stack decided in SPEC §4 (Electron instead of Tauri, TypeScript, no SciPy). See SPEC §17 for all departures from the earlier spec.
