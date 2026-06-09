// TS mirror of the REST model shapes (hub/core/module_base.py + hub/data/models.py).

export type ParamType = "string" | "int" | "float" | "bool" | "enum" | "hex";

export interface ParamSpec {
  name: string;
  label: string;
  type: ParamType;
  required: boolean;
  default?: unknown;
  help?: string | null;
  min?: number | null;
  max?: number | null;
  choices?: string[] | null;
}

export interface TransportRequirement {
  kind: "serial" | "i2c" | "spi" | "can" | "scpi";
  name: string;
  optional: boolean;
}

export interface ModuleMeta {
  id: string;
  name: string;
  category: string;
  description: string;
  version: string;
  transports: TransportRequirement[];
  params: ParamSpec[];
}

export type CaptureRole = "reference" | "under_test" | "adhoc";

export interface Capture {
  id: string;
  run_id?: string | null;
  board_id?: string | null;
  module_id: string;
  role: CaptureRole;
  name: string;
  encoding: string;
  data: string;
  size: number;
  log_text?: string | null;
  meta_json?: string | null;
  created_at: string;
}

export interface Board {
  id: string;
  name: string;
  manufacturer?: string | null;
  model?: string | null;
  board_type?: string | null;
  can_address?: number | null;
  notes?: string | null;
  created_at: string;
}

export interface TransportConfig {
  kind: string;
  simulated: boolean;
  options: Record<string, unknown>;
}
