# SZPMath v2 — rules for working in this repository

SZPMath is an offline desktop app (Windows and macOS) that helps students learn the mathematics of their courses through inspectable, practisable step-by-step explanations. The interface is in French. The author will not read the code.

**Start of every session:** read this file, then `PROGRESS.md`, then only the sections of `SPEC.md` needed for the next action. `SPEC.md` is the authority; if it must change, change it in the same commit as the code.

## Architectural rules that must never be broken

1. **Solvers return data, never text.** A solver returns a `Trace` (SPEC §6). No solver contains user-facing strings, HTML or presentation logic. No renderer contains mathematical logic.
2. **Solvers are pure functions** of their input and options. A trace can be generated from any valid state.
3. **Every displayed value has provenance** (`producedBy`), and every key word in an explanation is a glossary concept with an entry.
4. **Exact mathematics only.** Values are SymPy objects in the core and serialised exactly; never floats, never compared as strings. Approximations are produced by the core's rounding layer.
5. **The UI talks to the engine only through the versioned worker protocol.** Nothing else crosses.
6. **No user-facing text in code.** Every string is a key in `app/locales/fr/`. This includes every word of every explanation.
7. **No raw design values outside `app/src/design/tokens.css`.** No hex colour, pixel size or duration in a component.
8. **One shared component for each job.** One matrix input, one matrix display, one data table input. Pages are assembled from `app/src/components/` and never fork a component.
9. **Fully offline.** Everything is bundled. The only network request the app may make is the optional update check.
10. **Adding a page touches only what the page contract lists** (SPEC §7). If a page needs something shared to change, that is a deliberate change to the shared layer, reviewed as such.

## Content rules

- `reference/courses/`, `reference/digests/` and `reference/fixtures/` are git-ignored and must never be committed. The repository is public.
- The digests in `reference/digests/` are the source of truth for course content. Read the section you need, not the whole file. Do not re-read `reference/courses/` unless a digest is missing something.
- App texts, glossary entries and built-in examples are original wording and original data. Never copy the teachers' wording or their exercise data into the app or into committed tests.
- Explanations follow the methods and conventions in SPEC §11. Where the digest and SPEC §11 are silent, follow the digest and record the choice in `PROGRESS.md`.
- Content outside the course carries the label "Hors programme"; bonus chapters carry "Bonus".
- `reference/v1/` is read for mathematics and pedagogy only. No v1 code is reused.

## Process rules

- **Models:** never above Fable 5.2 at high effort, for the main session or any subagent. Use a cheaper model for subagents building pages from the template; keep the main session for architecture, the shell, the template page and reviews.
- **Tokens:** be economical. Prefer text assertions to screenshots; view images only for visual judgments; do not re-read files just written; give subagents the exact sections they need.
- **Milestones** (SPEC §14) end with all checks green, `PROGRESS.md` updated, a commit and a push to `origin v2`.
- **M1 is a hard stop if it fails. M2 ends with a planned stop:** show the gallery and wait for the author's approval before building any page.
- **`PROGRESS.md`** is updated at every commit: what is done, what is next, measurements, open problems, deviations.
- **Tools:** npm packages may be installed freely. Ask the author once before installing any toolchain beyond Node and uv-managed Python.
- Languages: code, comments, commit messages, `SPEC.md`, `CLAUDE.md`, `PROGRESS.md` in English; everything the user sees in French.

## Commands

Run from the repository root.

| Command | What it does |
|---|---|
| `npm install` then `npm run setup` | Install dependencies; vendor Pyodide and build the bytecode archives (`app/public/pyodide`, `app/public/py`). Needed once, and again when Pyodide or SymPy versions change |
| `npm run core:test` | Core tests, natively (pytest through uv) |
| `npm run core:build` | Rebuild `core.zip` after changing Python code (also run by `dev` and `build`) |
| `npm run typecheck` | TypeScript, app and desktop |
| `npm run lint` | `lint-tokens`, `lint-i18n` and `lint-concepts` |
| `npm run unit` | Unit tests of the UI helpers (Vitest, `app/tests/`) |
| `npm run core:lint` | ruff on the core |
| `npm run test` | Core tests, ruff, type check, lints and unit tests |
| `npm run dev` | Web app in the browser with hot reload |
| `npm run build` | Production web build in `app/dist` |
| `npm run pack -w desktop` | Package the desktop app unpacked (`desktop/release/win-unpacked`); needs a fresh `npm run build` |
| `npm run dist -w desktop` | Build the installer |
| `npm run e2e:desktop` | End-to-end tests against the **packaged** app (run `build` and `pack` first) |
| `npm run e2e:web` | End-to-end tests of the web build in Chromium and WebKit (starts `vite preview` itself) |
| `npm run gallery` | Re-capture `docs/gallery/` (both themes); needs `npm run preview -w app` running. The gallery is the route `#/galerie` |
| `node e2e/tools/shot.mjs <dir> name=route[@dark][@rail][@WxH]` | Ad-hoc screenshots for visual review (routes without a leading slash: Git Bash rewrites them otherwise) |

Notes: after changing Python code, run `npm run build` (not only `-w app`) so `core.zip` is rebuilt. npm 12 blocks install scripts by default, which is fine for this project. Playwright empties `e2e/test-results` at each run; measurements go to `e2e/measurements`. The desktop shell refuses every request that is not `app://`, and tests assert that none was attempted.

## How to add a page

Written from building `pivot-gauss`, the template. Read its files first: `core/szpmath_core/solvers/algebre/pivot_gauss.py`, `core/tests/test_pivot_gauss.py`, `app/src/pages/algebre/pivot-gauss/`, `e2e/tests/web.gauss.spec.ts`. The contract is SPEC §7; the trace and sentence formats are SPEC §6.

Solvers, pages, strings, glossary files and formula sheets are found from their folders. The only shared file a page edits is its line in the registry.

1. **Read** the digest section for the page, its entry in SPEC §12 and the conventions in SPEC §11.
2. **Solver** `core/szpmath_core/solvers/<module>/<page>.py`:
   - parse the input with `szpmath_core.parsing`; a bad field raises `InvalidInput(key, field="matrix.2.3")`;
   - build a `Trace` (`trace/model.py`): phases, numbered top-level steps with a title, children for the detail of a step;
   - every number shown is a `trace.value(...)` with a role, the step that produced it and, when computed, its `derivation`; refer to it in LaTeX with `trace.ref(id)` and in sentences with `val(id)`;
   - sentences are `text("key", name=tex(...) | val(...) | plain(...))`; never a French word, never HTML;
   - state the method used and mention the accepted alternative in a `callout`; a mathematical dead end is a result with an explanation, not an error;
   - fill `summary` (machine-readable result) and `questions` (three or four checkpoints, each with the `stepId` that corrects it);
   - register with `@register`, `@register_check`, `@register_generate`. `check` compares SymPy objects, accepts every valid alternative with a note, and takes the state it applies to in `context`.
3. **Core tests** `core/tests/test_<page>.py`: `assert_valid_trace` on every case (schema, provenance, every key present in the locale); invariants; a hypothesis cross-check against SymPy's direct result; the step kinds of a few original examples; `check` accepts the reference answer and a valid alternative; `generate` is reproducible and solvable at the three levels. Test data is original, never the teachers'.
4. **Strings** in `app/locales/fr/` (the module's file, or a new file: every file there is loaded). Templates use `{{name}}`, `[[shown text|concept-id]]`, `<key>.one` for the singular, and `<prompt key>.short` for a question's title in the stepper.
5. **Content**: a glossary entry for every concept linked or attached to a step (`app/content/fr/glossary/`), two to four built-in examples (`app/content/fr/examples/<page>.json`), a formula sheet when the page has reference formulas (`app/content/fr/formulas/<page>.json`).
6. **Page** `app/src/pages/<module>/<page>/index.tsx`, default export, same structure as the template: `usePageState` for the input, `useSolve`, `useInspector`, `useFormulaSheet`, then `PageHeader` and `PageBody` with the form on the left and `Explanation` or `Practice` on the right. Use the input layout classes of `app/src/trace/Trace.module.css`. Record solved inputs with `addHistory`; wire copy, paste and export as the template does. Only shared components; if one is missing or must change, stop: that is a change to the shared layer, made and reviewed by the main session.
7. **Registry**: add `{ ready: true }` to the page's line in `app/src/curriculum/registry.ts`.
8. **End-to-end test** `e2e/tests/web.<page>.spec.ts`: an example solved, the inspector on a value and on a key word, one practice run including a wrong answer, an invalid input.
9. **Check**: `npm run test`, then `npm run build`, then `npm run e2e:web`. Capture the page in both themes into `docs/pages/` and look at it.

What went wrong the first time, so it does not again:
- The preview server serves `app/dist`: rebuild before running end-to-end tests or taking screenshots, or they test the old build.
- Accessible names are user-facing text: `aria-label` values come from the locale too.
- Practice answers have fixed shapes: `{matrix}`, `{selected}`, `{choice}`, `{values}`, `{text}`. Options carry `data-option` for tests.
- A wide matrix entry needs no CSS: `MatrixDisplay` sizes its columns from the entries.
- A new block type is not a page change: it touches the schema, `protocol.ts` and `BlockView`, and SPEC §6.3.
