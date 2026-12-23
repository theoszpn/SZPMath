// The names of the modifier keys, which differ on macOS (SPEC §9.7).
import { t } from "../i18n";

export const isMac = (): boolean => /Mac|iPhone|iPad/.test(navigator.platform);

/** `Ctrl`, or `⌘` on macOS, as written on the keyboard. */
export const modifierName = (): string => t(isMac() ? "keys.command" : "keys.ctrl");
