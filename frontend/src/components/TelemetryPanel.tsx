import { useEffect, useRef } from "react";
import { passesLevel, useRunStore } from "../store/runStore";
import type { LogLevel } from "../types/events";

const LEVELS: LogLevel[] = ["RESULT", "INFO", "DEBUG", "TRACE"];
const LEVEL_COLOR: Record<LogLevel, string> = {
  RESULT: "text-green-400",
  INFO: "text-slate-300",
  DEBUG: "text-amber-400",
  TRACE: "text-slate-500",
};

// The deep, verbose debug view — the whole reason this hub exists is to surface more than the
// concise result, so you can debug the tool itself. Filtering is client-side; the server already
// streamed every level.
export function TelemetryPanel() {
  const { logs, minLevel, setMinLevel, progress } = useRunStore();
  const bottomRef = useRef<HTMLDivElement>(null);
  const visible = logs.filter((l) => passesLevel(l, minLevel));

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: "end" });
  }, [logs.length]);

  return (
    <div className="flex h-full flex-col rounded-lg border border-edge bg-panel">
      <div className="flex items-center justify-between border-b border-edge px-4 py-2">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-400">
          Telemetry <span className="text-slate-600">({visible.length})</span>
        </h3>
        <select
          value={minLevel}
          onChange={(e) => setMinLevel(e.target.value as LogLevel)}
          className="rounded bg-panelalt px-2 py-0.5 text-xs ring-1 ring-edge"
        >
          {LEVELS.map((l) => (
            <option key={l} value={l}>
              ≤ {l}
            </option>
          ))}
        </select>
      </div>
      {progress && (
        <div className="border-b border-edge px-4 py-1.5">
          <div className="mb-1 flex justify-between text-[10px] text-slate-500">
            <span>{progress.label ?? "progress"}</span>
            <span>
              {progress.done}/{progress.total}
            </span>
          </div>
          <div className="h-1.5 overflow-hidden rounded bg-panelalt">
            <div
              className="h-full bg-accent transition-all"
              style={{ width: `${(progress.done / Math.max(progress.total, 1)) * 100}%` }}
            />
          </div>
        </div>
      )}
      <div className="flex-1 overflow-auto p-2 font-mono text-[11px] leading-relaxed">
        {visible.length === 0 && (
          <p className="px-2 text-slate-600">No telemetry at this verbosity.</p>
        )}
        {visible.map((l) => (
          <div key={l.seq} className="flex gap-2 px-1">
            <span className={`w-12 shrink-0 ${LEVEL_COLOR[l.level]}`}>{l.level}</span>
            <span className="text-slate-300">{l.message}</span>
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
