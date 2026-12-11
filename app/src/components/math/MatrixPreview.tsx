// A small, plain rendering of a typed matrix (history entries): the raw entries, as typed.
import styles from "./Inputs.module.css";

export function MatrixPreview(props: { rows: string[][]; augmented?: number }) {
  const cols = props.rows[0]?.length ?? 0;
  const split = props.augmented ? cols - props.augmented : -1;
  return (
    <span className={styles.matrixPreview} style={{ gridTemplateColumns: `repeat(${cols}, auto)` }}>
      {props.rows.flatMap((row, r) =>
        row.map((cell, c) => (
          <span key={`${r},${c}`} data-bar={c === split || undefined}>
            {cell || "0"}
          </span>
        )),
      )}
    </span>
  );
}
