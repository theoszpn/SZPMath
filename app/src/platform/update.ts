// The update notice (SPEC §8.11). The desktop shell asks GitHub for the number of the latest
// version, at most once a day; this is the only request the app ever makes, and it can be turned
// off in the settings. The page itself makes no request: it asks the shell through the bridge,
// and the web build, which has no bridge, never checks.
import { useStore } from "../state/store";

interface UpdateBridge {
  /** The latest published version ("2.1.0"), or null when it could not be read. */
  latestVersion?: () => Promise<string | null>;
  /** Opens the download page in the system browser. */
  openReleases?: () => Promise<void>;
}

const bridge = (): UpdateBridge | undefined => (window as unknown as { szpmathDesktop?: UpdateBridge }).szpmathDesktop;

/** True in the desktop app, where the check exists. */
export const canCheckForUpdate = (): boolean => typeof bridge()?.latestVersion === "function";
export const openReleases = (): void => void bridge()?.openReleases?.();

const DAY = 24 * 60 * 60 * 1000;

interface Version {
  numbers: [number, number, number];
  /** Pre-release identifiers ("beta", "2"); empty for a final version. */
  pre: string[];
}

export function parseVersion(text: string): Version | null {
  const match = /^v?(\d+)\.(\d+)\.(\d+)(?:-([0-9A-Za-z.-]+))?$/.exec(text.trim());
  if (!match) return null;
  return { numbers: [Number(match[1]), Number(match[2]), Number(match[3])], pre: match[4] ? match[4].split(".") : [] };
}

/** True when `candidate` is a later version than `current` (semantic versioning order). Unreadable versions are never newer. */
export function isNewer(candidate: string, current: string): boolean {
  const [a, b] = [parseVersion(candidate), parseVersion(current)];
  if (!a || !b) return false;
  for (let i = 0; i < 3; i++) if (a.numbers[i] !== b.numbers[i]) return a.numbers[i]! > b.numbers[i]!;
  // A final version comes after its pre-releases.
  if (a.pre.length === 0 || b.pre.length === 0) return a.pre.length === 0 && b.pre.length > 0;
  for (let i = 0; i < Math.max(a.pre.length, b.pre.length); i++) {
    const [x, y] = [a.pre[i], b.pre[i]];
    if (x === y) continue;
    if (x === undefined || y === undefined) return y === undefined;
    const [nx, ny] = [/^\d+$/.test(x), /^\d+$/.test(y)];
    if (nx && ny) return Number(x) > Number(y);
    if (nx !== ny) return ny;
    return x > y;
  }
  return false;
}

/** Whether a check may be made now: the setting is on and the last one is at least a day old. */
export const checkDue = (enabled: boolean, lastAt: number, now: number): boolean => enabled && now - lastAt >= DAY;

/** The version to announce, if any: later than this one and not dismissed. */
export function versionToAnnounce(latest: string | null, current: string, dismissed: string | null, enabled: boolean): string | null {
  if (!enabled || !latest || latest === dismissed) return null;
  return isNewer(latest, current) ? latest.replace(/^v/, "") : null;
}

/** Asks once if a check is due. Never throws and never waits on anything the user sees. */
export async function checkForUpdate(now = Date.now()): Promise<void> {
  const { updateCheck, updateCheckedAt, set } = useStore.getState();
  const ask = bridge()?.latestVersion;
  if (!ask || !checkDue(updateCheck, updateCheckedAt, now)) return;
  // Stamped before the answer: offline or not, there is one request a day at most.
  set({ updateCheckedAt: now });
  try {
    const latest = await ask();
    if (latest && parseVersion(latest)) set({ updateLatest: latest });
  } catch {
    // Silent: no network, no notice.
  }
}
