export type DbType = "postgresql" | "oracle" | "mysql";
export type ConnectionRole = "source" | "target";

export interface Connection {
  id: number;
  name: string;
  db_type: DbType;
  host: string;
  port: number;
  database_name: string;
  username: string;
  role: ConnectionRole;
}

export interface SourceTable {
  id: number;
  schema_name: string;
  table_name: string;
  primary_key_column: string | null;
  is_selected: boolean;
}

export interface ColumnInfo {
  name: string;
  type: string;
  nullable: boolean;
}

export interface ForeignKeyInfo {
  constrained_columns: string[];
  referred_table: string;
  referred_schema: string | null;
  referred_columns: string[];
}

export interface TableColumnsResponse {
  table_name: string;
  primary_key: string[];
  columns: ColumnInfo[];
  foreign_keys: ForeignKeyInfo[];
}

export interface Job {
  id: number;
  name: string;
  source_connection_id: number;
  target_connection_id: number;
  status: string;
}

export interface JobTable {
  job_table_id: number;
  source_table_id: number;
  table_name: string;
  schema_name: string;
  primary_key_column: string | null;
  load_order_step: number | null;
  target_table_name: string | null;
}

export interface Relationship {
  id: number;
  job_id: number;
  parent_table_id: number;
  child_table_id: number;
  parent_column: string;
  child_column: string;
  detection_type: "auto" | "manual";
}

export interface LoadOrder {
  table_name: string;
  source_table_id: number;
  load_order_step: number;
}

export type TransformType = "rename" | "cast" | "null_handling" | "default" | "filter";

export interface ColumnMapping {
  id?: number;
  job_id?: number;
  source_table_id: number;
  source_column: string;
  staging_column: string;
  target_table: string;
  target_column: string;
  transform_type: TransformType | null;
  transform_config: Record<string, unknown> | null;
}

export interface RunTableResult {
  table_name: string;
  load_order_step: number | null;
  records_extracted: number;
  records_staged: number;
  records_loaded: number;
  records_failed: number;
  error_message: string | null;
  fk_validation_status: "pass" | "fail" | "not_applicable";
}

export interface JobRun {
  id: number;
  job_id: number;
  status: "running" | "success" | "partial" | "failed";
  table_results: RunTableResult[];
}
