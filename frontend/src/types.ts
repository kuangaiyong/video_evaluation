export type TaskStatus = "pending" | "running" | "success" | "failed" | "cancelled" | "timeout";

export interface Task {
  task_id: string;
  source_type: "stream" | "file";
  protocol?: string | null;
  status: TaskStatus;
  duration_seconds: number;
  has_audio: boolean;
  rule_profile: string;
  url_masked?: string | null;
  expectation?: Record<string, unknown> | null;
  streams?: unknown[] | null;
  created_at: string;
  started_at?: string | null;
  finished_at?: string | null;
}

export interface Report {
  task_id: string;
  conclusion?: string | null;
  failed_item?: string | null;
  failed_reason?: string | null;
  failed_at_seconds?: number | null;
  summary?: Record<string, unknown> | null;
  metrics: Array<Record<string, unknown>>;
  evidence: Array<Record<string, unknown>>;
}
