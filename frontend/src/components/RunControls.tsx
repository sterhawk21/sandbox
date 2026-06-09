import { useState } from "react";
import type { ModuleMeta, TransportConfig } from "../types/api";
import { useStartRun } from "../api/hooks";
import { openRunSocket } from "../lib/ws";
import { useRunStore } from "../store/runStore";
import { ParamForm } from "./ParamForm";

interface Props {
  module: ModuleMeta;
}

export function RunControls({ module }: Props) {
  const [values, setValues] = useState<Record<string, unknown>>({});
  const [simulated, setSimulated] = useState(true);
  const startRun = useStartRun();
  const begin = useRunStore((s) => s.begin);
  const runState = useRunStore((s) => s.state);

  async function handleRun() {
    const transports: Record<string, TransportConfig> = {};
    for (const req of module.transports) {
      transports[req.name] = { kind: req.kind, simulated, options: {} };
    }
    const res = await startRun.mutateAsync({
      module_id: module.id,
      params: values,
      transports,
    });
    begin(res.run_id, module.id);
    openRunSocket(res.run_id);
  }

  const busy = runState === "started";

  return (
    <div className="space-y-3 rounded-lg border border-edge bg-panel p-4">
      <div className="flex items-center justify-between">
        <div>
          <h3 className="text-sm font-semibold text-white">{module.name}</h3>
          <p className="text-xs text-slate-500">{module.description}</p>
        </div>
        <div className="flex items-center gap-3">
          <label className="flex items-center gap-1.5 text-xs text-slate-400">
            <input
              type="checkbox"
              checked={simulated}
              onChange={(e) => setSimulated(e.target.checked)}
              className="h-3.5 w-3.5 accent-accent"
            />
            Simulated
          </label>
          <button
            onClick={handleRun}
            disabled={busy}
            className="rounded bg-accent px-4 py-1.5 text-sm font-semibold text-black disabled:opacity-40"
          >
            {busy ? "Running…" : "Run"}
          </button>
        </div>
      </div>
      <div className="flex flex-wrap gap-1 text-[10px] text-slate-500">
        {module.transports.map((t) => (
          <span key={t.name} className="rounded bg-panelalt px-1.5 py-0.5 ring-1 ring-edge">
            {t.kind}:{t.name}
          </span>
        ))}
      </div>
      <ParamForm params={module.params} values={values} onChange={setValues} />
      {startRun.isError && (
        <p className="text-xs text-red-400">{(startRun.error as Error).message}</p>
      )}
    </div>
  );
}
