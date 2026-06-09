import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { apiGet, apiPost } from "./client";
import type { Board, Capture, CaptureRole, ModuleMeta, TransportConfig } from "../types/api";

export function useModules() {
  return useQuery({ queryKey: ["modules"], queryFn: () => apiGet<ModuleMeta[]>("/modules") });
}

export function useModuleSchema(moduleId: string | null) {
  return useQuery({
    queryKey: ["module", moduleId],
    queryFn: () => apiGet<ModuleMeta>(`/modules/${moduleId}/schema`),
    enabled: !!moduleId,
  });
}

export function useBoards() {
  return useQuery({ queryKey: ["boards"], queryFn: () => apiGet<Board[]>("/boards") });
}

export function useCaptures() {
  return useQuery({ queryKey: ["captures"], queryFn: () => apiGet<Capture[]>("/captures") });
}

export interface StartRunBody {
  module_id: string;
  params: Record<string, unknown>;
  transports?: Record<string, TransportConfig>;
}

export function useStartRun() {
  return useMutation({
    mutationFn: (body: StartRunBody) => apiPost<{ run_id: string }>("/runs", body),
  });
}

export function useCreateBoard() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: Partial<Board>) => apiPost<Board>("/boards", body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["boards"] }),
  });
}

export interface SaveCaptureBody {
  run_id: string;
  name: string;
  role: CaptureRole;
  board_id?: string | null;
  data_event_index?: number;
}

export function useSaveCapture() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: SaveCaptureBody) => apiPost<Capture>("/captures", body),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["captures"] }),
  });
}

export interface CreateComparisonBody {
  reference_capture_id: string;
  test_capture_id: string;
}

export function useCreateComparison() {
  return useMutation({
    mutationFn: (body: CreateComparisonBody) =>
      apiPost<{ id: string; result_json: string }>("/comparisons", body),
  });
}
