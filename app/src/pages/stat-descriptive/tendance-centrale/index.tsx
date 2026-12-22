// Tendance centrale: a series in one of its forms, and the trim of the trimmed mean.
import examples from "../../../../content/fr/examples/tendance-centrale.json";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { EMPTY_SERIES, isBlankSeries, rememberSeries, SeriesField, SERIES_SHARED, type SeriesInput } from "../../SeriesField";
import { SolverPage } from "../../SolverPage";

interface Input extends SeriesInput {
  /** Percentage dropped at each end for the trimmed mean; empty for 10. */
  trim: string;
}

const EMPTY: Input = { ...EMPTY_SERIES, trim: "" };

export default function TendanceCentralePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="tendance-centrale"
      initial={EMPTY}
      shared={SERIES_SHARED}
      isBlank={isBlankSeries}
      examples={examples as { id: string; name: string; input: unknown }[]}
      actionLabel={t("tc.compute")}
      remember={rememberSeries}
      form={({ input, set, invalidField }) => (
        <>
          <SeriesField input={input} set={set} invalidField={invalidField} />
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("tc.input.trim")}</span>
            <div className={styles.inputRow}>
              <NumberField mono suffix={<InlineMath latex="\%" />} placeholder="10" value={input.trim ?? ""} invalid={invalidField === "trim"} aria-label={t("tc.input.trim.value")} onChange={(trim) => set({ trim })} />
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}
