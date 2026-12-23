// The app drawn small, in a given theme: what a theme tile shows.
import styles from "./welcome.module.css";

export function Miniature({ theme }: { theme: "light" | "dark" }) {
  return (
    <span className={styles.mini} data-theme={theme} aria-hidden>
      <span className={styles.miniSide}>
        <i className={styles.miniMark} />
        <i />
        <i />
        <i />
      </span>
      <span className={styles.miniMain}>
        <span className={styles.miniBar}>
          <i className={styles.miniPill} />
          <i />
          <i />
        </span>
        <span className={styles.miniPage}>
          <span className={styles.miniCard}>
            <i />
            <i />
            <i className={styles.miniButton} />
          </span>
          <span className={styles.miniCard}>
            <i />
            <i className={styles.miniValue} />
            <i />
          </span>
        </span>
      </span>
    </span>
  );
}
