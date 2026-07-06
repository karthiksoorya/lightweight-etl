import type {
  Connection,
  ColumnMapping,
  Job,
  JobRun,
  JobTable,
  LoadOrder,
  Relationship,
  SourceTable,
  TableColumnsResponse,
} from "./types";

const BASE_URL = "http://localhost:8000";

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${body}`);
  }
  return res.json() as Promise<T>;
}

export const api = {
  testConnection: (payload: {
    db_type: string;
    host: string;
    port: number;
    database_name: string;
    username: string;
    password: string;
  }) => request<{ ok: boolean; message: string }>("/connections/test", { method: "POST", body: JSON.stringify(payload) }),

  createConnection: (payload: {
    name: string;
    db_type: string;
    host: string;
    port: number;
    database_name: string;
    username: string;
    password: string;
    role: string;
  }) => request<Connection>("/connections", { method: "POST", body: JSON.stringify(payload) }),

  listConnections: () => request<Connection[]>("/connections"),

  listSchemaTables: (connectionId: number, schema?: string) =>
    request<{ tables: string[] }>(`/connections/${connectionId}/schema-tables${schema ? `?schema=${schema}` : ""}`),

  selectTables: (payload: { connection_id: number; schema_name?: string | null; table_names: string[] }) =>
    request<SourceTable[]>("/source-tables/select", { method: "POST", body: JSON.stringify(payload) }),

  listSourceTables: (connectionId: number) => request<SourceTable[]>(`/connections/${connectionId}/source-tables`),

  getTableColumns: (sourceTableId: number) => request<TableColumnsResponse>(`/source-tables/${sourceTableId}/columns`),

  createJob: (payload: { name: string; source_connection_id: number; target_connection_id: number; source_table_ids: number[] }) =>
    request<Job>("/jobs", { method: "POST", body: JSON.stringify(payload) }),

  listJobs: () => request<Job[]>("/jobs"),

  getJob: (jobId: number) => request<Job>(`/jobs/${jobId}`),

  listJobTables: (jobId: number) => request<JobTable[]>(`/jobs/${jobId}/tables`),

  autoDetectRelationships: (jobId: number) =>
    request<Relationship[]>(`/jobs/${jobId}/relationships/auto-detect`, { method: "POST" }),

  listRelationships: (jobId: number) => request<Relationship[]>(`/jobs/${jobId}/relationships`),

  addRelationship: (
    jobId: number,
    payload: { parent_table_id: number; child_table_id: number; parent_column: string; child_column: string }
  ) =>
    request<Relationship>(`/jobs/${jobId}/relationships`, {
      method: "POST",
      body: JSON.stringify({ job_id: jobId, ...payload }),
    }),

  deleteRelationship: (jobId: number, relationshipId: number) =>
    request<{ ok: boolean }>(`/jobs/${jobId}/relationships/${relationshipId}`, { method: "DELETE" }),

  computeLoadOrder: (jobId: number) => request<LoadOrder[]>(`/jobs/${jobId}/compute-load-order`, { method: "POST" }),

  setColumnMappings: (jobId: number, mappings: ColumnMapping[]) =>
    request<ColumnMapping[]>(`/jobs/${jobId}/column-mappings`, { method: "POST", body: JSON.stringify(mappings) }),

  getColumnMappings: (jobId: number) => request<ColumnMapping[]>(`/jobs/${jobId}/column-mappings`),

  runJob: (jobId: number) => request<JobRun>(`/jobs/${jobId}/run`, { method: "POST" }),

  listRuns: (jobId: number) => request<JobRun[]>(`/jobs/${jobId}/runs`),
};
