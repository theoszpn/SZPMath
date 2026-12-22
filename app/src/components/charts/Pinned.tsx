// A drawing that can stay in view while what it illustrates is read (SPEC §9.4): beside the text
// when there is room, above it otherwise, where it can be folded to one line. Pinned by default;
// the choice holds for every page and is also in the settings.
import { ChevronDown, ChevronUp, Pin, PinOff } from "lucide-react";
import { useState, type ReactNode } from "react";
import { t } from "../../i18n";
import { useStore } from "../../state/store";
import { IconButton } from "../Button";
import { cx } from "../cx";
import styles from "./Charts.module.css";

export function Pinned({ children, extra }: { children: ReactNode; extra?: ReactNode }) {
  const pinned = useStore((s) => s.pinGraph);
  const set = useStore((s) => s.set);
  const [folded, setFolded] = useState(false);
  const closed = pinned && folded;
  return (
    <div className={cx(styles.pinnable, pinned && styles.pinned)} data-testid="pinnable" data-pinned={pinned || undefined} data-folded={closed || undefined}>
      <div className={styles.pinRow} data-print="hide">
        {closed && <span className={styles.pinTitle}>{t("ui.plane.title")}</span>}
        {extra}
        {pinned && (
          <IconButton size="s" label={t(folded ? "ui.plane.unfold" : "ui.plane.fold")} aria-expanded={!folded} onClick={() => setFolded(!folded)}>
            {folded ? <ChevronDown /> : <ChevronUp />}
          </IconButton>
        )}
        <IconButton size="s" label={t(pinned ? "ui.plane.unpin" : "ui.plane.pin")} active={pinned} onClick={() => set({ pinGraph: !pinned })}>
          {pinned ? <Pin /> : <PinOff />}
        </IconButton>
      </div>
      <div className={styles.pinBody} hidden={closed}>
        {children}
      </div>
    </div>
  );
}
