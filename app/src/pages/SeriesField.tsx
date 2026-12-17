// The data input of the descriptive statistics pages (SPEC §12.3): a raw series, a table of
// values and counts, or classes with their counts (and, for the tables and graphs page, the
// modalities of a qualitative variable). One table per mode, so that switching loses nothing.
// The data stay the same from one page of the module to the next.
import { Segmented } from "../components/Choice";
import { t } from "../i18n";
import styles from "../trace/Trace.module.css";
import { DataTableField } from "./DataTableField";

export type SeriesMode = "brute" | "effectifs" | "classes" | "qualitative";

export interface SeriesInput {
  mode: SeriesMode;
  brute?: string[][];
  effectifs?: string[][];
  classes?: string[][];
  qualitative?: string[][];
}

/** Fields of a series page's input that are shared by the module: pass to `SolverPage`. */
export const SERIES_SHARED = { key: "stat-serie", fields: ["mode", "brute", "effectifs", "classes", "qualitative"] as (keyof SeriesInput)[] };

const blank = (rows: number, width: number) => Array.from({ length: rows }, () => Array.from({ length: width }, () => ""));

const TABLES: Record<SeriesMode, { columns: { key: string; head: string }[]; rows: number; max: number }> = {
  brute: { columns: [{ key: "x", head: "x_i" }], rows: 6, max: 200 },
  effectifs: { columns: [{ key: "x", head: "x_i" }, { key: "n", head: "n_i" }], rows: 4, max: 30 },
  classes: { columns: [{ key: "a", head: "a_i" }, { key: "b", head: "b_i" }, { key: "n", head: "n_i" }], rows: 4, max: 30 },
  qualitative: { columns: [{ key: "x", head: "x_i" }, { key: "n", head: "n_i" }], rows: 4, max: 12 },
};

export const EMPTY_SERIES: SeriesInput = { mode: "brute" };

export const seriesRows = (input: SeriesInput, mode: SeriesMode = input.mode) => input[mode] ?? blank(TABLES[mode].rows, TABLES[mode].columns.length);

export const isBlankSeries = (input: SeriesInput) => (input[input.mode] ?? []).every((row) => row.every((cell) => cell.trim() === ""));

export const rememberSeries = (input: SeriesInput) => [{ type: "table" as const, value: seriesRows(input) }];

export function SeriesField({ input, set, invalidField, modes = ["brute", "effectifs", "classes"] }: {
  input: SeriesInput;
  set: (patch: Partial<SeriesInput>) => void;
  invalidField: string | null | undefined;
  modes?: SeriesMode[];
}) {
  // A page without the qualitative mode still shows the table last used elsewhere; the engine says why it refuses it.
  const mode = input.mode;
  const table = TABLES[mode];
  return (
    <>
      <div className={styles.inputGroup}>
        <span className={styles.inputLabel}>{t("sd.input.mode")}</span>
        <div className={styles.inputRow}>
          <Segmented<SeriesMode> size="s" label={t("sd.input.mode")} value={mode} onChange={(next) => set({ mode: next })} options={modes.map((value) => ({ value, label: t(`sd.input.mode.${value}`) }))} />
        </div>
      </div>
      <DataTableField
        key={mode}
        field={mode}
        label={t("sd.input.data")}
        hint={t(`sd.input.hint.${mode}`)}
        columns={table.columns}
        rows={seriesRows(input)}
        onChange={(rows) => set({ [mode]: rows })}
        minRows={1}
        maxRows={table.max}
        free={mode === "qualitative"}
        invalidField={invalidField}
      />
    </>
  );
}
