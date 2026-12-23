// The buttons that sit next to every input: history, copy, paste (SPEC §8.6).
import { ClipboardPaste, Copy, History } from "lucide-react";
import { useRef, useState, type ReactNode } from "react";
import { t } from "../i18n";
import { IconButton } from "./Button";
import { Popover } from "./Surface";
import styles from "./InputActions.module.css";

export interface HistoryEntry {
  id: string;
  preview: ReactNode;
  /** Title of the page the entry was typed on. */
  source: string;
}

export function InputActions(props: { history: HistoryEntry[]; onPick: (id: string) => void; onCopy: () => void; onPaste: () => void; extra?: ReactNode }) {
  const anchor = useRef<HTMLSpanElement>(null);
  const [open, setOpen] = useState(false);
  return (
    <span className={styles.actions}>
      <span ref={anchor} data-tour="history">
        <IconButton size="s" label={t("ui.input.history")} active={open} onClick={() => setOpen(!open)}>
          <History />
        </IconButton>
      </span>
      <IconButton size="s" label={t("ui.input.copy")} onClick={props.onCopy}>
        <Copy />
      </IconButton>
      <IconButton size="s" label={t("ui.input.paste")} onClick={props.onPaste}>
        <ClipboardPaste />
      </IconButton>
      {props.extra}
      <Popover open={open} onClose={() => setOpen(false)} anchor={anchor.current} label={t("ui.input.history")}>
        {props.history.length === 0 ? (
          <p className={styles.empty}>{t("ui.input.historyEmpty")}</p>
        ) : (
          <ul className={styles.list}>
            {props.history.map((entry) => (
              <li key={entry.id}>
                <button type="button" className={styles.entry} onClick={() => { props.onPick(entry.id); setOpen(false); }}>
                  <span className={styles.preview}>{entry.preview}</span>
                  <span className={styles.source}>{entry.source}</span>
                </button>
              </li>
            ))}
          </ul>
        )}
      </Popover>
    </span>
  );
}
