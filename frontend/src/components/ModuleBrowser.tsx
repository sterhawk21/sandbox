import { useMemo, useState } from "react";
import { useModules } from "../api/hooks";
import type { ModuleMeta } from "../types/api";

interface Props {
  selectedId: string | null;
  onSelect: (m: ModuleMeta) => void;
}

export function ModuleBrowser({ selectedId, onSelect }: Props) {
  const { data, isLoading, error } = useModules();
  const [query, setQuery] = useState("");

  const grouped = useMemo(() => {
    const modules = (data ?? []).filter(
      (m) =>
        m.name.toLowerCase().includes(query.toLowerCase()) ||
        m.id.toLowerCase().includes(query.toLowerCase()),
    );
    const by: Record<string, ModuleMeta[]> = {};
    for (const m of modules) (by[m.category] ??= []).push(m);
    return by;
  }, [data, query]);

  return (
    <div className="flex h-full flex-col">
      <div className="border-b border-edge p-3">
        <h2 className="text-xs font-semibold uppercase tracking-wide text-slate-400">Modules</h2>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="search…"
          className="mt-2 w-full rounded bg-panelalt px-2 py-1 text-sm outline-none ring-1 ring-edge focus:ring-accent"
        />
      </div>
      <div className="flex-1 overflow-auto p-2">
        {isLoading && <p className="px-2 text-sm text-slate-500">Loading…</p>}
        {error && <p className="px-2 text-sm text-red-400">Backend offline?</p>}
        {Object.entries(grouped).map(([cat, mods]) => (
          <div key={cat} className="mb-3">
            <div className="px-2 py-1 text-[10px] font-semibold uppercase tracking-wider text-slate-500">
              {cat}
            </div>
            {mods.map((m) => (
              <button
                key={m.id}
                onClick={() => onSelect(m)}
                className={`block w-full rounded px-2 py-1.5 text-left text-sm transition ${
                  selectedId === m.id
                    ? "bg-accent/20 text-white ring-1 ring-accent"
                    : "hover:bg-panelalt"
                }`}
              >
                <div className="font-medium">{m.name}</div>
                <div className="truncate text-xs text-slate-500">{m.description}</div>
              </button>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
