import { useState } from "react";
import type { ModuleMeta } from "./types/api";
import { ModuleBrowser } from "./components/ModuleBrowser";
import { RunControls } from "./components/RunControls";
import { ResultPanel } from "./components/ResultPanel";
import { TelemetryPanel } from "./components/TelemetryPanel";
import { BoardCatalog } from "./components/BoardCatalog";
import { CaptureBrowser } from "./components/CaptureBrowser";

type Tab = "run" | "catalog";

export default function App() {
  const [selected, setSelected] = useState<ModuleMeta | null>(null);
  const [tab, setTab] = useState<Tab>("run");

  return (
    <div className="flex h-screen flex-col">
      <header className="flex items-center justify-between border-b border-edge bg-panel px-4 py-2">
        <div className="flex items-center gap-2">
          <span className="text-sm font-bold text-white">Tool Connector Hub</span>
          <span className="rounded bg-panelalt px-1.5 py-0.5 text-[10px] text-slate-500">
            local agent
          </span>
        </div>
        <nav className="flex gap-1 text-sm">
          {(["run", "catalog"] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`rounded px-3 py-1 capitalize ${
                tab === t ? "bg-accent/20 text-white ring-1 ring-accent" : "text-slate-400"
              }`}
            >
              {t}
            </button>
          ))}
        </nav>
      </header>

      <div className="flex min-h-0 flex-1">
        <aside className="w-72 shrink-0 border-r border-edge bg-panel">
          <ModuleBrowser selectedId={selected?.id ?? null} onSelect={setSelected} />
        </aside>

        <main className="min-h-0 flex-1 overflow-auto p-4">
          {tab === "run" ? (
            <div className="flex h-full flex-col gap-4">
              {selected ? (
                <RunControls module={selected} />
              ) : (
                <div className="rounded-lg border border-dashed border-edge p-8 text-center text-sm text-slate-600">
                  Select a module from the left to begin.
                </div>
              )}
              <div className="grid min-h-0 flex-1 grid-cols-2 gap-4">
                <ResultPanel />
                <TelemetryPanel />
              </div>
            </div>
          ) : (
            <div className="grid grid-cols-2 gap-4">
              <BoardCatalog />
              <CaptureBrowser />
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
