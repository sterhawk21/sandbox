// TS mirror of hub/core/events.py — the telemetry discriminated union.
// Keep in lockstep with the backend (later: generate from OpenAPI via openapi-typescript).

export type LogLevel = "RESULT" | "INFO" | "DEBUG" | "TRACE";

export interface LogEvent {
  type: "log";
  level: LogLevel;
  message: string;
}
export interface ProgressEvent {
  type: "progress";
  done: number;
  total: number;
  label?: string | null;
}
export interface DataEvent {
  type: "data";
  name: string;
  encoding: "hex" | "utf8" | "base64";
  data: string;
}
export interface ReadingEvent {
  type: "reading";
  name: string;
  value: number;
  unit: string;
}
export interface ResultEvent {
  type: "result";
  summary: string;
  fields: Record<string, unknown>;
}
export interface RunStateEvent {
  type: "state";
  state: "started" | "completed" | "error" | "cancelled";
  detail?: string | null;
}

export type HubEvent =
  | LogEvent
  | ProgressEvent
  | DataEvent
  | ReadingEvent
  | ResultEvent
  | RunStateEvent;

export interface Envelope {
  run_id: string;
  seq: number;
  ts: number;
  event: HubEvent;
}
