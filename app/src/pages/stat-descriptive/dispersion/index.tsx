// Dispersion: a series in one of its forms, and the share replaced by the winsorised mean.
import examples from "../../../../content/fr/examples/dispersion.json";
import { NumberField } from "../../../components/Field";
import { InlineMath } from "../../../components/math/tex";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { EMPTY_SERIES, isBlankSeries, rememberSeries, SeriesField, SERIES_SHARED, type SeriesInput } from "../../SeriesField";
import { SolverPage } from "../../SolverPage";

interface Input extends SeriesInput {
  /** Percentage replaced at each end for the winsorised mean; empty for 5. */
  alpha: string;
}

const EMPTY: Input = { ...EMPTY_SERIES, alpha: "" };

export default function DispersionPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="dispersion"
      initial={EMPTY}
      shared={SERIES_SHARED}
      isBlank={isBlankSeries}
      examples={examples as { id: string; name: string; input: unknown }[]}
      actionLabel={t("dp.action")}
      remember={rememberSeries}
      form={({ input, set, invalidField }) => (
        <>
          <SeriesField input={input} set={set} invalidField={invalidField} />
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("dp.input.alpha")}</span>
            <div className={styles.inputRow}>
              <NumberField mono suffix={<InlineMath latex="\%" />} placeholder="5" value={input.alpha ?? ""} invalid={invalidField === "alpha"} aria-label={t("dp.input.alpha.value")} onChange={(alpha) => set({ alpha })} />
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}
