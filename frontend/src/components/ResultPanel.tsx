import { useState } from "react";
import { useRunStore } from "../store/runStore";
import { useBoards, useSaveCapture } from "../api/hooks";
import type { CaptureRole } from "../types/api";

// The concise "intent" output: headline result, captured data, live instrument readings, and the
// "Save as capture" action that feeds the catalog / comparison workflow.
export function ResultPanel() {
  const { runId, result, dataEvents, readings, state, detail } = useRunStore();
  const { data: boards } = useBoards();
  const saveCapture = useSaveCapture();
  const [name, setName] = useState("");
  const [role, setRole] = useState<CaptureRole>("adhoc");
  const [boardId, setBoardId] = useState<string>("");

  return (
    <div className="flex h-full flex-col rounded-lg border border-edge bg-panel">
      <div className="flex items-center justify-between border-b border-edge px-4 py-2">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-400">Result</h3>
        <StatePill state={state} detail={detail} />
      </div>
      <div className="flex-1 space-y-4 overflow-auto p-4 text-sm">
        {!result && state === "idle" && (
          <p className="text-slate-600">Run a module to see its concise result here.</p>
        )}
        {result && (
          <div>
            <div className="text-base font-semibold text-white">{result.summary}</div>
            <table className="mt-2 w-full text-xs">
              <tbody>
                {Object.entries(result.fields).map(([k, v]) => (
                  <tr key={k} className="border-b border-edge/50">
                    <td className="py-1 pr-3 text-slate-500">{k}</td>
                    <td className="py-1 font-mono text-slate-200">
                      {typeof v === "object" ? JSON.stringify(v) : String(v)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}

        {readings.length > 0 && (
          <div>
            <div className="mb-1 text-xs font-semibold text-slate-400">
              Live readings ({readings.length})
            </div>
            <div className="font-mono text-2xl text-accent">
              {readings[readings.length - 1].value} {readings[readings.length - 1].unit}
            </div>
          </div>
        )}

        {dataEvents.map((d, i) => (
          <div key={i}>
            <div className="mb-1 text-xs font-semibold text-slate-400">
              {d.name} <span className="text-slate-600">({d.encoding})</span>
            </div>
            <pre className="max-h-40 overflow-auto rounded bg-panelalt p-2 font-mono text-[11px] text-slate-300">
              {d.data || "(empty)"}
            </pre>
          </div>
        ))}

        {runId && dataEvents.length > 0 && (
          <div className="space-y-2 rounded border border-edge bg-panelalt p-3">
            <div className="text-xs font-semibold text-slate-400">Save as capture</div>
            <div className="grid grid-cols-3 gap-2">
              <input
                placeholder="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                className="rounded bg-panel px-2 py-1 text-xs ring-1 ring-edge"
              />
              <select
                value={role}
                onChange={(e) => setRole(e.target.value as CaptureRole)}
                className="rounded bg-panel px-2 py-1 text-xs ring-1 ring-edge"
              >
                <option value="adhoc">adhoc</option>
                <option value="reference">reference (known-good)</option>
                <option value="under_test">under_test</option>
              </select>
              <select
                value={boardId}
                onChange={(e) => setBoardId(e.target.value)}
                className="rounded bg-panel px-2 py-1 text-xs ring-1 ring-edge"
              >
                <option value="">— no board —</option>
                {(boards ?? []).map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.name}
                  </option>
                ))}
              </select>
            </div>
            <button
              disabled={!name || saveCapture.isPending}
              onClick={() =>
                saveCapture.mutate({
                  run_id: runId,
                  name,
                  role,
                  board_id: boardId || null,
                })
              }
              className="rounded bg-accent px-3 py-1 text-xs font-semibold text-black disabled:opacity-40"
            >
              {saveCapture.isPending ? "Saving…" : "Save"}
            </button>
            {saveCapture.isSuccess && <span className="ml-2 text-xs text-green-400">Saved ✓</span>}
          </div>
        )}
      </div>
    </div>
  );
}

function StatePill({ state, detail }: { state: string; detail: string | null }) {
  const color =
    state === "completed"
      ? "text-green-400"
      : state === "error"
        ? "text-red-400"
        : state === "started"
          ? "text-accent"
          : "text-slate-500";
  return (
    <span className={`text-xs ${color}`} title={detail ?? undefined}>
      {state}
    </span>
  );
}
