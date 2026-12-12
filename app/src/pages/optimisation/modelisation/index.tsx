// Modélisation: a word problem typed as a small data table (two products, their value per
// unit, up to four resources or needs), turned into a linear programme step by step.
import examples from "../../../../content/fr/examples/modelisation.json";
import { Checkbox, Segmented } from "../../../components/Choice";
import { Field, TextField } from "../../../components/Field";
import { DataTableInput } from "../../../components/math/DataTableInput";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Sense = "max" | "min";
type Sign = "<=" | ">=";
type Pair = [string, string];
interface Resource {
  name: string;
  use: Pair;
  sign: Sign;
  amount: string;
}
interface Input {
  /** The statement of a built-in or generated exercise; empty for the student's own data. */
  statement?: string;
  sense: Sense;
  margin: boolean;
  period: string;
  products: { name: string; unit: string }[];
  gain: Pair;
  price: Pair;
  material: Pair;
  other: Pair;
  resources: Resource[];
}
/** What the engine's generator returns: a theme and figures; the words come from the locale. */
interface Exercise {
  theme: string;
  sense: Sense;
  margin: boolean;
  gain?: Pair;
  price?: Pair;
  material?: Pair;
  other?: Pair;
  resources: { key: string; use: Pair; sign: Sign; amount: string }[];
}

const MAX_RESOURCES = 4;
const PRODUCTS = [0, 1] as const;
const blankPair = (): Pair => ["", ""];
const blankResource = (): Resource => ({ name: "", use: blankPair(), sign: "<=", amount: "" });
const EMPTY: Input = {
  sense: "max",
  margin: false,
  period: "",
  products: [{ name: "", unit: "" }, { name: "", unit: "" }],
  gain: blankPair(),
  price: blankPair(),
  material: blankPair(),
  other: blankPair(),
  resources: [blankResource(), blankResource()],
};
const isBlank = (input: Input) =>
  [...input.products.flatMap((p) => [p.name, p.unit]), ...input.gain, ...input.price, ...input.resources.flatMap((r) => [r.name, ...r.use, r.amount])].every((value) => value.trim() === "");
const remember = () => [];
const replace = (pair: Pair, index: number, value: string): Pair => (index === 0 ? [value, pair[1]] : [pair[0], value]);

function fromExercise(value: unknown): Input {
  const exercise = value as Exercise;
  const theme = `mod.theme.${exercise.theme}`;
  const [first, second] = exercise.margin ? (exercise.price ?? blankPair()) : (exercise.gain ?? blankPair());
  const figures = exercise.margin
    ? t(`${theme}.margin`, {
        p1: first,
        p2: second,
        m1: exercise.material?.[0] ?? "",
        m2: exercise.material?.[1] ?? "",
        o1: exercise.other?.[0] ?? "",
        o2: exercise.other?.[1] ?? "",
      })
    : t(`${theme}.gain`, { a: first, b: second });
  const statement = [
    t(`${theme}.intro`),
    ...exercise.resources.map((r) => t(`${theme}.s.${r.key}`, { a: r.use[0], b: r.use[1], amount: r.amount })),
    figures,
    t(`mod.statement.question.${exercise.margin ? "margin" : exercise.sense}`),
  ].join(" ");
  return {
    statement,
    sense: exercise.sense,
    margin: exercise.margin,
    period: t(`${theme}.period`),
    products: [
      { name: t(`${theme}.p1`), unit: t(`${theme}.unit1`) },
      { name: t(`${theme}.p2`), unit: t(`${theme}.unit2`) },
    ],
    gain: exercise.gain ?? blankPair(),
    price: exercise.price ?? blankPair(),
    material: exercise.material ?? blankPair(),
    other: exercise.other ?? blankPair(),
    resources: exercise.resources.map((r) => ({ name: t(`${theme}.r.${r.key}`), use: r.use, sign: r.sign, amount: r.amount })),
  };
}

export default function ModelisationPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="modelisation"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: unknown }[]}
      actionLabel={t("mod.action")}
      remember={remember}
      form={({ input, set, invalidField }) => {
        const margin = input.margin && input.sense === "max";
        const figures = margin ? (["price", "material", "other"] as const) : (["gain"] as const);
        const figureLabel = (figure: "gain" | "price" | "material" | "other") => (figure === "gain" && input.sense === "min" ? "cost" : figure);
        const rows = input.resources.map((r) => [r.use[0], r.use[1], r.amount]);
        const setResource = (index: number, patch: Partial<Resource>) => set({ resources: input.resources.map((r, i) => (i === index ? { ...r, ...patch } : r)) });
        const setRows = (next: string[][]) => {
          if (next.length < rows.length) {
            // A removed row takes its name and its sign with it: the other rows are the same objects.
            const found = next.findIndex((row, i) => row !== rows[i]);
            const removed = found < 0 ? rows.length - 1 : found;
            set({ resources: input.resources.filter((_, i) => i !== removed) });
            return;
          }
          set({
            resources: next.map((row, i) => ({
              ...(input.resources[i] ?? blankResource()),
              use: [row[0] ?? "", row[1] ?? ""],
              amount: row[2] ?? "",
            })),
          });
        };
        return (
          <>
            {input.statement && (
              <div className={styles.inputGroup} data-testid="statement">
                <span className={styles.inputLabel}>{t("mod.input.statement")}</span>
                <p>{input.statement}</p>
              </div>
            )}
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("mod.input.sense")}</span>
              <div className={styles.inputRow}>
                <Segmented<Sense>
                  label={t("mod.input.sense")}
                  value={input.sense}
                  onChange={(sense) => set({ sense })}
                  options={[
                    { value: "max", label: t("mod.sense.max") },
                    { value: "min", label: t("mod.sense.min") },
                  ]}
                />
              </div>
              {input.sense === "max" && <Checkbox checked={input.margin} onChange={(value) => set({ margin: value })} label={t("mod.input.margin")} />}
            </div>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("mod.input.products")}</span>
              {PRODUCTS.map((index) => {
                const product = input.products[index] ?? { name: "", unit: "" };
                const setProduct = (patch: Partial<typeof product>) => set({ products: PRODUCTS.map((i) => (i === index ? { ...product, ...patch } : (input.products[i] ?? { name: "", unit: "" }))) });
                return (
                  <div key={index} className={styles.inputRow}>
                    <Field label={t("mod.input.name", { index: index + 1 })}>
                      <TextField aria-label={t("mod.input.name", { index: index + 1 })} placeholder={t("mod.input.name.placeholder")} value={product.name} invalid={invalidField === `products.${index}.name`} onChange={(name) => setProduct({ name })} />
                    </Field>
                    <Field label={t("mod.input.unit", { index: index + 1 })}>
                      <TextField aria-label={t("mod.input.unit", { index: index + 1 })} placeholder={t("mod.input.unit.placeholder")} value={product.unit} invalid={invalidField === `products.${index}.unit`} onChange={(unit) => setProduct({ unit })} />
                    </Field>
                  </div>
                );
              })}
              <Field label={t("mod.input.period")}>
                <TextField aria-label={t("mod.input.period")} placeholder={t("mod.input.period.placeholder")} value={input.period} invalid={invalidField === "period"} onChange={(period) => set({ period })} />
              </Field>
              {figures.map((figure) => (
                <div key={figure} className={styles.inputRow}>
                  {PRODUCTS.map((index) => {
                    const label = t(`mod.input.${figureLabel(figure)}`, { index: index + 1 });
                    return (
                      <Field key={index} label={label}>
                        <TextField mono aria-label={label} value={input[figure][index]} invalid={invalidField === `${figure}.${index}`} onChange={(value) => set({ [figure]: replace(input[figure], index, value) })} />
                      </Field>
                    );
                  })}
                </div>
              ))}
            </div>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("mod.input.resources")}</span>
              {input.resources.map((resource, index) => (
                <div key={index} className={styles.inputRow}>
                  <TextField
                    aria-label={t("mod.input.resource", { index: index + 1 })}
                    placeholder={t("mod.input.resource.placeholder")}
                    value={resource.name}
                    invalid={invalidField === `resources.${index}.name`}
                    onChange={(name) => setResource(index, { name })}
                  />
                  <Segmented<Sign>
                    size="s"
                    label={t("mod.input.sign", { index: index + 1 })}
                    value={resource.sign}
                    onChange={(sign) => setResource(index, { sign })}
                    options={[
                      { value: "<=", label: t("mod.sign.le") },
                      { value: ">=", label: t("mod.sign.ge") },
                    ]}
                  />
                </div>
              ))}
              <DataTableInput
                label={t("mod.input.table")}
                columns={[
                  { key: "first", head: `\\text{${t("mod.input.column.product", { index: 1 })}}` },
                  { key: "second", head: `\\text{${t("mod.input.column.product", { index: 2 })}}` },
                  { key: "amount", head: `\\text{${t("mod.input.column.amount")}}` },
                ]}
                rows={rows}
                onChange={setRows}
                maxRows={MAX_RESOURCES}
              />
              <span className={styles.inputLabel}>{t("mod.input.hint")}</span>
            </div>
          </>
        );
      }}
      practice={{ fromExercise }}
    />
  );
}
