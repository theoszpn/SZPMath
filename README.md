# SZPMath

**English** | [Français](./README.fr.md)

SZPMath is an offline desktop app, for Windows and macOS, that helps students learn the mathematics of their courses. You type an exercise; the app writes the full solution step by step, the way it is done by hand, and lets you inspect it: click any value to see where it comes from, click any key word to read its definition. Then switch to practice mode and redo the path yourself.

The interface is in French.

![The home page](docs/screenshots/home-light.png)

## What it does

- **Step-by-step explanations.** Every page states the method it uses, shows every intermediate step, and names the accepted alternative when there is one. Results are exact (fractions, roots, parameters), never rounded behind your back.
- **An inspector on every value.** Click a number in an explanation: the app shows the step and the computation that produced it.
- **A glossary of every key word.** Each term used in an explanation has an entry with a definition, a worked example, related terms and the pages that use it.
- **Practice mode.** Checkpoint questions on your own exercise or on a generated one, at three levels. A wrong answer is taken apart step by step; any mathematically valid answer is accepted.
- **Formula sheets, history, export.** Reference formulas behind a button, the history of what you typed, copy and paste to and from a spreadsheet, export of an explanation to PDF or PNG.
- **Statistics.** Success rate per module and per page, weakest notions, activity over the last weeks. Stored on your computer only.
- **Fully offline.** The computing engine (SymPy, running in the app) is bundled. Nothing you type leaves your computer. The only connection the desktop app ever makes is an optional check for a newer version, once a day at most, which can be turned off in the settings.

| | |
|---|---|
| ![Pivot de Gauss](docs/screenshots/pivot-gauss-light.png) | ![Étude de fonction](docs/screenshots/etude-fonction-dark.png) |
| ![Programmation linéaire](docs/screenshots/programmation-lineaire-light.png) | ![Lois continues](docs/screenshots/lois-continues-dark.png) |
| ![Statistiques](docs/screenshots/statistiques-light.png) | ![Glossaire](docs/screenshots/glossaire-dark.png) |

## Contents: 7 modules, 53 pages

| Module | Pages |
|---|---|
| **Algèbre linéaire** (10) | Calcul matriciel, Pivot de Gauss, Déterminant, Inverse, Cramer, Sous-espaces vectoriels, Familles de vecteurs, Applications linéaires, Diagonalisation, Transformations 2D / 3D |
| **Analyse** (10) | Traceur de courbes, Dérivation, Étude de fonction, Convexité, Limites, Continuité, Intégrales, Descente de gradient, Plusieurs variables, Points critiques |
| **Statistique descriptive** (5) | Tableaux et graphiques, Tendance centrale, Dispersion, Forme, Corrélation et régression |
| **Probabilités** (6) | Dénombrement, Variable aléatoire discrète, Lois discrètes, Lois continues, Khi-deux / Student / Fisher, Moyenne d'échantillon |
| **Statistique inférentielle** (7) | Estimation, Tests de conformité, Deux échantillons, Normalité, Khi-deux d'adéquation, Khi-deux d'indépendance, ANOVA |
| **Optimisation** (6) | Modélisation, Programmation linéaire, Prix fictifs et sensibilité, Optimisation sans contrainte, Descente de gradient à deux variables, Multiplicateurs de Lagrange |
| **Modèles d'apprentissage** (9) | Régression linéaire simple, Régression multiple, Qualité et comparaison de modèles, Inférence en régression, Matrice de confusion et métriques, Régression logistique, Descente de gradient logistique, Classification bayésienne naïve, Arbres de décision |

## Install

Download the latest version from the [releases page](https://github.com/theoszpn/SZPMath/releases/latest).

The app is not signed with a paid developer certificate, so Windows and macOS ask for a confirmation the first time.

### Windows (64-bit)

1. Download `SZPMath-<version>-windows-x64.exe` and open it.
2. Windows SmartScreen may show "Windows protected your PC" (« Windows a protégé votre ordinateur »). Click **More info** (« Informations complémentaires »), then **Run anyway** (« Exécuter quand même »).

The installer needs no administrator rights and adds SZPMath to the Start menu.

### macOS (Apple Silicon: M1 and later)

1. Download `SZPMath-<version>-mac-arm64.dmg`, open it and drag SZPMath into Applications.
2. At the first launch macOS refuses to open the app, because it is not signed by an identified developer. Open **System Settings > Privacy & Security**, scroll down, and click **Open Anyway** next to SZPMath.
3. If macOS says the app is damaged, open the Terminal and run `xattr -cr /Applications/SZPMath.app`, then open the app again.

There is no build for Intel Macs.

### Good to know

- The first computation after launch takes a few seconds, while the computing engine starts.
- Your favourites, history and practice results stay on your computer. **Réglages > Données locales** erases them.

## Build from source

You need [Node.js](https://nodejs.org) 24 and [uv](https://docs.astral.sh/uv/) (which installs the right Python by itself).

```sh
git clone https://github.com/theoszpn/SZPMath.git
cd SZPMath
npm install
npm run setup        # once: vendors Pyodide and SymPy, builds the engine archives
npm run dev          # the app in the browser, with hot reload
```

| Command | What it does |
|---|---|
| `npm run test` | Core tests (pytest), ruff, type check, lints and unit tests |
| `npm run build` | Production web build in `app/dist` |
| `npm run pack -w desktop` | The desktop app, unpacked, in `desktop/release` (after `npm run build`) |
| `npm run dist -w desktop` | The installer for the current system (after `npm run build`) |
| `npm run e2e:web` | End-to-end tests of the web build in Chromium and WebKit |
| `npm run e2e:desktop` | End-to-end tests of the packaged app, offline |

How it is built: a Python core (`core/`, SymPy) computes each solution as data, a *trace* of steps and values with their provenance; a React and TypeScript interface (`app/`) renders that trace and never computes; the core runs inside the app through Pyodide, in a worker; Electron (`desktop/`) wraps the same web build. `SPEC.md` is the full specification and `PROGRESS.md` the state of the work. The core can be called without the interface, JSON in and JSON out: see [`docs/ENGINE_API.md`](docs/ENGINE_API.md).

The first version of SZPMath (Python and PySide6) is kept in `reference/v1/` for reference.

## Licence

[MIT](./LICENSE). The ReactBits components in `app/src/vendor/react-bits/` keep their own licence, included there.
