import type { ParamSpec } from "../types/api";

interface Props {
  params: ParamSpec[];
  values: Record<string, unknown>;
  onChange: (values: Record<string, unknown>) => void;
}

// Renders a module's typed parameter schema into a form automatically.
export function ParamForm({ params, values, onChange }: Props) {
  const set = (name: string, value: unknown) => onChange({ ...values, [name]: value });

  if (params.length === 0) {
    return <p className="text-xs text-slate-500">This module takes no parameters.</p>;
  }

  return (
    <div className="grid grid-cols-2 gap-3">
      {params.map((p) => {
        const value = (values[p.name] ?? p.default ?? "") as string | number;
        return (
          <label key={p.name} className="flex flex-col gap-1 text-xs">
            <span className="text-slate-400">
              {p.label}
              {p.required && <span className="text-accent"> *</span>}
            </span>
            {p.type === "enum" ? (
              <select
                value={String(value)}
                onChange={(e) => set(p.name, e.target.value)}
                className="rounded bg-panelalt px-2 py-1 text-sm ring-1 ring-edge focus:ring-accent"
              >
                {(p.choices ?? []).map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            ) : p.type === "bool" ? (
              <input
                type="checkbox"
                checked={Boolean(values[p.name] ?? p.default)}
                onChange={(e) => set(p.name, e.target.checked)}
                className="h-4 w-4 accent-accent"
              />
            ) : (
              <input
                value={String(value)}
                onChange={(e) => set(p.name, e.target.value)}
                className={`rounded bg-panelalt px-2 py-1 text-sm ring-1 ring-edge focus:ring-accent ${
                  p.type === "hex" ? "font-mono" : ""
                }`}
              />
            )}
            {p.help && <span className="text-[10px] text-slate-600">{p.help}</span>}
          </label>
        );
      })}
    </div>
  );
}
