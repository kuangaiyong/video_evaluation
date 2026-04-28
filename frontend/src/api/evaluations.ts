import { http } from "./http";
import type { Report, Task } from "../types";

export interface TaskListResponse {
  items: Task[];
  total: number;
}

export interface CreateStreamPayload {
  source_type: "stream";
  protocol: string;
  url: string;
  duration_seconds: number;
  has_audio: boolean;
  expectation: {
    width: number;
    height: number;
    fps: number;
    bitrate_kbps: number;
    bitrate_tolerance: number;
  };
  streams: unknown[];
  rule_profile: string;
}

export async function createStreamEvaluation(payload: CreateStreamPayload): Promise<Task> {
  const { data } = await http.post<Task>("/evaluations/streams", payload);
  return data;
}

export async function listEvaluations(): Promise<TaskListResponse> {
  const { data } = await http.get<TaskListResponse>("/evaluations");
  return data;
}

export async function getEvaluation(taskId: string): Promise<Task> {
  const { data } = await http.get<Task>(`/evaluations/${taskId}`);
  return data;
}

export async function getReport(taskId: string): Promise<Report> {
  const { data } = await http.get<Report>(`/evaluations/${taskId}/report`);
  return data;
}

export async function cancelEvaluation(taskId: string): Promise<void> {
  await http.post(`/evaluations/${taskId}/cancel`);
}
