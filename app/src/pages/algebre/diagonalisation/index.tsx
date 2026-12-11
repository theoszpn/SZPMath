// Diagonalisation: a square matrix, its eigenvalues, eigenspaces, D and P explained by the course's method.
import examples from "../../../../content/fr/examples/diagonalisation.json";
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

export default function DiagonalisationPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="diagonalisation"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples}
      actionLabel={t("diag.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <MatrixField field="matrix" label={t("diag.input.matrix")} value={input.matrix} onChange={(matrix) => set({ matrix })} square minRows={2} maxRows={4} maxCols={4} invalidField={invalidField} />
      )}
      practice={{}}
    />
  );
}
