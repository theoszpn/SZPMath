# SZPMath v2.0.0 — independent UI/UX audit

Date: 2026-12-23. Build audited: `origin/main` at `ecf366d` (version 2.0.0), web build served locally, Chromium.
Branch with this report and the demos: `claude/audit-2026-12-23-e97ac3` (local only, nothing pushed).

## Method

- **Independence.** The findings below were formed from the running application before reading the "UI/UX pass" sections of `PROGRESS.md`. Those sections were read only afterwards, to mark each finding as *new* or *known*. Three settled decisions were read early because they explain behaviour (SPEC §9.7 keyboard, §9.5 shell): where a finding contradicts one of them, it says so.
- **What was used, as a first-time student would.** All 53 pages, the home page, Glossaire, Statistiques, Réglages, the search, practice mode, the inspector, the formula sheets, export, history, empty and error states, the keyboard alone, both themes, at 1280×680 and 1920×1080.
- **Nielsen's ten heuristics**, scored 0 to 4 with evidence (section 3).
- **WCAG 2.2 AA.** axe-core 4 (npm package, injected offline through Playwright: `tools/axe.mjs`) on every route in both themes, in five states (empty, examples menu, solved example, inspector open, practice after a wrong answer): 57 routes × 2 themes. Plus the two existing tools: `e2e/tools/audit.mjs` (overflow, clipping, console errors; 53 pages + shell, both themes, both sizes, with 1 815 captures) and `e2e/tools/contrast.mjs` (12 screens in both themes).
- **Five student tasks**, walked from a cold start and counted in clicks (section 4), scripted in `tools/walk2.mjs` so they can be replayed.
- **Consistency between modules**: contact sheets of the 53 empty pages (`img/empty-1.png` … `empty-5.png`) and measurements on every page (`tools/measure.mjs`, `tools/verify.mjs`).
- **French wording**: reading the screens, plus a scan of the 5 550 locale strings for plurals, anglicisms and tutoiement.
- **First-run experience**: the application opened with empty storage.
- Severity: **blocker** (a student cannot do the task), **major** (wrong result, or a group of students locked out, or the product's main idea missed), **minor** (friction, inconsistency), **polish**. Cost: **S** under half a day, **M** half a day to two days, **L** more.
- Raw material kept beside this report: `axe-results.json`, `overflow-report.txt`, `measure.txt`, `walkthrough-log.txt`, and the scripts in `tools/`.

**Not judged** (see section 9): the packaged desktop app on Windows and macOS, WebKit rendering, real screen readers, real students, printing of the PDF export.

---

## 1. Summary (one page)

**The application is good, and in places very good.** The explanations are the best part: exact, well paced, in natural French, with the method stated and the alternative mentioned. The skeleton is the same on all 53 pages, the layout holds at 1280×680 and 1920×1080 in both themes (the overflow tool found no clipped or lost element anywhere, and no console error in 1 815 captures), text contrast passes AA everywhere it was measured, search is fast and forgiving, and practice mode gives specific feedback with a guided fallback. **No blocker was found.**

**What holds it back is not the look but six things a student trips on:**

1. **The keyboard is broken on the pages without a text field.** On the home page and Statistiques, `Tab` folds the sidebar instead of moving the focus: a keyboard user cannot enter the page (WCAG 2.1.1). *Major, cost S, demo 1.*
2. **Typed values can be silently misread.** `1 2` in a matrix cell is computed as 2 (a product), with no warning; `1/0` produces a generic "Le calcul n'a pas abouti" card with a useless "Réessayer"; `√2` is refused with a message about "sqrt2", a word the student never typed. *Major, cost S–M, demo 2.*
3. **The main idea of the product is invisible.** Nothing on any page says that highlighted values and underlined words can be clicked. The only mention is one sentence on the first-run home card. *Major, cost S, demo 3.*
4. **A screen reader cannot read the inspectable values.** 938 value buttons without an accessible name across 48 pages, matrix inputs with an invalid ARIA structure on 12 pages (axe-core, critical). *Major, cost M, demo 4.*
5. **The answer is at the bottom of three to five screens.** No outline, no way to jump to the conclusion. *Major for daily use, cost M, demo 5.*
6. **Small things that add up**: the home item is called "Menu", "1 décimales", practice feedback that lands below the fold at 1280×680, shortcuts that exist but are written nowhere, three "Bonus" pages that announce themselves as "Hors programme". *Minor, cost S each, demos 6 to 8.*

**Eight demos were built** on the audit branch, one commit each, with before/after captures in section 7. My recommendation: adopt 1, 2, 4, 6, 7 and 8 as they are (after the review points listed with each), adopt 3 and 5 with changes (they compete for the same space at the top of the explanation), drop none.

**Scores** (0–4): visibility 3 · real-world match 4 · control 3 · consistency 3 · error prevention 2 · recognition 2.5 · efficiency 3 · aesthetics 4 · error recovery 2.5 · help 2. Average 2.9: a polished product whose weak points are all about *telling the student what is possible and what went wrong*.

**Compared with the earlier UI/UX pass** (read afterwards): that pass worked on layout, wrapping, drawings and tables, and it shows: this audit found almost nothing left there. Of the 29 findings here, 26 are new; three touch things the earlier pass knew (the `Tab` trap was mitigated but not closed; segmented labels wrapping; wide tables scrolling).

---

## 2. What works well and should not be changed

- **The explanations.** Numbered steps grouped in phases, the reason for each choice ("le coefficient vaut 1 : on le choisit comme pivot, car il est plus maniable"), the alternative method in a callout, the conclusion in a green box. See `img/pivot-explanation-full.png`, `img/etude-fonction-full.png`.
- **One skeleton for 53 pages.** Input on the left, explanation on the right, the same header (title, star, Explication/Entraînement, Formulaire, Exporter), the same action row. `img/empty-1.png` to `img/empty-5.png` show all of them: a student who has learned one page has learned them all.
- **The main button never leaves the screen.** At 1280×680 it is visible on every page (`measure.txt`: lowest position 656 px of 680), because the action row sticks to the bottom of long forms.
- **The inspector's content.** "D'où vient cette valeur ?" shows the calculation and the step that produced it; a word shows a glossary entry with a short line, the long text and links (`img/inspector-computed-dark.png`).
- **Practice mode.** Specific feedback ("Cette matrice n'est pas échelonnée : chaque ligne doit commencer par plus de zéros que la précédente"), "Reprendre pas à pas" which lets the student apply one row operation at a time (`img/practice-guided.png`), three levels, an end screen with the score.
- **Search.** `Ctrl+K`, accents ignored ("systeme", "ecart type"), results grouped into pages, glossary and formula sheets, `Entrée` opens the first (`img/search-systeme.png`).
- **The home page after some use.** "Reprendre où vous en étiez" and "À travailler ensuite" are exactly what a returning student needs (`img/home-used.png`).
- **History as small matrices** rather than text (`img/history-filled.png`); **pasting a spreadsheet block** into a cell fills the matrix.
- **French typography and notation**: decimal comma, `]−∞ ; −1[`, a space before `:` and `?`, consistent vouvoiement.
- **Dark theme**: complete, including charts and the 2D scene (`img/transformations-dark.png`, `img/tableaux-dark.png`).
- **Contrast**: `e2e/tools/contrast.mjs` reports nothing under AA on the 12 screens tested in both themes; axe-core finds only six placeholder digits on two visual pages.
- **Field-level error messages when they exist**: "« e3 » n'est pas reconnu.", "Cette expression n'est pas complète.", "Remplissez la matrice avant de valider."

---

## 3. Scores per heuristic

| # | Heuristic | Score /4 | Evidence |
|---|---|---|---|
| 1 | Visibility of system status | 3 | Solving is instant and the active page, mode and module are always marked. Missing: no confirmation after an export (F17), nothing shows that a typed value was reinterpreted (F2). |
| 2 | Match with the real world | 4 | Course vocabulary, French notation, the exam's writing ("accolade") offered as an option. |
| 3 | User control and freedom | 3 | `Esc` closes every overlay, "Effacer", history, "Nouvel exercice". Minus: after "Voir la correction" the answer can still be validated (F18); a reload loses the explanation (F17). |
| 4 | Consistency and standards | 3 | Excellent between pages. Minus: `Tab` does not do what `Tab` does everywhere else (F1); "Menu" (F7); Bonus/Hors programme (F15); two sizes of segmented control on one page (F20). |
| 5 | Error prevention | 2 | `1 2` → 2 and `abc` → a·b·c without a word (F2). |
| 6 | Recognition rather than recall | 2.5 | The inspector, the shortcuts and the three icon buttons of a matrix must be discovered (F4, F10). Syntax hints under the Analyse fields are good. |
| 7 | Flexibility and efficiency | 3 | Shortcuts, paste, history, examples, favourites exist; an expert is well served once they know. |
| 8 | Aesthetic and minimalist design | 4 | Calm, legible, one accent colour inside pages. At 1920 the explanation uses half its pane (F11). |
| 9 | Recognise, diagnose, recover from errors | 2.5 | Good field messages, but a crash card for `1/0` and "sqrt2" for `√2` (F3). |
| 10 | Help and documentation | 2 | Glossary (291 terms) and formula sheets are excellent *content* help. There is no help about the application itself: accepted syntax, shortcuts, what the icons do (F10, F19). |

---

## 4. Five student tasks, counted

Counted from the home page, engine ready, at 1280×680. Typing is counted separately from clicks.

| Task | Shortest path | Clicks | Friction met |
|---|---|---|---|
| **A. Solve a system from the course** | Sidebar "Algèbre linéaire" → pill "Pivot de Gauss" → type 12 values (the first cell has the focus, `Tab` moves on) → `Ctrl+Entrée`. Or `Ctrl+K`, "gauss", `Entrée`: no click at all. | **2** (+12 values) | The module card opens "Calcul matriciel", not a list of what the module offers: the student must know that a system is solved under "Pivot de Gauss" (search "systeme" finds it; "resoudre" does not, F13). `Ctrl+Entrée` is written nowhere (F10). |
| **B. Find what a word means** | In an explanation: click the underlined word. Elsewhere: `Ctrl+K`, the word, `Entrée`. | **1** (or 0) | Nothing says underlined words can be clicked (F4). |
| **C. Practise until one wrong answer** | "Entraînement" → fill the matrix → "Valider". | **2** | The verdict lands on the bottom edge of the window and is cut (F9, `img/practice-wrong-1.png`). |
| **D. Find a past exercise** | Home → "Reprendre" (last one). Older: page → history icon → entry. | **1** or **2** (+1 to solve again) | History is an icon without a label, per field, without dates; the input is restored but not solved (F17). No history across pages. |
| **E. Export a solution** | "Exporter" → "Document PDF" or "Image PNG". | **2** | No confirmation in the web build (F17). File named after the page ("Pivot de Gauss.png"): two exports of the same page collide. |

Verdict: every task is short. The friction is in *knowing* the path, not in walking it.

---

## 5. Findings

Each finding: severity · screens · evidence · proposed fix · cost. "New" or "known" refers to the earlier UI/UX pass in `PROGRESS.md`.

### Major

**F1 — `Tab` folds the sidebar instead of moving the focus on pages without a text field.** *Major · home, Statistiques, any page once the focus is lost · partly known (mitigated, not closed).*
Reproduce: open the app, press `Tab`. The sidebar folds; press again, it unfolds; the focus never enters the page (`walkthrough-log.txt`: six presses, focus still on `body`). SPEC §9.7 chose this on purpose and protects pages that have a field (the first field takes the focus), but the home page and Statistiques have none. WCAG 2.1.1 (Keyboard) and 2.4.3 (Focus order) fail there, and it contradicts what `Tab` does in every other program.
![Before: one press of Tab on the home page folds the sidebar](img/home-after-tab.png)
Fix: `Tab` only moves the focus; `Ctrl+B` folds. Cost **S**. → Demo 1.

**F2 — Typed values are silently misread.** *Major · every matrix cell and number field · new.*
`1 2` is read as 1 × 2 = 2; `2 3 4` as 24. The explanation then starts from a system the student did not mean, and nothing says so (`img/pivot-space-product.png`: the cell shows "1 2", the explanation shows 2). A slip of the space bar gives a confident wrong solution. In the same family: `abc` is accepted as the product of three parameters a·b·c, which is by design but equally silent.
![The cell holds "1 2"; the system is solved with 2](img/pivot-space-product.png)
Fix: refuse two numbers separated by a space, with a message on the field; for letters, show how the value was read (see idea I6). Cost **S**. → Demo 2.

**F3 — Two errors answered with the wrong message.** *Major (first), minor (second) · every matrix cell and number field · new.*
`1/0` → the whole pane says "Le calcul n'a pas abouti. Votre saisie est conservée. Vous pouvez réessayer." with a "Réessayer" button that can only fail again. `√2` (the character) → "« sqrt2 » n'est pas reconnu.", a word the student did not type; `sqrt(2)` works.
![1/0 gives a generic failure](img/pivot-division-by-zero.png)
Fix: both become field errors in plain words; `√2` is simply accepted. Cost **S**. → Demo 2.

**F4 — Nothing says that values and words can be clicked.** *Major · all 51 solver pages · new.*
The inspector is the product's signature ("chaque valeur se laisse inspecter d'un clic") and the only place that says so is the welcome card, which disappears after the first visit. On a page: no hint, no tooltip (`title` and `aria-label` are empty on the values), and inside matrices the clickable numbers look like ordinary numbers. A student can use the app for weeks as a static solver.
Fix: a one-line tip above the first explanations, dismissed for good on "Compris" or on the first use of the inspector. Cost **S**. → Demo 3.

**F5 — A screen reader cannot read the inspectable values, and the matrix input has an invalid structure.** *Major · 48 pages (values), 12 pages (matrix input) · new.*
axe-core, all pages, both themes, five states each (`axe-results.json`):
**Status (session 3):** fixed; see demo 4 in section 7 for what remains.

| Rule | WCAG | Impact | Nodes | Pages | What it is |
|---|---|---|---|---|---|
| `button-name` | 4.1.2 | critical | 938 | 48 | Inspectable values in matrices and tables, and practice options that are matrices: buttons with no name |
| `aria-required-children` | 1.3.1 | critical | 128 | 12 | `MatrixInput`: `role="grid"` with inputs as direct children |
| `label-content-name-mismatch` | 2.5.3 | serious | 520 | 52 | Size button shows "3 × 3" but is named "Taille de la matrice"; stepper markers; points of drawings |
| `nested-interactive` | 4.1.2 | serious | 104 | 19 | Clickable values inside the title of a folded sub-step |
| `target-size` | 2.5.8 | serious | 32 | 4 | A few fields and segments 22 px high next to each other |
| `scrollable-region-focusable` | 2.1.1 | serious | 16 | 4 | Wide tables that scroll sideways cannot be scrolled with the keyboard |
| `summary-name` | 4.1.2 | serious | 8 | 1 | `points-critiques`: a folded step without a readable title |
| `color-contrast` | 1.4.3 | serious | 6 | 2 | Placeholder "0" of the coloured cells on `transformations` and `traceur`, light theme |
| `empty-table-header` | best practice | minor | 1 774 | 29 | Corner cells of tables |

The shell pages (home, Glossaire, Statistiques, Réglages) have no violation.
Found while building demo 4, and not reported by axe-core: inspectable values inside formulas and matrix cells are not reachable with the keyboard (WCAG 2.1.1); only those in running text and step titles are.
Fix: names for value buttons, a valid role for the matrix input, the visible text in the name of the size button, and a keyboard path to every value. Cost **M** for the first three rules (shared components, one place each), **M** more for the rest. → Demo 4.

**F6 — The answer is three to five screens down, with no way to jump.** *Major for daily use · all solver pages · new.*
A solved 3×3 system is 2 618 px high at 1280 px wide (3.8 screens of 680), a linear programme 3 438 px (5 screens), a function study 2 919 px. A student who has done the exercise on paper and wants to check the result scrolls through all of it; so does one who wants "Résolution" only. Phases have headings but no outline.
![A whole explanation: the result is the green box at the very bottom](img/pivot-explanation-full.png)
Fix: an outline of the phases at the top of the explanation, the conclusion emphasised. Cost **M**. → Demo 5.

### Minor

**F7 — The home item is called "Menu".** *Minor · sidebar, Escape dialog · new (it is SPEC §9.5's word).* A house icon labelled "Menu" leads to the home page, and the landmark around the sidebar is also called "Menu". "Accueil" is what the icon says and what French applications use. Fix: rename. Cost **S**. → Demo 6.

**F8 — "1 décimales".** *Minor · Réglages · new.* The rounding lists read "1 décimales". Cost **S**. → Demo 6. Related, not verified case by case: 82 locale strings put a number before a plural noun without a singular form (`{{n}} colonnes`, `{{count}} équations`…); most cannot receive 1, some can (a 1×1 system). Worth one pass. Cost **S**.

**F9 — Practice feedback lands below the fold at 1280×680.** *Minor · practice mode on pages whose answer is a matrix or a table · new.* After "Valider" the verdict line is cut by the bottom of the window (`img/practice-wrong-1.png`); the student sees a red word and must scroll to read why. Fix: bring the verdict into view. Cost **S**. → Demo 7.

**F10 — The shortcuts exist and are written nowhere.** *Minor · whole app · new.* `Ctrl+Entrée` (run), `Ctrl+D` (favourite), `Ctrl+B` (sidebar), `Alt+←/→` (back, forward) work; only `Ctrl K` is shown. The main button has no tooltip. Fix: tooltip on the main button, a list in Réglages. Cost **S**. → Demo 8.

**F11 — The inspector covers the text around the value at 1280, while half the pane is empty at 1920.** *Minor · all solver pages · new.* The panel avoids the clicked value itself (as SPEC §9.3 asks) but hides the sentence and the matrix beside it (`img/inspector-covers.png`). At 1920×1080 the explanation column is about 640 px wide in a 1 280 px pane (`img/pivot-1920.png`): the right half is empty and would hold the inspector without covering anything. Fix: on wide windows open the inspector in the free space by default; on narrow ones let the explanation reflow beside it. Cost **M**.
![At 1280 the inspector hides the text it explains](img/inspector-covers.png)

**F12 — A page does not say what it is for, and a module has no overview.** *Minor · all pages, home · new.* A module card opens the module's first page; the ten pills are the only map, and a pill such as "Familles", "Applications", "Qualité" or "Confusion" says little to a student who has not had the chapter yet (18 pages have a shortened pill). Page headers have a title and no sentence. Fix: one line under each title ("Résout un système linéaire par élimination…"), reused in search results and on a module overview. Cost **M** (53 sentences of original wording).
**Status (session 3):** done: one sentence under each title and in the search results, and a module overview reached from a button before the pills.

**F13 — Search knows nouns, not tasks.** *Minor · search · new.* "systeme" finds Pivot de Gauss and Cramer; "resoudre" finds no page (only glossary and formula sheets), nor does "équation" rank Gauss first. Fix: add verbs to the page keywords in the locale ("résoudre", "calculer l'inverse", "tester"). Cost **S**.
**Status (session 3):** done: verbs and everyday words for the 53 pages; `résoudre` puts Pivot de Gauss first.

**F14 — Long page titles are cut in the sidebar.** *Minor · Récents and Favoris · new.* Six titles are truncated with "…" at 240 px ("Régression multiple : méthode matricielle", "Classification bayésienne naïve", "Matrice de confusion et métriques"…; `overflow-report.txt`). Fix: use the short title there, as the pills do, or a tooltip. Cost **S**.

**F15 — Three "Bonus" pages announce themselves as "Hors programme".** *Minor · `inference-regression`, `bayes-naif`, `arbres-decision` · new.* The header tag says "Bonus"; the first callout of the explanation shows the tag "Hors programme" followed by "Ce chapitre est un bonus du cours." (`img/arbres-decision.png`). `CLAUDE.md` gives the two labels different meanings. Fix: the callout takes the page's own label. Cost **S**.

**F16 — `arbres-decision`: four fields named n₁, n₂, n₁, n₂.** *Minor · one page · new.* "Première séparation : les deux fils" shows four identical-looking fields; nothing says where the first child ends. Fix: two labelled groups ("Fils gauche", "Fils droit"). Cost **S**.

**F17 — Small losses of state and feedback.** *Minor · all solver pages · new.* (a) After a reload the input is restored but the explanation is not: one more click. (b) Choosing a history entry restores the input only. (c) The web build gives no sign after an export; the desktop dialog was not judged. (d) Exports are named after the page only. Fix: solve again on restore; a toast "Exporté"; date in the file name. Cost **S** each.

**F18 — After "Voir la correction" the question can still be answered and counted.** *Minor · practice mode · new.* With the correction on screen the field stays editable and "Valider" active (`img/practice-det-end-dark.png`); validating the same wrong answer twice counts two answers (Statistiques showed "2 réponses, 0 %" after one question). The success rate then measures clicks. Fix: lock the question once the correction is shown; ignore an identical resubmission. Cost **S**.
**Status (session 3):** fixed: a corrected question is locked, and an answer already judged is not counted again.

**F19 — No help about the application itself.** *Minor · whole app · new.* Accepted syntax is explained in fragments under some fields ("Écrivez exp( ), ln( ) et sqrt( )"), and not at all for matrix cells (fractions `1/3`, decimals with a comma, parameters, `sqrt(2)` all work). Fix: one "Aide" page: what can be typed, the shortcuts, the three icons, what the inspector is. Cost **M**.

**F20 — Segmented controls: labels on two lines, and two sizes on one page.** *Minor · 5 pages at 1280 · known in part.* "Noyau et image", "Sur un rectangle", "Valeurs et effectifs", "Une valeur (lecture inverse)", "Inégalités (KKT)" wrap inside their segment (`img/segmented-wrap.png`). On `pivot-gauss`, "Méthode" and "Écriture du système" are the same control at two sizes, the small one 22 px high (under the 24 px of WCAG 2.5.8 when targets touch). Fix: one size; shorter labels or a `Select` beyond three long options. Cost **S**.

**F21 — The action row breaks when the main label is long.** *Minor · at least `diagonalisation`, `descente-gradient`, `points-critiques`, `tableaux-graphiques` · known in part.* "Exemples" and "Effacer" drop under the main button (see `img/empty-1.png`, `img/empty-2.png`, `img/empty-3.png`), so the same controls sit in two places depending on the page. The labels also vary in form: "Calculer pas à pas", "Calculer", "Dériver", "Compter", "Construire". Fix: keep the row on one line (shorter labels, or icon-only "Effacer"). Cost **S**.

### Polish

**F22 — The empty-state sentence is typed letter by letter at every visit.** It respects "reduce motion", but for everyone else the sentence "Saisissez vos données à gauche, ou partez d'un exemple." is unreadable for about two seconds on each of the 53 pages, every time. Fix: type it once per session, or not at all. Cost **S**.

**F23 — Home, first run.** The logo and the name appear twice, 30 px apart from the sidebar's; the title "Bienvenue dans SZPMath" touches its paragraph; the seventh module card is under the fold at 1280×680 (`img/home-first-run.png`). "Ouvrir une première page" does not say which page. Cost **S**.

**F24 — Pie chart in the dark theme.** Four slices in four close blues, told apart by outside labels only (`img/tableaux-dark.png`). Cost **S**.

**F25 — Glossary list.** Two entries share the title "Changement de variable" with nothing to tell them apart in the list; 291 terms in one alphabetical column without letter marks. Cost **S**.

**F26 — "Tracer la courbe" points to nothing nearby.** On `etude-fonction` the last step says "La courbe, avec les points où la dérivée s'annule…" while the drawing is pinned at the top, five screens above (`img/etude-fonction-full.png`). Fix: "voir le graphique en haut", or a link. Cost **S**.

**F27 — `denombrement` has no clickable word.** The only solver page whose explanation contains no glossary link (`overflow-report.txt`), against rule 3 of `CLAUDE.md`. Cost **S**.

**F28 — Wide tables scroll sideways inside the explanation** on 14 pages at 1280 and 7 at 1920 (regression tables above all). It is handled (they scroll, nothing is cut) but the scroll area cannot be reached with the keyboard (see F5). Known. Cost **M**.

**F29 — Icon buttons of a matrix** (history, copy, paste) have tooltips and names but no visible label; fine for experts, opaque on day one. Covered by the help page of F19.

---

## 6. The ten most valuable changes

Ranked by benefit to a student against cost.

| Rank | Change | Finding | Benefit | Cost | Demo |
|---|---|---|---|---|---|
| 1 | Refuse `1 2`, name division by zero, accept `√2` | F2, F3 | No more confident wrong solutions | S | 2 |
| 2 | Say that values and words can be clicked | F4 | Every student meets the inspector | S | 3 |
| 3 | `Tab` only moves the focus | F1 | Keyboard users can use the home page | S | 1 |
| 4 | Outline of the phases, jump to the conclusion | F6 | Checking a result takes one click | M | 5 |
| 5 | Bring practice feedback into view | F9 | The verdict is read, not hunted | S | 7 |
| 6 | Names for value buttons, valid matrix roles | F5 | The app becomes usable with a screen reader | M | 4 |
| 7 | Show the shortcuts | F10 | Faster daily use | S | 8 |
| 8 | "Accueil", "1 décimale", Bonus label | F7, F8, F15 | Removes small doubts | S | 6 (first two) |
| 9 | Lock a question once corrected; ignore identical resubmissions (**done**) | F18 | Statistics that mean something | S | — |
| 10 | One sentence per page, verbs in search (**done**) | F12, F13 | Students find the right page without knowing its name | M | — |

---

## 7. The demos

Eight demos, one commit each on `claude/audit-2026-12-23-e97ac3`. "Before" is the released build, "after" the demo build; same script for both (`tools/demos.mjs`). Each respects `CLAUDE.md` (strings in the locale, tokens only, shared components changed in one place); where SPEC described the old behaviour it was changed in the same commit.

### Demo 1 — `Tab` only moves the focus (F1) · commit `f2b2f4e`

![Demo 1](img/pair-d1.png)
- **What changed.** `Tab` never folds the sidebar; with nothing focused it goes to the first control. `Ctrl+B` still folds. SPEC §9.7 and the shell test were updated. After: one press of `Tab` on the home page puts the focus on "Ouvrir une première page".
- **To finish properly.** Decide whether the first `Tab` should land in the page (as now, the sidebar being after it in the order) or in the sidebar; add a "skip to content" link if the latter. Half a day.
- **Risks.** It reverses a decision recorded in SPEC §9.7; if folding with `Tab` was a personal habit of the author, it is lost (`Ctrl+B` remains).
- **Recommendation: adopt.**

**Finished (same day).** Nothing added: the first `Tab` lands in the page content, as decided, and no test showed a gap.

### Demo 2 — Typed values: no silent product, division by zero named, `√2` accepted (F2, F3) · commit `38c4fc9`

![Demo 2, "1 2"](img/pair-d2-space.png)
![Demo 2, "1/0"](img/pair-d2-zero.png)
![Demo 2, "√2"](img/pair-d2-sqrt.png)
- **What changed.** In the core parser: two numbers separated only by a space raise a field error ("Deux nombres sont séparés par un espace…"); `2 x`, `2x` and `3 sqrt(2)` still work. A division by zero (`1/0`, `x/0`, `1/(2-2)`) is a field error, "La division par zéro n'est pas possible.", instead of a failed calculation. `√2`, `√(2)`, `√x`, `3√2` are square roots. Core tests added. Found on the way and fixed: `sqrt(1,5)` went through a float, against the exact-values rule.
- **To finish properly.** The same check on the expression fields of Analyse (where `2 3` is just as unlikely to be meant); review every `InvalidInput` message for words the student did not type. One day.
- **Risks.** A student who really typed `2 3` for 6 is now refused; I think that is the right side to err on. `1 000` (a thousands space) is refused too: either accept that one form or say so in the message. The parser is shared by all pages: the full core suite must stay green (it is, see section 8).
- **Recommendation: adopt.**

**Finished (same day), commit `469b565`.** The Analyse fields go through the same parser and are now tested against spaced numbers (function, point, bounds). `1 000` stays refused and the message says that thousands are typed without a space. An error can no longer name a word that was not typed (`x√2` said "xsqrt", `πx` said "pix"); a radical whose reach is unclear (`√ab`) asks for parentheses.

### Demo 3 — A tip says that values and words can be clicked (F4) · commit `fe126d8`

![Demo 3, light](img/pair-d3.png)
![Demo 3, dark](img/pair-d3-dark.png)
- **What changed.** A one-line tip above the explanation, with "Compris". It disappears for good when dismissed or once the inspector has been opened. Not shown in practice mode nor in exports (hidden by the print state; no test asserts it yet).
- **To finish properly.** It costs about 60 px at the top of every explanation until dismissed, and stacks with the outline of demo 5. Better: show it once, on the first explanation only, or anchor it as a small bubble on the first clickable value. Also give value buttons a tooltip. One day.
- **Risks.** When it disappears on the first use of the inspector the text below moves up by its height. It also shows above the readout of the two visual pages. A tip is read once and forgotten; the lasting fix is to make clickable values *look* clickable inside matrices (today only values in running text have a tinted background).
- **Recommendation: adopt with changes** (once only, and merge its space with demo 5).
- **Outcome (2026-12-23): replaced by the guided tour below.** The tip, its state and its tests are removed from the branch.

### Guided tour on first launch (F4, F10) · replaces demo 3

![The tour: welcome and nine steps, light and dark](img/tour/contact-sheet.png)
- **What was built.** On the first launch a welcome offers `Faire la visite` or `Passer`. The tour opens Pivot de Gauss with a built-in example solved and highlights real elements one at a time, each with a short bubble (step count, `Passer la visite`, `Précédent`, `Suivant`): a value, which it really clicks so the inspector opens; a key word and its glossary entry; practice mode, really switched on; the examples; the history; the formula sheet; the export; the search with Ctrl+K; Réglages, where the shortcuts are listed. `Revoir la visite` in Réglages replays it and `Tout effacer` resets it. Captures of each step in both themes are in `img/tour/`.
- **What replaced demo 3.** Nothing is written above the explanations any more: the tip of commit `fe126d8`, its "Compris" state and its strings are gone, and no per-page hint was added. The 60 px it cost and its stacking with the outline of demo 5 go with it.
- **How it behaves.** `Échap` leaves it at any step, before the inspector or the "Retour à l'accueil ?" dialog; the page behind cannot be clicked; `Tab` stays in the bubble and the arrows change step; the focus moves to the bubble and comes back; reduced motion removes its fade; the highlighted element is scrolled into view and the bubble never covers it nor leaves the window (tested at 1280×680 and 1920×1080; both themes checked on the captures).
- **Open points.** (1) Users who already have data from v2.0.0 are offered the tour once too; say if they should not be. (2) The first clickable value is a coefficient of the statement, so the inspector shows "vient de l'énoncé" rather than a computation; pointing at a computed value needs a marker the trace renderer does not expose yet. (3) The tour replaces what was typed on the Gauss page. (4) The lasting fix named under demo 3 still stands: values inside matrices do not look clickable. (5) Not run in WebKit, in the packaged app or with a real screen reader.

### Demo 4 — Names and roles for assistive technology (F5) · commits `1dcf614`, `91ac760`

No visible change, by design. Measured with axe-core on four pages (`pivot-gauss`, `inverse`, `etude-fonction`, `tableaux-graphiques`), both themes, five states:

| Rule | Before | After |
|---|---|---|
| `button-name` (critical) | 56 | **0** |
| `aria-required-children` (critical) | 34 | 12 |
| `label-content-name-mismatch` (serious) | 58 | 38 |
| `nested-interactive` (serious) | 20 | 20 |
| `empty-table-header` (minor) | 68 | 68 |

- **What changed.** Every inspectable value has a name (its value and a hint); the matrix input is a named group of labelled cells; the size button's name contains what it shows.
- **Not done.** Values inside the title of a folded sub-step (`nested-interactive`) were left clickable: making them inert removed the only keyboard way to inspect them. This uncovered a larger gap that axe-core does not report: **inspectable values inside formulas and matrix cells cannot be reached with the keyboard at all** (only the ones in running text and in step titles can). I rate it major and add it to F5.
- **To finish properly.** Keyboard access to every inspectable value; the remaining `aria-required-children`, the stepper markers and drawing points (`label-content-name-mismatch`), values inside folded-step titles, keyboard access to wide tables, corner cells. Then a real test with NVDA and VoiceOver: axe finds structure errors, not whether the reading order of a matrix makes sense. Two to three days.
- **Risks.** The spoken form of a value comes from a small LaTeX-to-text converter: unusual notation may be read as command names. Tests that select by accessible name; long names make a screen reader verbose inside a 4×5 matrix (the hint could be said once per matrix).
- **Recommendation: adopt**, then finish the list.

### Demo 4 finished, and items 9 and 10 (session 3)

**Keyboard.** Every value that opens the inspector can now be reached and opened without a mouse. To keep the number of `Tab` stops low:

- a value written in a sentence stays a button of its own;
- a matrix is **one** stop: arrows, `Home` and `End` move between cells, `Entrée` or `Espace` opens. The hint is said once, in the name of the matrix;
- a formula, and the title of a folded step, is **one** stop for all its values: buttons hidden from view, the value pointed at ringed where it is written;
- opened from the keyboard, the inspector takes the focus; `Échap` gives it back.

Recorded in SPEC §9.7.

**axe-core on all 57 routes, both themes, five states** (`axe-results.json` before, `axe-results-after.json` after; the scan now asks for reduced motion, so that no fade is measured halfway):

| Rule | Before (nodes / pages) | After |
|---|---|---|
| `button-name` (critical) | 938 / 48 | **0** |
| `aria-required-children` (critical) | 128 / 12 | **0** |
| `label-content-name-mismatch` (serious) | 520 / 52 | 24 / 5 |
| `nested-interactive` (serious) | 104 / 19 | **0** |
| `target-size` (serious) | 32 / 4 | 16 / 2 |
| `scrollable-region-focusable` (serious) | 16 / 4 | **0** |
| `summary-name` (serious) | 8 / 1 | **0** |
| `color-contrast` (serious) | 6 / 2 | **0** |
| `empty-table-header` (minor) | 1 774 / 29 | **0** |

The two remainders are left on purpose:

- `label-content-name-mismatch`: a value such as `x³ − x² − 4/x` is drawn in two dimensions and named `x^3 - x^2 - 4/x` in one line. No plain-text name can contain the drawn glyphs in their order; WCAG 2.5.3 is about saying the visible label to voice control, which has no form for a fraction.
- `target-size`: the fields reported are whole (28 px high); at the moment of the scan the sticky row of buttons lies over their lower part. Scrolling shows them.

**Visible changes that came with it.** Points of drawings are named `M1` as drawn (not `M_1`); two inks of the transformation page are a little darker in the light theme (contrast).

**Practice (F18).** After `Voir la correction` the answer and `Valider` are locked. An answer already judged for a question shows its verdict again and is not counted (spaces and the order of ticked options aside).

**Finding pages (F12, F13).** A sentence under each title (`purpose.json`), the same in the search results, verbs and everyday words in `search.json`, and a module overview (`#/m/<module>/apercu`) behind the button before the pills. Choosing a module still opens a page, as before.

![The sentence under the title and in the search results](img/after/find-final.png)

(The capture was taken before the sentence in the results was made to wrap; it is no longer cut.)

**Not done, not verified.** No screen reader was run: axe checks structure, not what is heard. WebKit and the packaged app were not run.

**To try with NVDA** (15 minutes, Chrome or the app, page Pivot de Gauss, first example):

1. `Tab` into the explanation: is a matrix announced with its size and the hint once, then each cell with only its value?
2. Arrows in the matrix: NVDA may need focus mode (`NVDA+Espace`). Do row and column make sense?
3. `Entrée` on a cell: is the inspector read? Does `Échap` come back to the same cell?
4. On a formula: is the formula itself read (with MathCAT or not), then the group of values, understandably?
5. On Déterminant, the title of a folded step: are the values before the title confusing?
6. A table (Tableaux et graphiques): are the headings read once, not twice?

### Demo 5 — An outline at the top of the explanation (F6) · commits `8434727`, `6d24388`, `b9022b7`, `ccab5c7`

![Demo 5, light](img/pair-d5.png)
![Demo 5, dark](img/pair-d5-dark.png)
![Demo 5 on a page with a pinned drawing](img/pair-d5-graph.png)
After a click on "Conclusion":
![Demo 5, after the jump](img/d5-after-jump.png)
- **What changed.** The phase titles appear as a row of small links at the top of the explanation ("Échelonnement · Résolution · Conclusion"), the last one emphasised; a click scrolls to the phase. It stays at the top while the explanation scrolls, except above a pinned drawing, where it scrolls away. Hidden in exports, in practice mode and on the two visual pages.
- **To finish properly.** Mark the phase currently in view; decide its place on pages with a pinned drawing; consider showing the *result itself* at the top ("x₁ = 33/25, …") rather than a link to it, which is what a student checking an answer wants. Two days.
- **Risks.** With the tip of demo 3 it pushes the first line of the explanation 115 px down at 1280×680, and on pages with a pinned drawing the first sentence then starts below the middle of the window. Because things land lower, two existing tests found the inspector over the word they wanted to click and now open it from the keyboard: the placement of the inspector deserves a look by hand. A click during the half-second fade-in scrolls but does not move the focus. Long phase titles on some pages may wrap.
- **Recommendation: adopt with changes** (keep it to one compact line; try the result-first variant).

**Finished (same day), commit `eb832f5`.** The result is stated first: the `result` blocks of the conclusion, with a formula written right under one. Every page with an outline has one, so no page shows the outline alone; `traceur` and `transformations` (visual pages) show neither, as before. The outline is one line that scrolls sideways and marks the part being read. On pages with a pinned drawing, result and outline are above the drawing and scroll away with the text; beside it (wide windows) they keep to the text column, the outline staying in view. The inspector now moves beside what was clicked when it fits neither below nor above, anchors on the whole value, and no longer measures itself mid-animation; checked on four pages, up to five clicks each, nothing covered. One sentence that said "ci-dessus" (Modélisation) was reworded.

![The result at the top](img/after/d5-outline-final.light.png)
![The same, dark](img/after/d5-outline-final.dark.png)
![With a drawing](img/after/d5-outline-graph-final.light.png)
![With a drawing, dark](img/after/d5-outline-graph-final.dark.png)
![After a click on Conclusion](img/after/d5-outline-jump-final.light.png)
![After a click on Conclusion, dark](img/after/d5-outline-jump-final.dark.png)

**Still open:** the result box is 85 to 150 px tall (more where a page has several results: `convexite` has five sentences), so the explanation starts that much lower.

### Demo 6 — "Accueil" and "1 décimale" (F7, F8) · commit `298f1cd`

![Demo 6, sidebar](img/pair-d6-sidebar.png)
![Demo 6, settings (also shows demo 8)](img/pair-d6-settings.png)
- **What changed.** The home item, the Escape dialog and its button say "Accueil" (the navigation landmark keeps its name "Menu"); the rounding list says "1 décimale". SPEC and tests updated.
- **To finish properly.** The pass over the 82 count-plus-plural strings (F8). Half a day.
- **Risks.** None beyond habit.
- **Recommendation: adopt.**

**Finished (same day), commit `837d561`.** Counts that can be 1 or 0 now agree with their nouns (denombrement, matrice-confusion, lois-discretes, modelisation, tableaux-graphiques, and a few degrees of freedom, columns and vectors), with a new template form `{{k|objet|objets}}` for sentences holding several counts (SPEC §6). Strings whose counts cannot go below two were left. F15: the note on the three bonus pages is labelled "Bonus".

**Still open:** by the same rule 1,5 is singular ("1,5 appel"); the list of strings was found by pattern and judged from the solvers' bounds, not by trying every input.

### Demo 7 — The verdict comes into view (F9) · commit `755167a`

![Demo 7, light](img/pair-d7.png)
![Demo 7, dark](img/pair-d7-dark.png)
- **What changed.** After "Valider" the practice pane scrolls just enough to show the whole verdict, smoothly unless motion is reduced, and the verdict is announced by a live region that stays in place.
- **To finish properly.** The statement ("Énoncé") scrolls out of view when the answer is tall; a compact statement that sticks would be better. One day.
- **Risks.** Automatic scrolling can disorient; it only moves when the verdict is not fully visible.
- **Recommendation: adopt.**

**Finished (same day), commit `287506c`.** The statement stays at the top of the practice pane, with small matrices, and scrolls inside its own height (a third of the window) when it is long.

![Practice, light](img/after/d7-feedback-final.light.png)
![Practice, dark](img/after/d7-feedback-final.dark.png)

### Demo 8 — The shortcuts are shown (F10) · commit `ed01c55`

![Demo 8, settings in the dark theme](img/pair-d6-settings-dark.png)
- **What changed.** The main button has a tooltip with its shortcut (no visible change at rest: a visible key hint made the action row wrap at 1280 px, see `img/pair-d8.png`); Réglages has a "Raccourcis clavier" section.
- **To finish properly.** The search box still shows "Ctrl K" on macOS (as before; not tried on a Mac). Réglages is not where one looks for help: move the list to the help page of F19, and show the key next to the main button on wide windows. Half a day.
- **Risks.** None.
- **Recommendation: adopt.**

**Finished (same day), commit `9ea7f30`.** "Ctrl ↵" (⌘ on macOS) is written beside the main button from a 1600 px window, and the search box uses the platform's key. The form column was 360 px at every window width, with no room for it: on wide windows it now starts at 440 px, as data pages already do (a width the student has set is kept). The list stays in Réglages.

![Wide window, light](img/after/d8-wide-final.light.png)
![Wide window, dark](img/after/d8-wide-final.dark.png)

**Still open:** not tried on a Mac.

---

## 8. Checks run on the branch

- `npm run test`: green (1 335 core tests, ruff, type check, the three lints, 41 unit tests).
- Web tests, Chromium, against the demo build: the 13 test files the demos touched plus `web.shell` and `web.determinant`: 119 passed, 0 failed.
- Whole Chromium web suite against the demo build: 389 passed, 0 failed (24 minutes).
- Not run: WebKit, the packaged desktop app.

After demos 1, 2, 5, 6, 7 and 8 were finished (session 2): `npm run test` green (1 359 core tests, ruff, type check, the three lints, 48 unit tests). Whole Chromium web suite: 398 passed, 2 failed (a test id used twice; the inspector left open over an answer button in practice), both fixed in the next commit and their test files rerun with three others, 55 passed; the whole suite was not run again. WebKit and the packaged app were not run.

After session 3 (demo 4, items 9 and 10): `npm run test` green (1 359 core tests, ruff, type check, the three lints, 52 unit tests). Whole Chromium web suite, run once: 403 passed, 3 failed (two tests used the old point name `M_1`; a 2 px sideways overflow caused by the new hidden buttons). Fixed; the three files and nine others, `web.shell` among them, rerun: 106 passed. A last fix (a blank column heading) was checked with its own page's tests and axe. The whole suite was not run a second time. WebKit and the packaged app were not run.

---

## 9. What could not be judged

- **The packaged desktop app** (Windows and macOS): window chrome, save dialogs of the export, the update notice, `Cmd` shortcuts. Only the web build in Chromium was used. WebKit was not captured in this audit.
- **Real screen readers.** axe-core checks structure; nobody listened to NVDA or VoiceOver reading a matrix, and they still have not after the fixes (a short NVDA checklist is in section 7).
- **Real students.** Every "a student would…" here is an expert's guess from heuristics. Five students for thirty minutes each would confirm or reorder the top ten; F4 and F6 are the two I would test first.
- **The PDF export on paper**, and the PNG beyond its file name.
- **Performance on a slow machine**: the engine was ready in about four seconds here.
- **Mathematical correctness** of the explanations: outside the scope; nothing looked wrong in what was read.

---

## 10. Ideas for features (not defects)

- **I1 — Result first.** A one-line result at the top of each explanation ("Unique solution : x₁ = 33/25, x₂ = 2/25, x₃ = −7/25"), the steps below. Stronger than the outline of demo 5.
- **I2 — "Check my answer".** In Explication mode, a field where the student types their own result and is told right or wrong before reading anything: the shortest useful loop for someone who has done the exercise on paper.
- **I3 — Module overview.** A page per module listing its pages with one sentence each and the student's progress, instead of landing on the first page.
- **I4 — A history across pages** on the home page ("Vos derniers exercices"), with dates, each reopening solved.
- **I5 — Step-by-step reveal.** A "une étape à la fois" switch that unfolds the explanation one step per key press, for students who want to try each step before reading it. Halfway between Explication and Entraînement.
- **I6 — "Lu comme…"** under a field whenever the value read differs from what was typed (`abc` → a·b·c, `2,5` → 5/2), as the Analyse fields already do with their preview.
- **I7 — Exam sheet export.** The formula sheet and the student's weak notions on one printable page.
- **I8 — Practice from Statistiques.** A button "Travailler cette notion" on each line of "Notions à revoir" that opens the right page in practice mode.
- **I9 — An "Aide" page** (F19) that doubles as a tour on first run.
