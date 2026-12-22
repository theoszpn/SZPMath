// Estimation: a point estimate and a confidence interval, from summary values or from a series.
import examples from "../../../../content/fr/examples/estimation.json";
import { Segmented } from "../../../components/Choice";
import { Field, NumberField, Select } from "../../../components/Field";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { isBlankSeries, rememberSeries, SeriesField, SERIES_SHARED, type SeriesInput } from "../../SeriesField";
import { SolverPage } from "../../SolverPage";

type Param = "mean" | "proportion" | "poisson" | "exponential" | "variance";
type Source = "summary" | "series";
type Input = SeriesInput & { param: Param; source: Source; beta: string; n: string; xbar: string; vx: string };

const PARAMS: Param[] = ["mean", "proportion", "poisson", "exponential", "variance"];
const SOURCES: Source[] = ["summary", "series"];
const EMPTY: Input = { param: "mean", source: "summary", beta: "0,95", n: "", xbar: "", vx: "", mode: "brute" };
const isBlank = (input: Input) =>
  input.source === "series" ? isBlankSeries(input) : [input.n, input.xbar, input.vx].every((value) => value.trim() === "");
const remember = (input: Input) => (input.source === "series" ? rememberSeries(input) : []);

export default function EstimationPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="estimation"
      initial={EMPTY}
      shared={SERIES_SHARED}
      isBlank={isBlank}
      examples={examples as unknown as { id: string; name: string; input: Input }[]}
      actionLabel={t("es.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("es.input.param")}</span>
            <Select<Param> label={t("es.input.param")} value={input.param} onChange={(param) => set({ param })} options={PARAMS.map((param) => ({ value: param, label: t(`es.param.${param}`) }))} />
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("es.input.source")}</span>
            <Segmented<Source> size="s" label={t("es.input.source")} value={input.source} onChange={(source) => set({ source })} options={SOURCES.map((source) => ({ value: source, label: t(`es.source.${source}`) }))} />
          </div>
          {input.source === "series" ? (
            <SeriesField input={input} set={set} invalidField={invalidField} />
          ) : (
            <div className={styles.inputRow}>
              <Field label={t("es.input.n")}>
                <NumberField mono value={input.n} invalid={invalidField === "n"} aria-label={t("es.input.n")} placeholder={t("es.placeholder.n")} onChange={(n) => set({ n })} />
              </Field>
              {input.param !== "variance" && (
                <Field label={t(`es.input.xbar.${input.param}`)}>
                  <NumberField mono value={input.xbar} invalid={invalidField === "xbar"} aria-label={t(`es.input.xbar.${input.param}`)} placeholder={t(`es.placeholder.xbar.${input.param}`)} onChange={(xbar) => set({ xbar })} />
                </Field>
              )}
              {(input.param === "mean" || input.param === "variance") && (
                <Field label={t("es.input.vx")}>
                  <NumberField mono value={input.vx} invalid={invalidField === "vx"} aria-label={t("es.input.vx")} placeholder={t("es.placeholder.vx")} onChange={(vx) => set({ vx })} />
                </Field>
              )}
            </div>
          )}
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("es.input.beta")}</span>
            <div className={styles.inputRow}>
              <NumberField mono value={input.beta} invalid={invalidField === "beta"} aria-label={t("es.input.beta")} placeholder={t("es.placeholder.beta")} onChange={(beta) => set({ beta })} />
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}
