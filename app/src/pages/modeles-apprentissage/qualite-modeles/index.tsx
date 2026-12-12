// Qualité et comparaison de modèles: a data table and one or two linear models given by their
// coefficients (the second possibly by its SSE alone); their quality and the one to keep.
import examples from "../../../../content/fr/examples/qualite-modeles.json";
import { Segmented } from "../../../components/Choice";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { DataTableField } from "../../DataTableField";
import { SolverPage } from "../../SolverPage";

type Count = "1" | "2" | "3";
type Second = "none" | "coefficients" | "sse";
interface Model {
  /** β0 then one coefficient per variable; empty when the variable is not in the model. */
  coefficients?: string[];
  sse?: string;
  count?: string;
}
interface Input {
  variables: number;
  data: string[][];
  models: Model[];
  predict: string[];
}

const MIN_ROWS = 2;
const MAX_ROWS = 20;
const blankRows = (variables: number, rows = 6) => Array.from({ length: rows }, () => Array.from({ length: variables + 1 }, () => ""));
const EMPTY: Input = { variables: 1, data: blankRows(1), models: [{ coefficients: ["", ""] }], predict: [""] };
const isBlank = (input: Input) => input.data.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "table" as const, value: input.data }];
const names = (variables: number) => (variables === 1 ? ["x"] : Array.from({ length: variables }, (_, j) => `x_${j + 1}`));
const heads = (variables: number) => (variables === 1 ? ["x_i"] : Array.from({ length: variables }, (_, j) => `x_{i${j + 1}}`));
const fit = (values: string[] | undefined, length: number) => Array.from({ length }, (_, j) => values?.[j] ?? "");
const secondKind = (model: Model | undefined): Second => (!model ? "none" : model.sse !== undefined ? "sse" : "coefficients");

function resize(input: Input, variables: number): Input {
  const data = input.data.map((row) => [...Array.from({ length: variables }, (_, j) => (j < input.variables ? (row[j] ?? "") : "")), row[input.variables] ?? ""]);
  const models = input.models.map((model) => (model.coefficients ? { coefficients: fit(model.coefficients, variables + 1) } : model));
  return { ...input, variables, data, models, predict: fit(input.predict, variables) };
}

export default function QualiteModelesPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="qualite-modeles"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("qm.action")}
      remember={remember}
      form={({ input, set, invalidField }) => {
        const setModel = (index: number, model: Model) => set({ models: index === 0 ? [model, ...input.models.slice(1)] : [input.models[0]!, model] });
        const second = input.models[1];
        const coefficients = (index: number) => {
          const values = fit(input.models[index]?.coefficients, input.variables + 1);
          return (
            <div className={styles.inputRow}>
              {values.map((value, j) => (
                <NumberField
                  key={j}
                  mono
                  prefix={<InlineMath latex={`\\beta_${j} =`} />}
                  value={value}
                  invalid={invalidField === `models.${index}.coefficients.${j}`}
                  aria-label={t("qm.input.coefficient", { index: String(j), model: String(index + 1) })}
                  onChange={(next) => setModel(index, { coefficients: values.map((previous, i) => (i === j ? next : previous)) })}
                />
              ))}
            </div>
          );
        };
        return (
          <>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("qm.input.variables")}</span>
              <div className={styles.inputRow}>
                <Segmented<Count>
                  label={t("qm.input.variables")}
                  value={String(input.variables) as Count}
                  onChange={(count) => set(resize(input, Number(count)))}
                  options={[
                    { value: "1", label: "1" },
                    { value: "2", label: "2" },
                    { value: "3", label: "3" },
                  ]}
                />
              </div>
            </div>
            <DataTableField
              field="data"
              label={t("qm.input.data")}
              hint={t("qm.input.data.hint")}
              columns={[...heads(input.variables).map((head, j) => ({ key: `x${j}`, head })), { key: "y", head: "y_i" }]}
              rows={input.data}
              onChange={(data) => set({ data })}
              minRows={MIN_ROWS}
              maxRows={MAX_ROWS}
              invalidField={invalidField}
            />
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("qm.input.first")}</span>
              {coefficients(0)}
            </div>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("qm.input.second")}</span>
              <div className={styles.inputRow}>
                <Segmented<Second>
                  label={t("qm.input.second")}
                  value={secondKind(second)}
                  onChange={(kind) => {
                    const first = input.models[0]!;
                    if (kind === "none") set({ models: [first] });
                    else set({ models: [first, kind === "sse" ? { sse: "", count: String(input.variables) } : { coefficients: fit(undefined, input.variables + 1) }] });
                  }}
                  options={[
                    { value: "none", label: t("qm.input.second.none") },
                    { value: "coefficients", label: t("qm.input.second.coefficients") },
                    { value: "sse", label: t("qm.input.second.sse") },
                  ]}
                />
              </div>
              {secondKind(second) === "coefficients" && (
                <>
                  {coefficients(1)}
                  <span className={styles.inputLabel}>{t("qm.input.second.coefficients.hint")}</span>
                </>
              )}
              {secondKind(second) === "sse" && (
                <div className={styles.inputRow}>
                  <NumberField
                    mono
                    prefix={<InlineMath latex="SSE =" />}
                    value={second?.sse ?? ""}
                    invalid={invalidField === "models.1.sse"}
                    aria-label={t("qm.input.sse")}
                    onChange={(sse) => setModel(1, { sse, count: second?.count ?? "" })}
                  />
                  <NumberField
                    mono
                    prefix={<InlineMath latex="p =" />}
                    value={second?.count ?? ""}
                    invalid={invalidField === "models.1.count"}
                    aria-label={t("qm.input.count")}
                    onChange={(count) => setModel(1, { sse: second?.sse ?? "", count })}
                  />
                </div>
              )}
            </div>
            <div className={styles.inputGroup}>
              <span className={styles.inputLabel}>{t("qm.input.predict")}</span>
              <div className={styles.inputRow}>
                {names(input.variables).map((name, j) => (
                  <NumberField
                    key={name}
                    mono
                    prefix={<InlineMath latex={`${name} =`} />}
                    value={input.predict[j] ?? ""}
                    invalid={invalidField === `predict.${j}`}
                    aria-label={t("qm.input.predict.value", { name: name.replace("_", "") })}
                    onChange={(value) => set({ predict: fit(input.predict, input.variables).map((previous, i) => (i === j ? value : previous)) })}
                  />
                ))}
              </div>
            </div>
          </>
        );
      }}
      practice={{}}
    />
  );
}
