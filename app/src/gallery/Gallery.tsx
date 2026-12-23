// The component gallery (milestone 2): every token and every shared component, for the
// author's approval of the visual design. A review tool, not a user page: its own labels
// are written here directly and it is excluded from the i18n lint.
import { Calculator, Inbox, Play, Plus, Trash2 } from "lucide-react";
import { useRef, useState, type ReactNode } from "react";
import { Button, IconButton } from "../components/Button";
import { BarChart, BoxPlot, DensityChart, Histogram, LineChart, ScatterChart } from "../components/charts/Charts";
import { PlaneChart } from "../components/charts/Plane";
import { Checkbox, RadioGroup, Segmented, Switch } from "../components/Choice";
import { EmptyState, ErrorState, Kbd, Progress, Skeleton, StatTile } from "../components/Feedback";
import { Field, NumberField, Select, Slider, TextField } from "../components/Field";
import { InputActions } from "../components/InputActions";
import { Inspector, type InspectorRect } from "../components/Inspector";
import { DataTableInput } from "../components/math/DataTableInput";
import { Callout, DataTableDisplay, MatrixDisplay, ResultBox, RuleBox, SystemDisplay, VariationTable } from "../components/math/Display";
import { ExpressionField, RowOperationField } from "../components/math/ExpressionField";
import { MatrixInput, VectorInput } from "../components/math/MatrixInput";
import { ConceptLink, InlineMath, MathBlock, ValueChip } from "../components/math/tex";
import { TreeDisplay } from "../components/math/TreeDisplay";
import { PracticeStepper } from "../components/PracticeStepper";
import { Card, Dialog, Popover, SideSheet, SplitPane, Tag, Toast } from "../components/Surface";
import { MODULES, moduleTitleKey, pagesOf, type ModuleId } from "../curriculum/registry";
import { t } from "../i18n";
import { PillBar } from "../shell/PillBar";
import { useStore, type Theme } from "../state/store";
import FadeContent from "../vendor/react-bits/FadeContent";
import TextType from "../vendor/react-bits/TextType";
import styles from "./Gallery.module.css";

function Section(props: { title: string; note?: string; children: ReactNode }) {
  return (
    <section className={styles.section} data-gallery-section={props.title}>
      <h2 className={styles.sectionTitle}>{props.title}</h2>
      {props.note && <p className={styles.note}>{props.note}</p>}
      {props.children}
    </section>
  );
}

function Row(props: { label?: string; children: ReactNode; top?: boolean }) {
  return (
    <div className={styles.row} data-top={props.top || undefined}>
      {props.label && <span className={styles.rowLabel}>{props.label}</span>}
      <div className={styles.rowBody}>{props.children}</div>
    </div>
  );
}

function Swatch(props: { token: string; name?: string; border?: boolean; text?: string }) {
  return (
    <div className={styles.swatch}>
      <span className={styles.chip} data-border={props.border || undefined} style={{ background: `var(${props.token})`, color: props.text ? `var(${props.text})` : undefined }}>
        {props.text && "Aa"}
      </span>
      <span className={styles.swatchName}>{props.name ?? props.token.replace("--", "")}</span>
    </div>
  );
}

const FORMULAS: [string, string][] = [
  ["Dérivée d'un quotient", "f'(x)=\\frac{u'v-uv'}{v^2}=\\frac{2x\\,e^{x}-x^2e^{x}}{\\left(e^{x}\\right)^2}=\\frac{x(2-x)}{e^{x}}"],
  ["Limite par factorisation", "\\lim_{x\\to 2}\\frac{x^2-4}{x-2}=\\lim_{x\\to 2}\\frac{(x-2)(x+2)}{x-2}=\\lim_{x\\to 2}(x+2)=4"],
  ["Intégrale", "\\int_0^2 3e^{-x}\\,\\mathrm{d}x=\\Big[-3e^{-x}\\Big]_0^2=3-\\frac{3}{e^2}"],
  ["Développement d'un déterminant", "\\begin{vmatrix}2&1&-1\\\\1&3&2\\\\4&0&1\\end{vmatrix}=4\\times\\begin{vmatrix}1&-1\\\\3&2\\end{vmatrix}+1\\times\\begin{vmatrix}2&1\\\\1&3\\end{vmatrix}=25"],
  ["Sous-espace propre", "E_2(A)=\\left\\{\\begin{pmatrix}-2x_2\\\\x_2\\end{pmatrix},\\ x_2\\in\\mathbb{R}\\right\\}=\\left\\{x_2\\begin{pmatrix}-2\\\\1\\end{pmatrix},\\ x_2\\in\\mathbb{R}\\right\\}"],
  ["Gradient et hessienne", "\\nabla f(x,y)=\\begin{pmatrix}2x+2y-12\\\\2x+4y-16\\end{pmatrix}\\qquad H_f=\\begin{pmatrix}2&2\\\\2&4\\end{pmatrix}"],
  ["Fonction par morceaux", "f(x)=\\begin{cases}x^2+1&\\text{si }x<1\\\\2x&\\text{si }x\\geq 1\\end{cases}"],
  ["Variance (formule de Koenig)", "V_x=\\frac1n\\sum_{i=1}^{k}n_i x_i^2-\\bar x^{\\,2}=\\frac{2013}{16}-\\left(\\frac{179}{16}\\right)^2"],
  ["Loi binomiale", "P(X=k)=\\binom{n}{k}p^k(1-p)^{n-k}\\qquad E(X)=np"],
  ["Loi normale centrée réduite", "P(X\\leq 190)=P\\!\\left(\\frac{X-175}{15}\\leq\\frac{190-175}{15}\\right)=\\Phi(1)\\approx 0{,}8413"],
  ["Intervalle de confiance", "\\left[\\,\\bar x-t_\\beta\\sqrt{\\frac{V_x}{n}}\\ ;\\ \\bar x+t_\\beta\\sqrt{\\frac{V_x}{n}}\\,\\right]"],
  ["Khi-deux d'indépendance", "d^2=\\sum_{i,j}\\frac{(n_{ij}-e_{ij})^2}{e_{ij}}\\qquad e_{ij}=\\frac{n_{i\\cdot}\\times n_{\\cdot j}}{n}"],
];

// (x - 2)² + (y - 2)² on a 33 × 33 grid of the window [-1 ; 7]², for the level curves of the plane.
const BOWL = { nx: 33, ny: 33, values: Array.from({ length: 33 * 33 }, (_, k) => ((k % 33) / 4 - 3) ** 2 + (Math.floor(k / 33) / 4 - 3) ** 2) };
const NORMAL = Array.from({ length: 81 }, (_, i) => {
  const x = -4 + i * 0.1;
  return [x, Math.exp(-0.5 * x * x) / Math.sqrt(2 * Math.PI)] as [number, number];
});

export function Gallery() {
  const theme = useStore((s) => s.theme);
  const set = useStore((s) => s.set);
  const [module, setModule] = useState<ModuleId>("algebre");
  const [segment, setSegment] = useState("b");
  const [on, setOn] = useState(true);
  const [checked, setChecked] = useState(true);
  const [radio, setRadio] = useState("gauss");
  const [text, setText] = useState("3/4");
  const [slider, setSlider] = useState(0.2);
  const [matrix, setMatrix] = useState([["2", "1", "-1", "3"], ["1", "3", "2", "1"], ["4", "0", "1", "5"]]);
  const [vector, setVector] = useState(["1", "-2", "0"]);
  const [table, setTable] = useState([["10", "4"], ["11", "5"], ["12", "7"], ["13", "4"]]);
  const [expression, setExpression] = useState("x^2/exp(x)");
  const [operation, setOperation] = useState("L2 <- 2L2 - 3L1");
  const [popover, setPopover] = useState(false);
  const [dialog, setDialog] = useState(false);
  const [sheet, setSheet] = useState(false);
  const [split, setSplit] = useState(320);
  const [rect, setRect] = useState<InspectorRect>({ x: 360, y: 24, width: 320, height: 220 });
  const [inspector, setInspector] = useState(true);
  const popoverAnchor = useRef<HTMLSpanElement>(null);
  const pages = pagesOf(module);

  return (
    <div className={styles.gallery} data-module={module}>
      <header className={styles.header}>
        <div>
          <h1 className={styles.title}>Galerie des composants</h1>
          <p className={styles.note}>Tous les jetons de design et tous les composants partagés. Changez de thème et de module pour voir chaque variante.</p>
        </div>
        <div className={styles.controls}>
          <Segmented<Theme> label="Thème" value={theme} onChange={(value) => set({ theme: value })} options={[{ value: "light", label: "Clair" }, { value: "dark", label: "Sombre" }]} />
          <Select label="Module" value={module} onChange={setModule} options={MODULES.map((m) => ({ value: m.id, label: t(moduleTitleKey(m.id)) }))} />
        </div>
      </header>

      <Section title="Couleurs" note="Neutres, bleu de marque, couleurs de sens, une teinte par module, et les rôles de surlignage des explications (identiques dans tous les modules).">
        <Row label="Neutres">
          <Swatch token="--color-window" border /><Swatch token="--color-surface" border /><Swatch token="--color-sidebar" border /><Swatch token="--color-fill" border /><Swatch token="--color-border-strong" />
          <Swatch token="--color-text" /><Swatch token="--color-text-secondary" /><Swatch token="--color-text-tertiary" />
        </Row>
        <Row label="Marque et sens">
          <Swatch token="--color-brand" /><Swatch token="--color-success" /><Swatch token="--color-warning" /><Swatch token="--color-danger" />
          <Swatch token="--tint-success" text="--ink-success" name="succès" /><Swatch token="--tint-warning" text="--ink-warning" name="attention" /><Swatch token="--tint-danger" text="--ink-danger" name="erreur" />
        </Row>
        <Row label="Modules">
          {MODULES.map((m) => (
            <div key={m.id} data-module={m.id} className={styles.moduleSwatch}>
              <Swatch token="--accent" name={t(moduleTitleKey(m.id))} />
              <Swatch token="--accent-tint-strong" text="--accent-ink" name="teinte" />
            </div>
          ))}
        </Row>
        <Row label="Surlignage">
          <Swatch token="--hl-pivot-bg" text="--color-text" name="pivot" /><Swatch token="--hl-target-bg" text="--color-text" name="cible" /><Swatch token="--hl-changed-bg" text="--color-text" name="modifié" />
          <Swatch token="--hl-result-bg" text="--color-text" name="résultat" /><Swatch token="--hl-rejected-bg" text="--color-text" name="rejeté" />
        </Row>
      </Section>

      <Section title="Typographie" note="Arial pour toute l'interface, KaTeX pour les mathématiques.">
        <Row label="Affichage 34"><span className={styles.tDisplay}>SZPMath</span></Row>
        <Row label="Titre 24"><span className={styles.tTitle}>Pivot de Gauss</span></Row>
        <Row label="Intertitre 17"><span className={styles.tHeading}>Échelonnement du système</span></Row>
        <Row label="Explication 15"><span className={styles.tBody}>On choisit comme pivot le coefficient 1 de la deuxième ligne, puis on élimine <InlineMath latex="x_1" /> dans les lignes suivantes.</span></Row>
        <Row label="Interface 13"><span>Résoudre pas à pas, Historique, Copier, Coller</span></Row>
        <Row label="Légende 12"><span className={styles.tCaption}>3 lignes, 3 colonnes</span></Row>
        <Row label="Mathématiques"><MathBlock latex={"P_A(\\lambda)=\\det(A-\\lambda I_3)=-(\\lambda-3)(\\lambda+2)^2 \\qquad \\bar x=\\frac1n\\sum_{i=1}^{k} n_i x_i"} /></Row>
      </Section>

      <Section title="Formes, espacement, profondeur">
        <Row label="Rayons">{["s", "m", "l", "xl", "full"].map((r) => <span key={r} className={styles.radius} style={{ borderRadius: `var(--radius-${r})` }}>{r}</span>)}</Row>
        <Row label="Espacement">{[1, 2, 3, 4, 5, 6, 8, 10, 12].map((n) => <span key={n} className={styles.space} style={{ width: `var(--space-${n})` }} title={`space-${n}`} />)}</Row>
        <Row label="Ombres"><span className={styles.shadow} style={{ boxShadow: "var(--shadow-control)" }}>contrôle</span><span className={styles.shadow} style={{ boxShadow: "var(--shadow-popover)" }}>popover</span><span className={styles.shadow} style={{ boxShadow: "var(--shadow-float)" }}>flottant</span></Row>
      </Section>

      <Section title="Boutons">
        <Row label="Variantes"><Button variant="primary" icon={<Play />}>Résoudre pas à pas</Button><Button>Charger un exemple</Button><Button variant="ghost" icon={<Calculator />}>Formulaire</Button><Button variant="danger" icon={<Trash2 />}>Effacer</Button></Row>
        <Row label="Tailles"><Button variant="primary" size="s">Petit</Button><Button variant="primary">Moyen</Button><Button variant="primary" size="l">Grand</Button></Row>
        <Row label="États"><Button variant="primary" disabled>Désactivé</Button><Button variant="primary" loading>Calcul en cours</Button><Button loading>Chargement</Button></Row>
        <Row label="Icônes"><IconButton label="Ajouter"><Plus /></IconButton><IconButton label="Actif" active><Calculator /></IconButton><IconButton label="Petit" size="s"><Plus /></IconButton></Row>
      </Section>

      <Section title="Choix">
        <Row label="Segmenté"><Segmented label="Mode" value={segment} onChange={setSegment} options={[{ value: "a", label: "Explication" }, { value: "b", label: "Entraînement" }]} /><Segmented size="s" label="Affichage" value={segment} onChange={setSegment} options={[{ value: "a", label: "Matrice" }, { value: "b", label: "Accolade" }]} /></Row>
        <Row label="Interrupteur"><Switch checked={on} onChange={setOn} label="Afficher les vecteurs propres" /></Row>
        <Row label="Case"><Checkbox checked={checked} onChange={setChecked} label="Colorer la base" /><Checkbox checked={false} onChange={() => undefined} label="Afficher la grille" /></Row>
        <Row label="Radio"><RadioGroup name="method" label="Méthode" value={radio} onChange={setRadio} options={[{ value: "gauss", label: "Pivot de Gauss" }, { value: "jordan", label: "Gauss-Jordan" }]} /></Row>
      </Section>

      <Section title="Champs">
        <Row label="Texte" top>
          <Field label="Seuil de risque" hint="Entre 0 et 1"><NumberField value={text} onChange={setText} /></Field>
          <Field label="Valeur invalide" error="Cette valeur n'est pas un nombre."><TextField value="abc" onChange={() => undefined} invalid /></Field>
          <Field label="Loi"><Select label="Loi" value="n" onChange={() => undefined} options={[{ value: "n", label: "Normale N(m, σ²)" }, { value: "e", label: "Exponentielle E(λ)" }]} /></Field>
        </Row>
        <Row label="Curseur"><div className={styles.slider}><Slider label="Pas" min={0} max={1} step={0.01} value={slider} onChange={setSlider} /></div><span className={styles.tCaption}>pas = {slider.toFixed(2).replace(".", ",")}</span></Row>
      </Section>

      <Section title="Saisie mathématique" note="Une seule saisie de matrice et une seule saisie de tableau dans toute l'application. Collez un tableau copié depuis Excel dans une cellule.">
        <Row label="Système" top>
          <MatrixInput label="Système" value={matrix} onChange={setMatrix} augmented={1} colHeads={["x_1", "x_2", "x_3", "b"].slice(0, matrix[0]?.length ?? 0)} />
          <InputActions history={[{ id: "1", preview: <InlineMath latex={"\\begin{pmatrix}1&2\\\\3&4\\end{pmatrix}"} />, source: "Déterminant" }]} onPick={() => undefined} onCopy={() => undefined} onPaste={() => undefined} />
        </Row>
        <Row label="Vecteur" top><VectorInput label="Vecteur" value={vector} onChange={setVector} /></Row>
        <Row label="Tableau" top><DataTableInput label="Série" columns={[{ key: "x", head: "x_i" }, { key: "n", head: "n_i" }]} rows={table} onChange={setTable} /></Row>
        <Row label="Expression" top><div className={styles.wide}><ExpressionField label="Fonction" prefix="f(x) =" value={expression} onChange={setExpression} placeholder="x^2/exp(x)" /></div></Row>
        <Row label="Opération" top><div className={styles.wide}><RowOperationField label="Opération sur les lignes" value={operation} onChange={setOperation} placeholder="L2 <- 2L2 - 3L1" /></div></Row>
      </Section>

      <Section title="Affichage mathématique" note="Les valeurs et les mots clés soulignés sont cliquables : ils ouvrent l'inspecteur.">
        <Card className={styles.explanation}>
          <p>On échange <InlineMath latex="L_1" /> et <InlineMath latex="L_2" /> pour avoir un <ConceptLink conceptId="pivot">pivot</ConceptLink> égal à <ValueChip valueId="p" latex="1" />, puis on élimine <InlineMath latex="x_1" /> dans les lignes suivantes.</p>
          <MatrixDisplay
            rows={[["1", "3", "2", "1"], ["0", "-5", "-5", "1"], ["0", "-12", "-7", "1"]]}
            augmented={1}
            colHeads={["x_1", "x_2", "x_3", "b"]}
            highlight={{ cells: [{ row: 0, col: 0, role: "pivot" }, { row: 1, col: 0, role: "target" }, { row: 2, col: 0, role: "target" }], rows: [{ row: 1, role: "changed" }, { row: 2, role: "changed" }] }}
            rowNotes={[null, "L_2 \\leftarrow L_2 - 2L_1", "L_3 \\leftarrow L_3 - 4L_1"]}
          />
          <Callout tone="alternative">On aurait aussi pu garder le pivot 2 et écrire <InlineMath latex="L_2 \leftarrow 2L_2 - L_1" />, ce qui évite aussi les fractions.</Callout>
          <RuleBox name="Formule" latex={"A^{-1}=\\frac{1}{\\det(A)}\\,{}^t\\mathrm{com}(A)"} />
          <SystemDisplay rows={[["x_1", "+\\,3x_2", "+\\,2x_3", "=\\,1"], ["", "-\\,5x_2", "-\\,5x_3", "=\\,1"], ["", "", "5x_3", "=\\,-7"]]} labels={["L_1", "L_2", "L_3 \\leftarrow 5L_3 - 12L_2"]} />
          <MathBlock onValueClick={() => undefined} latex={"x_1 = \\htmlData{v=x1}{\\frac{33}{25}},\\quad x_2 = \\htmlData{v=x2}{\\frac{2}{25}},\\quad x_3 = \\htmlData{v=x3}{-\\frac{7}{25}}"} />
          <ResultBox>Le système admet une unique solution.</ResultBox>
          <Callout tone="warning">Un effectif théorique est inférieur à 5 : on regroupe les deux dernières classes.</Callout>
          <Callout tone="remark">Cette méthode n'est pas au programme du cours ; elle est proposée en complément.</Callout>
          <ResultBox tone="rejected">Le système n'est pas compatible : la dernière ligne s'écrit 0 = 4.</ResultBox>
        </Card>
        <Row label="Variations" top>
          <VariationTable
            variable="x"
            signLabel="f'(x)"
            funcLabel="f(x)"
            points={[{ x: "-\\infty", mark: "bound", value: "+\\infty" }, { x: "0", mark: "zero", value: "0" }, { x: "1", mark: "forbidden", left: "+\\infty", right: "-\\infty" }, { x: "+\\infty", mark: "bound", value: "0" }]}
            intervals={[{ sign: "-", shape: "down" }, { sign: "+", shape: "up" }, { sign: "+", shape: "up" }]}
          />
        </Row>
        <Row label="Arbre" top>
          <TreeDisplay
            label="Arbre de décision"
            nodes={[
              { id: "N", parent: null, name: <InlineMath latex="N" />, lines: [<InlineMath key="t" latex="x_1 \\leq 4{,}5\\ ?" />, <InlineMath key="c" latex="(4\\,;\\,4)" />], leaf: false, marked: true },
              { id: "N1", parent: "N", name: <InlineMath latex="N_1" />, branch: "oui", lines: [<InlineMath key="c" latex="(4\\,;\\,0)" />, "A"], leaf: true },
              { id: "N2", parent: "N", name: <InlineMath latex="N_2" />, branch: "non", lines: [<InlineMath key="t" latex="x_2 \\leq 2 \\ ?" />, <InlineMath key="c" latex="(0\\,;\\,4)" />], leaf: false, marked: true },
              { id: "N21", parent: "N2", name: <InlineMath latex="N_{21}" />, branch: "oui", lines: [<InlineMath key="c" latex="(0\\,;\\,1)" />, "B"], leaf: true },
              { id: "N22", parent: "N2", name: <InlineMath latex="N_{22}" />, branch: "non", lines: [<InlineMath key="c" latex="(0\\,;\\,3)" />, "B"], leaf: true, marked: true },
            ]}
          />
        </Row>
        <Row label="Tableau" top>
          <DataTableDisplay columns={["x_i", "n_i", "n_i x_i", "n_i x_i^2"]} rows={[["10", "4", "40", "400"], ["11", "5", "55", "605"], ["12", "7", "84", "1008"]]} footer={["\\text{Total}", "16", "179", "2013"]} highlight={[{ row: 2, role: "result" }]} />
        </Row>
      </Section>

      <Section title="Formules" note="Exemples de ce que les explications afficheront dans chaque module.">
        <div className={styles.formulas}>
          {FORMULAS.map(([name, latex]) => (
            <Card key={name}>
              <span className={styles.tCaption}>{name}</span>
              <MathBlock latex={latex} />
            </Card>
          ))}
        </div>
      </Section>

      <Section title="Graphiques" note="Survolez un graphique : la valeur la plus proche s'affiche. La grille de fond se règle dans les Réglages.">
        <div className={styles.charts}>
          <Card><BarChart title="Loi binomiale" xLabel="k" yLabel="P(X = k)" data={[0.03, 0.12, 0.23, 0.27, 0.2, 0.1, 0.04, 0.01].map((y, x) => ({ x, y }))} selected={(x) => x <= 2} /></Card>
          <Card><Histogram title="Histogramme" xLabel="taille (cm)" yLabel="densité" classes={[{ from: 150, to: 160, height: 0.8 }, { from: 160, to: 170, height: 2.1 }, { from: 170, to: 175, height: 3.4 }, { from: 175, to: 185, height: 1.9 }, { from: 185, to: 200, height: 0.5 }]} /></Card>
          <Card><DensityChart title="Loi normale" xLabel="z" curve={NORMAL} shade={[-4, -0.6]} marks={[-0.6]} /></Card>
          <Card><LineChart title="Fréquences cumulées" xLabel="x" yLabel="F" points={[[150, 0], [160, 0.08], [170, 0.29], [175, 0.46], [185, 0.84], [200, 1]]} reference={{ y: 0.5 }} /></Card>
          <Card><ScatterChart title="Nuage de points" xLabel="x" yLabel="y" points={[[1, 2.1], [2, 2.9], [3, 4.2], [4, 4.8], [5, 6.3], [6, 6.6], [7, 8.1]]} fit={{ a: 0.99, b: 1.04 }} /></Card>
          <Card><BoxPlot title="Boîte à moustaches" min={4} q1={9} median={12} q3={14} max={19} outliers={[1, 24]} /></Card>
          <Card>
            <PlaneChart
              title="Plan : région, droites, lignes de niveau"
              window={{ x: [-1, 7], y: [-1, 7] }}
              xLabel="x_1"
              yLabel="x_2"
              region={[[0, 0], [5, 0], [3, 4], [0, 5]]}
              lines={[
                { a: 2, b: 1, c: 10, role: "constraint", label: "D_1", latex: "D_1 :\\ 2x_1 + x_2 = 10" },
                { a: 1, b: 3, c: 15, role: "constraint", label: "D_2", latex: "D_2 :\\ x_1 + 3x_2 = 15" },
                { a: 1, b: 1, c: 7, role: "level", latex: "z = 7" },
              ]}
              contours={[{ grid: BOWL, levels: [1, 4, 9], role: "level" }]}
              arrows={[{ from: [1, 1], to: [2, 2.5], role: "gradient" }, { from: [5, 5], to: [4, 3.6], role: "path" }]}
              points={[{ x: 3, y: 4, role: "optimum", label: "A" }, { x: 5, y: 0, role: "vertex", label: "B" }, { x: 2, y: 2, role: "point", label: "M_1" }]}
            />
          </Card>
        </div>
      </Section>

      <Section title="Surfaces">
        <Row label="Étiquettes"><Tag>Neutre</Tag><Tag tone="accent">Module</Tag><Tag tone="note">Hors programme</Tag><Tag tone="note">Bonus</Tag><Tag tone="success">Correct</Tag><Tag tone="warning">À revoir</Tag><Tag tone="danger">Incorrect</Tag></Row>
        <Row label="Superpositions">
          <span ref={popoverAnchor}><Button onClick={() => setPopover(!popover)}>Popover</Button></span>
          <Popover open={popover} onClose={() => setPopover(false)} anchor={popoverAnchor.current} label="Exemple"><div className={styles.popoverBody}>Un panneau attaché à son bouton. Il se ferme avec Échap ou un clic à l'extérieur.</div></Popover>
          <Button onClick={() => setDialog(true)}>Dialogue</Button>
          <Button onClick={() => setSheet(true)}>Formulaire latéral</Button>
          <Dialog open={dialog} onClose={() => setDialog(false)} title="Retour à l'accueil ?" actions={<><Button onClick={() => setDialog(false)}>Annuler</Button><Button variant="primary" onClick={() => setDialog(false)}>Retour à l'accueil</Button></>}>La page en cours reste disponible dans les récents.</Dialog>
        </Row>
        <Row label="Notifications"><Toast tone="success">Matrice copiée</Toast><Toast action={<Button size="s" variant="ghost">Annuler</Button>}>Historique effacé</Toast></Row>
        <Row label="Séparateur" top>
          <div className={styles.splitDemo}>
            <SplitPane size={split} onSizeChange={setSplit} min={200} max={420} label="Séparateur" left={<div className={styles.zone}>Zone de saisie (limitée entre 200 et 420 px ici)</div>} right={<div className={styles.zone}>Zone d'explication</div>} />
          </div>
        </Row>
      </Section>

      <Section title="Retours et états">
        <Row label="Chargement" top><div className={styles.wide}><Skeleton lines={4} /></div><div className={styles.wide}><Progress label="Chargement du moteur" /><br /><Progress label="Progression" value={0.62} /></div></Row>
        <Row label="Vide et erreur" top>
          <Card><EmptyState icon={<Inbox />} title="Aucune donnée pour l'instant" action={<Button variant="primary">Charger un exemple</Button>}>Saisissez un système à gauche, ou partez d'un exemple.</EmptyState></Card>
          <Card><ErrorState title="Le calcul n'a pas abouti" action={<Button>Réessayer</Button>}>Votre saisie est conservée.</ErrorState></Card>
        </Row>
        <Row label="Divers"><Kbd>Ctrl</Kbd><Kbd>K</Kbd><Kbd>Échap</Kbd><StatTile label="Réussite" value={82} suffix=" %" hint="sur 34 questions" /><StatTile label="Réponses données" value={34} /></Row>
      </Section>

      <Section title="Navigation" note="La barre de pages du module, en haut de chaque page.">
        {pages[0] && <PillBar pages={pages} current={pages[1] ?? pages[0]} />}
      </Section>

      <Section title="Inspecteur" note="Flottant, déplaçable par son en-tête, redimensionnable par son coin. Il ne sort jamais de la zone de contenu.">
        <div className={styles.inspectorDemo}>
          <Button onClick={() => setInspector(true)}>Ouvrir l'inspecteur</Button>
          <Inspector open={inspector} onClose={() => setInspector(false)} title="Pivot" rect={rect} onRectChange={setRect}>
            <p><strong>Pivot.</strong> Premier coefficient non nul d'une ligne d'un système échelonné. On s'en sert pour éliminer une inconnue dans les lignes suivantes.</p>
            <p>Voir aussi : <ConceptLink conceptId="echelonne">système échelonné</ConceptLink>, <ConceptLink conceptId="principale">inconnue principale</ConceptLink>.</p>
          </Inspector>
        </div>
      </Section>

      <Section title="Mouvement" note="Quatre composants ReactBits seulement : barre de pages, texte tapé (messages des pages vides), apparition des étapes, compteurs. Les étapes de l'entraînement sont maintenant un composant maison.">
        <Row label="Texte tapé"><TextType as="span" className={styles.tHeading} text={["Saisissez un système, ou chargez un exemple.", "Collez une matrice depuis une autre page."]} typingSpeed={32} pauseDuration={1800} showCursor cursorStyle="bar" /></Row>
        <Row label="Apparition" top><FadeContent trigger="mount" duration={0.35} stagger={0.08} className={styles.fade}><Card>Étape 1</Card><Card>Étape 2</Card><Card>Étape 3</Card></FadeContent></Row>
        <Row label="Entraînement" top>
          <div className={styles.stepper}>
            <PracticeStepper steps={[
              { title: "Forme échelonnée", content: <p>Donnez la forme échelonnée du système.</p> },
              { title: "Inconnues", content: <p>Quelles sont les inconnues principales et secondaires ?</p> },
              { title: "Solutions", content: <p>Donnez l'ensemble des solutions.</p> },
            ]} />
          </div>
        </Row>
      </Section>
      <SideSheet open={sheet} onClose={() => setSheet(false)} title="Formulaire : dérivées usuelles" closeLabel="Fermer">
        <DataTableDisplay columns={["f(x)", "f'(x)"]} rows={[["x^n", "n x^{n-1}"], ["\\frac1x", "-\\frac{1}{x^2}"], ["\\sqrt{x}", "\\frac{1}{2\\sqrt{x}}"], ["e^{u}", "u' e^{u}"], ["\\ln u", "\\frac{u'}{u}"]]} />
      </SideSheet>
    </div>
  );
}
