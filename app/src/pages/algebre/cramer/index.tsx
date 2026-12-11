// Cramer: a square system, solved by the course's formulas x_i = D_i / D.
import examples from "../../../../content/fr/examples/cramer.json";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import { MatrixField } from "../../MatrixField";
import { SolverPage } from "../../SolverPage";

interface Input {
  matrix: string[][];
}

const EMPTY: Input = { matrix: Array.from({ length: 3 }, () => ["", "", "", ""]) };
const heads = (equations: number) => [...Array.from({ length: equations }, (_, j) => `x_{${j + 1}}`), "b"];
const isBlank = (input: Input) => input.matrix.every((row) => row.every((cell) => cell.trim() === ""));
const remember = (input: Input) => [{ type: "matrix" as const, value: input.matrix }];

export default function CramerPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="cramer"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples}
      actionLabel={t("cramer.action")}
      remember={remember}
      form={({ input, set, invalidField }) => (
        <MatrixField
          field="matrix"
          label={t("cramer.input.system")}
          value={input.matrix}
          onChange={(matrix) => set({ matrix })}
          square
          augmented={1}
          colHeads={heads(input.matrix.length)}
          minRows={2}
          maxRows={4}
          maxCols={5}
          invalidField={invalidField}
        />
      )}
      practice={{}}
    />
  );
}
