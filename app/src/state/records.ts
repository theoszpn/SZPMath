// Hooks over the local records (history, practice attempts).
import { useEffect, useState } from "react";
import { listAttempts, listHistory, onStorageChange, type AttemptRecord, type HistoryRecord } from "../platform/storage";

function useRecords<T>(load: () => Promise<T[]>, key: string): T[] {
  const [records, setRecords] = useState<T[]>([]);
  useEffect(() => {
    let live = true;
    const refresh = () => void load().then((next) => live && setRecords(next), () => undefined);
    refresh();
    const stop = onStorageChange(refresh);
    return () => {
      live = false;
      stop();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);
  return records;
}

export const useHistory = (type: HistoryRecord["type"]): HistoryRecord[] => useRecords(() => listHistory(type), type);
export const useAttempts = (): AttemptRecord[] => useRecords(listAttempts, "attempts");

export interface AttemptSummary {
  answered: number;
  /** Share of answers marked correct, between 0 and 1. */
  success: number;
}

export function summarise(attempts: AttemptRecord[]): AttemptSummary {
  const right = attempts.filter((a) => a.verdict !== "incorrect").length;
  return { answered: attempts.length, success: attempts.length ? right / attempts.length : 0 };
}
