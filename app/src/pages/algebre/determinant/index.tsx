// Déterminant: a square matrix, its determinant explained by the course's method.
import examples from "../../../../content/fr/examples/determinant.json";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import { MatrixField } from "../../MatrixField";
import { SolverPage } from "../../SolverPage";

interface Input {
  matrix: string[][];
}

const EMPTY: Input = { matrix: Array.from({ length: 3 }, () => ["", "", ""]) };
const isBlank = (input: Input) => input.matrix.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "matrix" as const, value: input.matrix }];

export default function DeterminantPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="determinant"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples}
      actionLabel={t("determinant.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <MatrixField field="matrix" label={t("determinant.input.matrix")} value={input.matrix} onChange={(matrix) => set({ matrix })} square minRows={1} maxRows={5} maxCols={5} invalidField={invalidField} />
      )}
      practice={{}}
    />
  );
}
