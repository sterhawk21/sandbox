import { useState } from "react";
import { useCaptures, useCreateComparison } from "../api/hooks";
import type { Capture } from "../types/api";

// Stored captures + the flagship comparison: pick a reference (known-good) and a test (suspect)
// capture, diff them, and see which function/arbitration-id is missing or changed on the bad board.
export function CaptureBrowser() {
  const { data: captures } = useCaptures();
  const compare = useCreateComparison();
  const [ref, setRef] = useState<string>("");
  const [test, setTest] = useState<string>("");
  const [diff, setDiff] = useState<Record<string, unknown> | null>(null);

  async function runCompare() {
    const res = await compare.mutateAsync({
      reference_capture_id: ref,
      test_capture_id: test,
    });
    setDiff(JSON.parse(res.result_json));
  }

  const roleColor = (c: Capture) =>
    c.role === "reference"
      ? "text-green-400"
      : c.role === "under_test"
        ? "text-amber-400"
        : "text-slate-500";

  return (
    <div className="rounded-lg border border-edge bg-panel p-4">
      <h3 className="mb-3 text-xs font-semibold uppercase tracking-wide text-slate-400">
        Captures & comparison
      </h3>
      <div className="mb-3 max-h-40 space-y-1 overflow-auto">
        {(captures ?? []).map((c) => (
          <div
            key={c.id}
            className="flex items-center justify-between rounded bg-panelalt px-3 py-1.5 text-sm"
          >
            <span className="text-slate-200">{c.name}</span>
            <span className={`font-mono text-xs ${roleColor(c)}`}>{c.role}</span>
          </div>
        ))}
        {captures?.length === 0 && (
          <p className="text-xs text-slate-600">No captures yet — run a module and Save.</p>
        )}
      </div>

      <div className="grid grid-cols-2 gap-2">
        <CaptureSelect label="Reference (good)" captures={captures ?? []} value={ref} onChange={setRef} />
        <CaptureSelect label="Test (suspect)" captures={captures ?? []} value={test} onChange={setTest} />
      </div>
      <button
        disabled={!ref || !test || ref === test || compare.isPending}
        onClick={runCompare}
        className="mt-2 rounded bg-accent px-3 py-1 text-sm font-semibold text-black disabled:opacity-40"
      >
        {compare.isPending ? "Comparing…" : "Compare"}
      </button>

      {diff && (
        <div className="mt-3 rounded border border-edge bg-panelalt p-3 text-xs">
          {diff.identical ? (
            <p className="text-green-400">Captures are identical.</p>
          ) : diff.kind === "map" ? (
            <div className="space-y-1">
              <DiffRow label="Dead on bad card (good-only)" items={diff.only_in_reference as string[]} color="text-red-400" />
              <DiffRow label="Extra on bad card" items={diff.only_in_test as string[]} color="text-amber-400" />
              <DiffRow label="Changed" items={Object.keys((diff.changed as object) ?? {})} color="text-amber-300" />
            </div>
          ) : (
            <pre className="font-mono text-slate-300">{JSON.stringify(diff, null, 2)}</pre>
          )}
        </div>
      )}
    </div>
  );
}

function CaptureSelect({
  label,
  captures,
  value,
  onChange,
}: {
  label: string;
  captures: Capture[];
  value: string;
  onChange: (v: string) => void;
}) {
  return (
    <label className="flex flex-col gap-1 text-xs text-slate-400">
      {label}
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="rounded bg-panelalt px-2 py-1 text-sm ring-1 ring-edge"
      >
        <option value="">— select —</option>
        {captures.map((c) => (
          <option key={c.id} value={c.id}>
            {c.name} ({c.role})
          </option>
        ))}
      </select>
    </label>
  );
}

function DiffRow({ label, items, color }: { label: string; items: string[]; color: string }) {
  return (
    <div className="flex gap-2">
      <span className="w-44 shrink-0 text-slate-500">{label}:</span>
      <span className={`font-mono ${color}`}>{items.length ? items.join(", ") : "—"}</span>
    </div>
  );
}
