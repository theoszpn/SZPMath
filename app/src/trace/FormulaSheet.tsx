// Formula sheets (SPEC §8.5): reference tables a page keeps behind its `Formulaire` button.
// A sheet is data in content/fr/formulas/<page>.json; a page that has none shows no button.
import { useEffect, useMemo, useState, type ReactNode } from "react";
import { useSearchParams } from "react-router-dom";
import { MathBlock } from "../components/math/tex";
import { SideSheet } from "../components/Surface";
import { FORMULAS_PARAM, formulaSheets } from "../content/formulas";
import { t } from "../i18n";
import { ContentLine, ContentText } from "./RichText";
import styles from "./Trace.module.css";

/** The formula sheet of a page, if it has one: `open` goes to the page header, `element` to the page body. */
export function useFormulaSheet(id: string): { open: (() => void) | undefined; element: ReactNode } {
  const sheet = formulaSheets[id];
  const [params, setParams] = useSearchParams();
  const asked = params.has(FORMULAS_PARAM);
  const [shown, setShown] = useState(asked);
  // A search result for the sheet opens the page with the sheet shown.
  useEffect(() => {
    if (asked) setShown(true);
  }, [asked]);
  const close = () => {
    setShown(false);
    if (asked) setParams((current) => { current.delete(FORMULAS_PARAM); return current; }, { replace: true });
  };
  const open = useMemo(() => (sheet ? () => setShown(true) : undefined), [sheet]);
  const element = sheet ? (
    <SideSheet open={shown} onClose={close} title={sheet.title} closeLabel={t("ui.close")}>
      <div className={styles.formulas} data-testid="formula-sheet">
        {sheet.sections.map((section) => (
          <section key={section.title} className={styles.formulaSection}>
            <h3 className={styles.formulaTitle}>
              <ContentLine source={section.title} />
            </h3>
            {section.rows.map((row) => (
              <div key={row.label} className={styles.formulaRow}>
                <ContentText source={row.label} />
                {row.formula && <MathBlock latex={row.formula} align="start" />}
                {row.text && (
                  <div className={styles.formulaText}>
                    <ContentText source={row.text} />
                  </div>
                )}
              </div>
            ))}
            {section.note && (
              <div className={styles.formulaNote}>
                <ContentText source={section.note} />
              </div>
            )}
          </section>
        ))}
      </div>
    </SideSheet>
  ) : null;
  return { open, element };
}
