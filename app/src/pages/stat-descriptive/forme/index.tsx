// Forme: skewness and kurtosis of a series in one of its forms.
import examples from "../../../../content/fr/examples/forme.json";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import { EMPTY_SERIES, isBlankSeries, rememberSeries, SeriesField, SERIES_SHARED, type SeriesInput } from "../../SeriesField";
import { SolverPage } from "../../SolverPage";

export default function FormePage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<SeriesInput>
      page={page}
      solver="forme"
      initial={EMPTY_SERIES}
      shared={SERIES_SHARED}
      isBlank={isBlankSeries}
      examples={examples as { id: string; name: string; input: unknown }[]}
      actionLabel={t("fo.action")}
      remember={rememberSeries}
      form={({ input, set, invalidField }) => <SeriesField input={input} set={set} invalidField={invalidField} />}
      practice={{}}
    />
  );
}
