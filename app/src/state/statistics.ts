// What the Statistiques page and the home page compute from the recorded practice answers
// (SPEC §8.10). Pure functions of the records: no storage, no text.
import type { AttemptRecord } from "../platform/storage";

export interface Summary {
  answered: number;
  /** Share of answers marked correct, between 0 and 1. */
  success: number;
  /** Share of questions answered correctly at the first answer, without help; null when no first answer is recorded. */
  firstTry: number | null;
}

const right = (attempt: AttemptRecord) => attempt.verdict !== "incorrect";
/** Records made before `first` existed count as first answers unless help was used. */
const isFirst = (attempt: AttemptRecord) => attempt.first ?? !attempt.helped;

export function summarise(attempts: AttemptRecord[]): Summary {
  const firsts = attempts.filter(isFirst);
  return {
    answered: attempts.length,
    success: attempts.length ? attempts.filter(right).length / attempts.length : 0,
    firstTry: firsts.length ? firsts.filter((a) => right(a) && !a.helped).length / firsts.length : null,
  };
}

export type Trend = "up" | "down" | "flat";
const TREND_WINDOW = 10;
const TREND_MINIMUM = 4;
const TREND_STEP = 0.1;

/** The last answers compared with those just before; null while there are too few to compare. */
export function trend(attempts: AttemptRecord[]): Trend | null {
  const ordered = [...attempts].sort((a, b) => a.at - b.at);
  const recent = ordered.slice(-TREND_WINDOW);
  const before = ordered.slice(-2 * TREND_WINDOW, -TREND_WINDOW);
  if (recent.length < TREND_MINIMUM || before.length < TREND_MINIMUM) return null;
  const change = summarise(recent).success - summarise(before).success;
  return change > TREND_STEP ? "up" : change < -TREND_STEP ? "down" : "flat";
}

export interface GroupStat extends Summary {
  key: string;
  trend: Trend | null;
  /** Time of the last answer. */
  last: number;
}

function group(attempts: AttemptRecord[], keyOf: (attempt: AttemptRecord) => string[]): GroupStat[] {
  const groups = new Map<string, AttemptRecord[]>();
  for (const attempt of attempts) {
    for (const key of keyOf(attempt)) {
      const list = groups.get(key);
      if (list) list.push(attempt);
      else groups.set(key, [attempt]);
    }
  }
  return [...groups.entries()].map(([key, list]) => ({ key, ...summarise(list), trend: trend(list), last: Math.max(...list.map((a) => a.at)) }));
}

/** One line per page ("module/page"), in no particular order. */
export const byPage = (attempts: AttemptRecord[]): GroupStat[] => group(attempts, (a) => [a.page]);
/** One line per module. */
export const byModule = (attempts: AttemptRecord[]): GroupStat[] => group(attempts, (a) => [a.page.split("/")[0]!]);

export interface ConceptStat extends Summary {
  id: string;
  /** Pages where a question on this concept was answered wrongly, most often first. */
  pages: string[];
}

const WEAK_MINIMUM = 3;
const WEAK_BELOW = 0.8;

/** Concepts answered at least three times with less than 80 % of success, weakest first. */
export function weakestConcepts(attempts: AttemptRecord[], limit = 6): ConceptStat[] {
  return group(attempts, (a) => a.concepts)
    .filter((stat) => stat.answered >= WEAK_MINIMUM && stat.success < WEAK_BELOW)
    .sort((a, b) => a.success - b.success || b.answered - a.answered || a.key.localeCompare(b.key))
    .slice(0, limit)
    .map(({ key, answered, success, firstTry }) => {
      const missed = new Map<string, number>();
      for (const attempt of attempts) {
        if (!right(attempt) && attempt.concepts.includes(key)) missed.set(attempt.page, (missed.get(attempt.page) ?? 0) + 1);
      }
      return { id: key, answered, success, firstTry, pages: [...missed.entries()].sort((a, b) => b[1] - a[1]).map(([page]) => page) };
    });
}

export interface Week {
  /** Monday of the week, local time, at midnight. */
  start: number;
  answered: number;
  correct: number;
}

function monday(time: number): Date {
  const date = new Date(time);
  date.setHours(0, 0, 0, 0);
  date.setDate(date.getDate() - ((date.getDay() + 6) % 7));
  return date;
}

/** Answers per week over the last weeks, oldest first, the current week last. */
export function weeklyActivity(attempts: AttemptRecord[], now: number, weeks = 8): Week[] {
  const out: Week[] = [];
  const cursor = monday(now);
  for (let i = 0; i < weeks; i++) {
    out.unshift({ start: cursor.getTime(), answered: 0, correct: 0 });
    cursor.setDate(cursor.getDate() - 7);
  }
  for (const attempt of attempts) {
    const start = monday(attempt.at).getTime();
    const week = out.find((w) => w.start === start);
    if (!week) continue;
    week.answered += 1;
    if (right(attempt)) week.correct += 1;
  }
  return out;
}

export interface Session {
  page: string;
  start: number;
  answered: number;
  correct: number;
}

const SESSION_GAP = 30 * 60 * 1000;

/** Runs of answers on one page with less than half an hour between two answers, latest first. */
export function sessions(attempts: AttemptRecord[], limit = 8): Session[] {
  const out: Session[] = [];
  let lastAt = 0;
  for (const attempt of [...attempts].sort((a, b) => a.at - b.at)) {
    const current = out[out.length - 1];
    if (current && current.page === attempt.page && attempt.at - lastAt < SESSION_GAP) {
      current.answered += 1;
      if (right(attempt)) current.correct += 1;
    } else {
      out.push({ page: attempt.page, start: attempt.at, answered: 1, correct: right(attempt) ? 1 : 0 });
    }
    lastAt = attempt.at;
  }
  return out.reverse().slice(0, limit);
}

export interface Suggestion {
  /** "module/page". */
  page: string;
  /** `weak`: practised with a low success rate; `untried`: opened but never practised; `next`: follows the pages already practised. */
  reason: "weak" | "untried" | "next";
}

/**
 * What to practise next. `practisable` lists the pages that have a practice mode, in the order of
 * the curriculum; `visited` the pages opened recently, latest first. Null when nothing is recorded.
 */
export function suggestion(attempts: AttemptRecord[], visited: string[], practisable: string[]): Suggestion | null {
  const stats = byPage(attempts).filter((stat) => practisable.includes(stat.key));
  const weak = stats.filter((stat) => stat.answered >= WEAK_MINIMUM && stat.success < WEAK_BELOW).sort((a, b) => a.success - b.success || b.last - a.last)[0];
  if (weak) return { page: weak.key, reason: "weak" };
  const done = new Set(stats.map((stat) => stat.key));
  const untried = visited.find((page) => practisable.includes(page) && !done.has(page));
  if (untried) return { page: untried, reason: "untried" };
  const latest = [...stats].sort((a, b) => b.last - a.last)[0];
  if (!latest) return null;
  // The first page not yet practised after the last one worked on, staying in its module when possible.
  const from = practisable.indexOf(latest.key);
  const module = latest.key.split("/")[0];
  const rest = [...practisable.slice(from + 1), ...practisable.slice(0, from)].filter((page) => !done.has(page));
  const next = rest.find((page) => page.split("/")[0] === module) ?? rest[0];
  return next ? { page: next, reason: "next" } : null;
}
