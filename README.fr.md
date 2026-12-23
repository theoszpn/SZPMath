# SZPMath

[English](./README.md) | **Français**

SZPMath est une application de bureau hors ligne, pour Windows et macOS, qui aide les étudiants à apprendre les mathématiques de leurs cours. Vous saisissez un exercice ; l'application rédige la solution complète, étape par étape, comme on la fait à la main, et vous laisse l'inspecter : un clic sur une valeur montre d'où elle vient, un clic sur un mot clé donne sa définition. Passez ensuite en mode Entraînement pour refaire le chemin vous-même.

![La page d'accueil](docs/screenshots/home-light.png)

## Ce que fait l'application

- **Des explications pas à pas.** Chaque page annonce la méthode utilisée, montre toutes les étapes intermédiaires et signale l'autre méthode acceptée quand il y en a une. Les résultats sont exacts (fractions, racines, paramètres), jamais arrondis à votre insu.
- **Un inspecteur sur chaque valeur.** Cliquez sur un nombre d'une explication : l'application montre l'étape et le calcul qui l'ont produit.
- **Un glossaire de tous les mots clés.** Chaque terme employé dans une explication a sa fiche : définition, exemple traité, termes voisins et pages qui l'utilisent.
- **Un mode Entraînement.** Des questions de contrôle sur votre exercice ou sur un exercice généré, à trois niveaux. Une réponse fausse est reprise pas à pas ; toute réponse mathématiquement valable est acceptée.
- **Formulaires, historique, export.** Les formules de référence derrière un bouton, l'historique de vos saisies, le copier-coller depuis et vers un tableur, l'export d'une explication en PDF ou en PNG.
- **Des statistiques.** Réussite par module et par page, notions à revoir, activité des dernières semaines. Elles restent sur votre ordinateur.
- **Entièrement hors ligne.** Le moteur de calcul (SymPy, exécuté dans l'application) est embarqué. Rien de ce que vous saisissez ne quitte votre ordinateur. La seule connexion que fait l'application de bureau est une vérification facultative de l'existence d'une nouvelle version, une fois par jour au plus, que l'on peut désactiver dans les réglages.

| | |
|---|---|
| ![Pivot de Gauss](docs/screenshots/pivot-gauss-light.png) | ![Étude de fonction](docs/screenshots/etude-fonction-dark.png) |
| ![Programmation linéaire](docs/screenshots/programmation-lineaire-light.png) | ![Lois continues](docs/screenshots/lois-continues-dark.png) |
| ![Statistiques](docs/screenshots/statistiques-light.png) | ![Glossaire](docs/screenshots/glossaire-dark.png) |

## Contenu : 7 modules, 53 pages

| Module | Pages |
|---|---|
| **Algèbre linéaire** (10) | Calcul matriciel, Pivot de Gauss, Déterminant, Inverse, Cramer, Sous-espaces vectoriels, Familles de vecteurs, Applications linéaires, Diagonalisation, Transformations 2D / 3D |
| **Analyse** (10) | Traceur de courbes, Dérivation, Étude de fonction, Convexité, Limites, Continuité, Intégrales, Descente de gradient, Plusieurs variables, Points critiques |
| **Statistique descriptive** (5) | Tableaux et graphiques, Tendance centrale, Dispersion, Forme, Corrélation et régression |
| **Probabilités** (6) | Dénombrement, Variable aléatoire discrète, Lois discrètes, Lois continues, Khi-deux / Student / Fisher, Moyenne d'échantillon |
| **Statistique inférentielle** (7) | Estimation, Tests de conformité, Deux échantillons, Normalité, Khi-deux d'adéquation, Khi-deux d'indépendance, ANOVA |
| **Optimisation** (6) | Modélisation, Programmation linéaire, Prix fictifs et sensibilité, Optimisation sans contrainte, Descente de gradient à deux variables, Multiplicateurs de Lagrange |
| **Modèles d'apprentissage** (9) | Régression linéaire simple, Régression multiple, Qualité et comparaison de modèles, Inférence en régression, Matrice de confusion et métriques, Régression logistique, Descente de gradient logistique, Classification bayésienne naïve, Arbres de décision |

## Installation

Téléchargez la dernière version depuis la [page des versions](https://github.com/theoszpn/SZPMath/releases/latest).

L'application n'est pas signée avec un certificat de développeur payant : Windows et macOS demandent donc une confirmation la première fois.

### Windows (64 bits)

1. Téléchargez `SZPMath-<version>-windows-x64.exe` et ouvrez-le.
2. Windows SmartScreen peut afficher « Windows a protégé votre ordinateur ». Cliquez sur **Informations complémentaires**, puis sur **Exécuter quand même**.

L'installation ne demande pas de droits d'administrateur et ajoute SZPMath au menu Démarrer.

### macOS (Apple Silicon : M1 et suivants)

1. Téléchargez `SZPMath-<version>-mac-arm64.dmg`, ouvrez-le et glissez SZPMath dans Applications.
2. Au premier lancement, macOS refuse d'ouvrir l'application, car elle n'est pas signée par un développeur identifié. Ouvrez **Réglages Système > Confidentialité et sécurité**, descendez dans la page, puis cliquez sur **Ouvrir quand même** en face de SZPMath.
3. Si macOS indique que l'application est endommagée, ouvrez le Terminal, lancez `xattr -cr /Applications/SZPMath.app`, puis rouvrez l'application.

Il n'existe pas de version pour les Mac à processeur Intel.

### À savoir

- Le premier calcul après le lancement prend quelques secondes, le temps que le moteur de calcul démarre.
- Vos favoris, votre historique et vos résultats d'entraînement restent sur votre ordinateur. **Réglages > Données locales** les efface.

## Compiler depuis les sources

Il faut [Node.js](https://nodejs.org) 24 et [uv](https://docs.astral.sh/uv/) (qui installe lui-même la bonne version de Python).

```sh
git clone https://github.com/theoszpn/SZPMath.git
cd SZPMath
npm install
npm run setup        # une fois : copie Pyodide et SymPy, construit les archives du moteur
npm run dev          # l'application dans le navigateur, avec rechargement à chaud
```

| Commande | Ce qu'elle fait |
|---|---|
| `npm run test` | Tests du noyau (pytest), ruff, vérification des types, lints et tests unitaires |
| `npm run build` | Version web de production dans `app/dist` |
| `npm run pack -w desktop` | L'application de bureau, non empaquetée, dans `desktop/release` (après `npm run build`) |
| `npm run dist -w desktop` | L'installateur pour le système courant (après `npm run build`) |
| `npm run e2e:web` | Tests de bout en bout de la version web dans Chromium et WebKit |
| `npm run e2e:desktop` | Tests de bout en bout de l'application empaquetée, hors ligne |

Comment c'est construit : un noyau Python (`core/`, SymPy) calcule chaque solution sous forme de données, une *trace* d'étapes et de valeurs avec leur provenance ; une interface React et TypeScript (`app/`) affiche cette trace et ne calcule jamais ; le noyau s'exécute dans l'application grâce à Pyodide, dans un worker ; Electron (`desktop/`) enveloppe la même version web. `SPEC.md` est la spécification complète et `PROGRESS.md` l'état d'avancement (tous deux en anglais).

Le noyau peut être appelé sans l'interface, JSON en entrée et en sortie : voir [`docs/ENGINE_API.md`](docs/ENGINE_API.md) (en anglais).

La première version de SZPMath (Python et PySide6) est conservée dans `reference/v1/` pour référence.

## Licence

[MIT](./LICENSE). Les composants ReactBits de `app/src/vendor/react-bits/` gardent leur propre licence, jointe dans ce dossier.
