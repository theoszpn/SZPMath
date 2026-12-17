// Tableaux et graphiques: a series in any of its four forms; the data are the only input.
import examples from "../../../../content/fr/examples/tableaux-graphiques.json";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import { EMPTY_SERIES, isBlankSeries, rememberSeries, SeriesField, SERIES_SHARED, type SeriesInput } from "../../SeriesField";
import { SolverPage } from "../../SolverPage";

export default function TableauxGraphiquesPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<SeriesInput>
      page={page}
      solver="tableaux-graphiques"
      initial={EMPTY_SERIES}
      shared={SERIES_SHARED}
      isBlank={isBlankSeries}
      examples={examples as { id: string; name: string; input: unknown }[]}
      actionLabel={t("tg.action")}
      remember={rememberSeries}
      form={({ input, set, invalidField }) => <SeriesField input={input} set={set} invalidField={invalidField} modes={["brute", "effectifs", "classes", "qualitative"]} />}
      practice={{}}
    />
  );
}
