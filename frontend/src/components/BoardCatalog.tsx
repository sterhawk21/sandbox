import { useState } from "react";
import { useBoards, useCreateBoard } from "../api/hooks";

export function BoardCatalog() {
  const { data: boards } = useBoards();
  const createBoard = useCreateBoard();
  const [name, setName] = useState("");
  const [addr, setAddr] = useState("");

  return (
    <div className="rounded-lg border border-edge bg-panel p-4">
      <h3 className="mb-3 text-xs font-semibold uppercase tracking-wide text-slate-400">
        Board catalog
      </h3>
      <div className="mb-3 flex gap-2">
        <input
          placeholder="board name"
          value={name}
          onChange={(e) => setName(e.target.value)}
          className="flex-1 rounded bg-panelalt px-2 py-1 text-sm ring-1 ring-edge"
        />
        <input
          placeholder="CAN addr (e.g. 18)"
          value={addr}
          onChange={(e) => setAddr(e.target.value)}
          className="w-32 rounded bg-panelalt px-2 py-1 text-sm ring-1 ring-edge"
        />
        <button
          disabled={!name || createBoard.isPending}
          onClick={() => {
            createBoard.mutate({
              name,
              can_address: addr ? Number(addr) : null,
            });
            setName("");
            setAddr("");
          }}
          className="rounded bg-accent px-3 py-1 text-sm font-semibold text-black disabled:opacity-40"
        >
          Add
        </button>
      </div>
      <div className="space-y-1">
        {(boards ?? []).map((b) => (
          <div
            key={b.id}
            className="flex items-center justify-between rounded bg-panelalt px-3 py-1.5 text-sm"
          >
            <span className="font-medium text-slate-200">{b.name}</span>
            <span className="font-mono text-xs text-slate-500">
              {b.can_address != null ? `CAN 0x${b.can_address.toString(16)}` : "—"}
            </span>
          </div>
        ))}
        {boards?.length === 0 && <p className="text-xs text-slate-600">No boards yet.</p>}
      </div>
    </div>
  );
}
