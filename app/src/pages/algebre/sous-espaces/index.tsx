// Sous-espaces: is a set of R^n defined by equations a sub-space? Then a basis and its dimension.
import { Minus, Plus } from "lucide-react";
import examples from "../../../../content/fr/examples/sous-espaces.json";
import { Button } from "../../../components/Button";
import { Segmented } from "../../../components/Choice";
import { ExpressionField } from "../../../components/math/ExpressionField";
import type { PageEntry } from "../../../curriculum/registry";
import { t } from "../../../i18n";
import styles from "../../../trace/Trace.module.css";
import { SolverPage } from "../../SolverPage";

type Space = "2" | "3" | "4";
interface Input {
  n: number;
  equations: string[];
}

const MAX_EQUATIONS = 3;
const COORDINATES = ["x", "y", "z", "t"];
const EMPTY: Input = { n: 3, equations: [""] };
const isBlank = (input: Input) => input.equations.every((equation) => equation.trim() === "");
const remember = () => [];

export default function SousEspacesPage({ page }: { page: PageEntry }) {
  return (
    <SolverPage<Input>
      page={page}
      solver="sous-espaces"
      initial={EMPTY}
      isBlank={isBlank}
      examples={examples as { id: string; name: string; input: Input }[]}
      actionLabel={t("sousespaces.action")}
      remember={remember}
      form={({ input, set }) => (
        <>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("sousespaces.input.space")}</span>
            <div className={styles.inputRow}>
              <Segmented<Space>
                label={t("sousespaces.input.space")}
                value={String(input.n) as Space}
                onChange={(space) => set({ n: Number(space) })}
                options={(["2", "3", "4"] as Space[]).map((value) => ({ value, label: t(`sousespaces.space.${value}`) }))}
              />
            </div>
          </div>
          <div className={styles.inputGroup}>
            <span className={styles.inputLabel}>{t("sousespaces.input.equations")}</span>
            {input.equations.map((equation, index) => (
              <ExpressionField
                key={index}
                kind="equation"
                variables={COORDINATES.slice(0, input.n)}
                value={equation}
                placeholder={t("sousespaces.input.placeholder")}
                label={t("sousespaces.input.equation", { index: index + 1 })}
                onChange={(value) => set({ equations: input.equations.map((previous, i) => (i === index ? value : previous)) })}
              />
            ))}
            <div className={styles.inputRow}>
              <Button variant="ghost" size="s" icon={<Plus />} disabled={input.equations.length >= MAX_EQUATIONS} onClick={() => set({ equations: [...input.equations, ""] })}>
                {t("sousespaces.equation.add")}
              </Button>
              <Button variant="ghost" size="s" icon={<Minus />} disabled={input.equations.length <= 1} onClick={() => set({ equations: input.equations.slice(0, -1) })}>
                {t("sousespaces.equation.remove")}
              </Button>
            </div>
          </div>
        </>
      )}
      practice={{}}
    />
  );
}
