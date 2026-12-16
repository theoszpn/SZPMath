// A drawing that can stay at the top of what is read under it (SPEC §9.4). Pinned by default;
// the choice holds for every page and is also in the settings.
import { Pin, PinOff } from "lucide-react";
import type { ReactNode } from "react";
import { t } from "../../i18n";
import { useStore } from "../../state/store";
import { IconButton } from "../Button";
import { cx } from "../cx";
import styles from "./Charts.module.css";

export function Pinned({ children }: { children: ReactNode }) {
  const pinned = useStore((s) => s.pinGraph);
  const set = useStore((s) => s.set);
  return (
    <div className={cx(styles.pinnable, pinned && styles.pinned)} data-testid="pinnable" data-pinned={pinned || undefined}>
      <div className={styles.pinRow} data-print="hide">
        <IconButton size="s" label={t(pinned ? "ui.plane.unpin" : "ui.plane.pin")} active={pinned} onClick={() => set({ pinGraph: !pinned })}>
          {pinned ? <Pin /> : <PinOff />}
        </IconButton>
      </div>
      {children}
    </div>
  );
}
