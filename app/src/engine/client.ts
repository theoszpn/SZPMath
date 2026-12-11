// The only way the interface talks to the mathematical core.
import type { EngineError, EngineResponse, EngineTimings, EngineVersions, Preview, PreviewKind, SolveOptions, Trace, Verdict } from "./protocol";

export type EngineState =
  | { status: "loading" }
  | { status: "ready"; versions: EngineVersions; timings: EngineTimings }
  | { status: "failed"; detail: string };

type Listener = (state: EngineState) => void;

export class EngineRequestError extends Error {
  constructor(readonly error: EngineError) {
    super(error.messageKey);
  }
}

class EngineClient {
  private worker: Worker | undefined;
  private state: EngineState = { status: "loading" };
  private listeners = new Set<Listener>();
  private pending = new Map<number, { resolve: (payload: unknown) => void; reject: (error: Error) => void }>();
  private nextId = 1;

  /** Starts the engine in the background. Safe to call more than once. */
  start(): void {
    if (this.worker) return;
    this.worker = new Worker(new URL("./worker.ts", import.meta.url), { type: "module" });
    this.worker.onmessage = (event: MessageEvent<EngineResponse>) => this.receive(event.data);
    this.worker.onerror = (event) => this.setState({ status: "failed", detail: event.message });
    this.worker.postMessage({ type: "init", baseUrl: document.baseURI });
  }

  getState(): EngineState {
    return this.state;
  }

  subscribe(listener: Listener): () => void {
    this.listeners.add(listener);
    return () => this.listeners.delete(listener);
  }

  solve(page: string, input: unknown, options: SolveOptions): Promise<Trace> {
    return this.request<Trace>({ type: "solve", page, input, options });
  }

  /** The rendered form of what is being typed, or the reason it is not valid. */
  preview(kind: PreviewKind, text: string, variables?: string[]): Promise<Preview> {
    return this.request<Preview>({ type: "preview", kind, text, variables, options: { locale: "fr", rounding: 2 } });
  }

  /** Marks a practice answer. `context` is the state the answer applies to. */
  check(page: string, kind: string, answer: unknown, context: unknown): Promise<Verdict> {
    return this.request<Verdict>({ type: "check", page, kind, answer, context });
  }

  /** A new exercise for a page. The same level and seed give the same exercise. */
  generate<T>(page: string, level: number, seed: number): Promise<T> {
    return this.request<T>({ type: "generate", page, level, seed });
  }

  private request<T>(message: Record<string, unknown>): Promise<T> {
    const id = this.nextId++;
    return new Promise<T>((resolve, reject) => {
      this.pending.set(id, { resolve: resolve as (payload: unknown) => void, reject });
      this.worker?.postMessage({ ...message, id });
    });
  }

  private receive(message: EngineResponse): void {
    if (message.type === "ready") {
      this.setState({ status: "ready", versions: message.versions, timings: message.timings });
    } else if (message.type === "failed") {
      this.setState({ status: "failed", detail: message.detail });
    } else {
      const request = this.pending.get(message.id);
      this.pending.delete(message.id);
      if (message.type === "result") request?.resolve(message.payload);
      else request?.reject(new EngineRequestError(message));
    }
  }

  private setState(state: EngineState): void {
    this.state = state;
    this.listeners.forEach((listener) => listener(state));
  }
}

export const engine = new EngineClient();
