import { runSocketUrl } from "../api/client";
import type { Envelope } from "../types/events";
import { useRunStore } from "../store/runStore";

// Opens the per-run telemetry socket and pumps envelopes into the run store until the server
// closes the stream (which it does after emitting the terminal state event).
export function openRunSocket(runId: string): WebSocket {
  const ws = new WebSocket(runSocketUrl(runId));
  ws.onmessage = (msg) => {
    try {
      const env = JSON.parse(msg.data) as Envelope;
      useRunStore.getState().ingest(env);
    } catch {
      /* ignore malformed frame */
    }
  };
  return ws;
}
