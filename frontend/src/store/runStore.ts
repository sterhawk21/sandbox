import { create } from "zustand";
import type {
  DataEvent,
  Envelope,
  HubEvent,
  LogEvent,
  LogLevel,
  ReadingEvent,
  ResultEvent,
} from "../types/events";

// High-frequency WebSocket writes live here (kept out of React Query), so the telemetry stream
// never thrashes the REST cache.

const LEVEL_ORDER: Record<LogLevel, number> = { RESULT: 0, INFO: 1, DEBUG: 2, TRACE: 3 };

export interface LogLine extends LogEvent {
  seq: number;
}

interface RunState {
  runId: string | null;
  moduleId: string | null;
  state: "idle" | "started" | "completed" | "error" | "cancelled";
  detail: string | null;
  logs: LogLine[];
  result: ResultEvent | null;
  dataEvents: DataEvent[];
  readings: ReadingEvent[];
  progress: { done: number; total: number; label?: string | null } | null;
  minLevel: LogLevel;

  begin: (runId: string, moduleId: string) => void;
  ingest: (env: Envelope) => void;
  setMinLevel: (level: LogLevel) => void;
  reset: () => void;
}

function emptyRun() {
  return {
    logs: [] as LogLine[],
    result: null as ResultEvent | null,
    dataEvents: [] as DataEvent[],
    readings: [] as ReadingEvent[],
    progress: null,
    detail: null,
  };
}

export const useRunStore = create<RunState>((set) => ({
  runId: null,
  moduleId: null,
  state: "idle",
  ...emptyRun(),
  minLevel: "INFO",

  begin: (runId, moduleId) =>
    set({ runId, moduleId, state: "started", ...emptyRun() }),

  ingest: (env: Envelope) =>
    set((s) => {
      const ev: HubEvent = env.event;
      switch (ev.type) {
        case "log":
          return { logs: [...s.logs, { ...ev, seq: env.seq }] };
        case "result":
          return { result: ev };
        case "data":
          return { dataEvents: [...s.dataEvents, ev] };
        case "reading":
          return { readings: [...s.readings, ev] };
        case "progress":
          return { progress: { done: ev.done, total: ev.total, label: ev.label } };
        case "state":
          return { state: ev.state, detail: ev.detail ?? null };
        default:
          return {};
      }
    }),

  setMinLevel: (level) => set({ minLevel: level }),
  reset: () => set({ runId: null, moduleId: null, state: "idle", ...emptyRun() }),
}));

export function passesLevel(line: LogLine, min: LogLevel): boolean {
  return LEVEL_ORDER[line.level] <= LEVEL_ORDER[min];
}
