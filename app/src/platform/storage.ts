// Local records that grow over time: input history and practice attempts (SPEC §8.6, §8.10).
// IndexedDB, behind this one interface. Nothing ever leaves the machine.

export interface HistoryRecord {
  id?: number;
  /** What kind of field it came from: entries are offered only to fields of the same type. */
  type: "matrix" | "vector" | "table" | "expression";
  value: unknown;
  /** "module/page" where it was typed. */
  page: string;
  at: number;
}

export interface AttemptRecord {
  id?: number;
  page: string;
  kind: string;
  /** Concepts the question exercises, for the "weakest concepts" view. */
  concepts: string[];
  verdict: "correct" | "valid-alternative" | "incorrect";
  /** True when the answer came after the correction or the step-by-step help. */
  helped: boolean;
  /** True for the first answer given to a question (absent from records made before 2.0). */
  first?: boolean;
  at: number;
}

type StoreName = "history" | "attempts";

let database: Promise<IDBDatabase> | undefined;

function open(): Promise<IDBDatabase> {
  database ??= new Promise((resolve, reject) => {
    const request = indexedDB.open("szpmath", 1);
    request.onupgradeneeded = () => {
      for (const name of ["history", "attempts"] as StoreName[]) {
        if (!request.result.objectStoreNames.contains(name)) request.result.createObjectStore(name, { keyPath: "id", autoIncrement: true });
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(request.error);
  });
  return database;
}

function run<T>(store: StoreName, mode: IDBTransactionMode, action: (objects: IDBObjectStore) => IDBRequest<T>): Promise<T> {
  return open().then(
    (db) =>
      new Promise<T>((resolve, reject) => {
        const request = action(db.transaction(store, mode).objectStore(store));
        request.onsuccess = () => resolve(request.result);
        request.onerror = () => reject(request.error);
      }),
  );
}

const listeners = new Set<() => void>();
/** Called whenever records change, so that views can refresh. */
export function onStorageChange(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}
const changed = () => listeners.forEach((listener) => listener());

export async function addHistory(record: Omit<HistoryRecord, "id" | "at">): Promise<void> {
  const all = await run<HistoryRecord[]>("history", "readonly", (s) => s.getAll());
  const same = all.filter((r) => r.type === record.type && JSON.stringify(r.value) === JSON.stringify(record.value));
  for (const duplicate of same) await run("history", "readwrite", (s) => s.delete(duplicate.id!));
  await run("history", "readwrite", (s) => s.add({ ...record, at: Date.now() }));
  // Keep the history short: the most recent 40 entries per type.
  const kept = all.filter((r) => r.type === record.type && !same.includes(r)).sort((a, b) => b.at - a.at);
  for (const old of kept.slice(39)) await run("history", "readwrite", (s) => s.delete(old.id!));
  changed();
}

export async function listHistory(type: HistoryRecord["type"]): Promise<HistoryRecord[]> {
  const all = await run<HistoryRecord[]>("history", "readonly", (s) => s.getAll());
  return all.filter((r) => r.type === type).sort((a, b) => b.at - a.at);
}

export async function addAttempt(record: Omit<AttemptRecord, "id" | "at">): Promise<void> {
  await run("attempts", "readwrite", (s) => s.add({ ...record, at: Date.now() }));
  changed();
}

export function listAttempts(): Promise<AttemptRecord[]> {
  return run<AttemptRecord[]>("attempts", "readonly", (s) => s.getAll());
}

/** Forgets the practice results and keeps the input history. */
export async function clearAttempts(): Promise<void> {
  await run("attempts", "readwrite", (s) => s.clear());
  changed();
}

export async function clearRecords(): Promise<void> {
  await run("history", "readwrite", (s) => s.clear());
  await run("attempts", "readwrite", (s) => s.clear());
  changed();
}
