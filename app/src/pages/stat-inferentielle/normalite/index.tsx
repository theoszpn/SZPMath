// Test de normalité (Jarque-Bera): a series against the normal law.
import examples from "../../../../content/fr/examples/normalite.json";
import { NumberField } from "../../../components/Field";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { isBlankSeries, rememberSeries, SeriesField, SERIES_SHARED, type SeriesInput } from "../../SeriesField";
import { SolverPage } from "../../SolverPage";

type Input = SeriesInput & { alpha: string };

export default function NormalitePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="normalite"
      initial={{ mode: "brute", alpha: "0,05" }}
      shared={SERIES_SHARED}
      isBlank={isBlankSeries}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("no.action")}
      remember={rememberSeries}
      form={({ input, set, invalidField }) => (
        <>
          <SeriesField input={input} set={set} invalidField={invalidField} />
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("no.input.alpha")}</span>
            <div className={styles.inputRow}>
              <NumberField mono value={input.alpha} invalid={invalidField === "alpha"} aria-label={t("no.input.alpha")} placeholder={t("no.placeholder.alpha")} onChange={(alpha) => set({ alpha })} />
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}
