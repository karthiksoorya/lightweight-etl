import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api";
import type { ColumnMapping, JobTable, TransformType } from "../types";

interface ColumnRow {
  source_column: string;
  target_column: string;
  transform_type: TransformType | "" | null;
  cast_to: string;
  null_policy: string;
  default_value: string;
}

interface TableConfig {
  targetTable: string;
  rows: ColumnRow[];
  filterExpr: string;
}

export default function MappingPage() {
  const { jobId } = useParams();
  const id = Number(jobId);
  const [tables, setTables] = useState<JobTable[]>([]);
  const [configs, setConfigs] = useState<Record<number, TableConfig>>({});
  const [savedTable, setSavedTable] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const jobTables = await api.listJobTables(id);
        setTables(jobTables);
        const next: Record<number, TableConfig> = {};
        for (const t of jobTables) {
          const cols = await api.getTableColumns(t.source_table_id);
          const existing = await api.getColumnMappings(id);
          const forTable = existing.filter((m) => m.source_table_id === t.source_table_id);
          next[t.source_table_id] = {
            targetTable: forTable[0]?.target_table ?? t.table_name,
            filterExpr: (forTable.find((m) => m.transform_type === "filter")?.transform_config?.expression as string) ?? "",
            rows: cols.columns.map((c) => {
              const existingMap = forTable.find((m) => m.source_column === c.name && m.transform_type !== "filter");
              return {
                source_column: c.name,
                target_column: existingMap?.target_column ?? c.name,
                transform_type: (existingMap?.transform_type as TransformType) ?? "",
                cast_to: (existingMap?.transform_config?.cast_to as string) ?? "",
                null_policy: (existingMap?.transform_config?.policy as string) ?? "default",
                default_value: (existingMap?.transform_config?.value as string) ?? "",
              };
            }),
          };
        }
        setConfigs(next);
      } catch (e) {
        setError(String(e));
      }
    })();
  }, [id]);

  const updateRow = (sourceTableId: number, colIdx: number, patch: Partial<ColumnRow>) => {
    setConfigs((prev) => {
      const table = prev[sourceTableId];
      const rows = table.rows.map((r, i) => (i === colIdx ? { ...r, ...patch } : r));
      return { ...prev, [sourceTableId]: { ...table, rows } };
    });
  };

  const updateTable = (sourceTableId: number, patch: Partial<TableConfig>) => {
    setConfigs((prev) => ({ ...prev, [sourceTableId]: { ...prev[sourceTableId], ...patch } }));
  };

  const save = async (sourceTableId: number) => {
    const table = configs[sourceTableId];
    setError(null);
    const mappings: ColumnMapping[] = table.rows.map((r) => {
      let transform_type: TransformType | null = null;
      let transform_config: Record<string, unknown> | null = null;
      if (r.transform_type === "cast" && r.cast_to) {
        transform_type = "cast";
        transform_config = { cast_to: r.cast_to };
      } else if (r.transform_type === "null_handling") {
        transform_type = "null_handling";
        transform_config = { policy: r.null_policy, value: r.default_value };
      } else if (r.transform_type === "default" && r.default_value) {
        transform_type = "default";
        transform_config = { value: r.default_value };
      }
      return {
        source_table_id: sourceTableId,
        source_column: r.source_column,
        staging_column: r.source_column,
        target_table: table.targetTable,
        target_column: r.target_column,
        transform_type,
        transform_config,
      };
    });

    if (table.filterExpr.trim()) {
      mappings.push({
        source_table_id: sourceTableId,
        source_column: table.rows[0].source_column,
        staging_column: table.rows[0].source_column,
        target_table: table.targetTable,
        target_column: table.rows[0].target_column,
        transform_type: "filter",
        transform_config: { expression: table.filterExpr.trim() },
      });
    }

    try {
      await api.setColumnMappings(id, mappings);
      setSavedTable(sourceTableId);
      setTimeout(() => setSavedTable(null), 2000);
    } catch (e) {
      setError(String(e));
    }
  };

  return (
    <div>
      <p className="lede">
        Map each staging column to a target table and column. Add a cast, null-handling rule, default value, or a
        row filter where needed — everything else copies straight through.
      </p>

      {tables.map((t) => {
        const cfg = configs[t.source_table_id];
        if (!cfg) return null;
        return (
          <div className="card" key={t.source_table_id}>
            <div className="row between">
              <h2 style={{ margin: 0 }} className="mono">{t.table_name}</h2>
              <label style={{ flexDirection: "row", gap: ".5rem", alignItems: "center" }}>
                target table
                <input value={cfg.targetTable} onChange={(e) => updateTable(t.source_table_id, { targetTable: e.target.value })} />
              </label>
            </div>

            <table style={{ marginTop: "1rem" }}>
              <thead>
                <tr><th>Source column</th><th>Target column</th><th>Transform</th><th>Config</th></tr>
              </thead>
              <tbody>
                {cfg.rows.map((r, idx) => (
                  <tr key={r.source_column}>
                    <td className="mono">{r.source_column}</td>
                    <td>
                      <input
                        value={r.target_column}
                        onChange={(e) => updateRow(t.source_table_id, idx, { target_column: e.target.value })}
                      />
                    </td>
                    <td>
                      <select
                        value={r.transform_type ?? ""}
                        onChange={(e) => updateRow(t.source_table_id, idx, { transform_type: (e.target.value || "") as TransformType | "" })}
                      >
                        <option value="">none (copy / rename)</option>
                        <option value="cast">cast</option>
                        <option value="null_handling">null handling</option>
                        <option value="default">default value</option>
                      </select>
                    </td>
                    <td>
                      {r.transform_type === "cast" && (
                        <select value={r.cast_to} onChange={(e) => updateRow(t.source_table_id, idx, { cast_to: e.target.value })}>
                          <option value="">cast to…</option>
                          <option value="int">integer</option>
                          <option value="float">float</option>
                          <option value="str">string</option>
                          <option value="datetime">datetime</option>
                        </select>
                      )}
                      {r.transform_type === "null_handling" && (
                        <span className="row">
                          <select value={r.null_policy} onChange={(e) => updateRow(t.source_table_id, idx, { null_policy: e.target.value })}>
                            <option value="default">fill with default</option>
                            <option value="drop">drop row</option>
                          </select>
                          {r.null_policy === "default" && (
                            <input placeholder="default value" value={r.default_value} onChange={(e) => updateRow(t.source_table_id, idx, { default_value: e.target.value })} />
                          )}
                        </span>
                      )}
                      {r.transform_type === "default" && (
                        <input placeholder="default value" value={r.default_value} onChange={(e) => updateRow(t.source_table_id, idx, { default_value: e.target.value })} />
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            <label style={{ marginTop: "1rem" }}>
              Row filter (optional, e.g. <span className="mono">amount &gt; 0</span>)
              <input value={cfg.filterExpr} onChange={(e) => updateTable(t.source_table_id, { filterExpr: e.target.value })} />
            </label>

            <div className="row" style={{ marginTop: ".75rem" }}>
              <button className="primary" onClick={() => save(t.source_table_id)}>Save mapping</button>
              {savedTable === t.source_table_id && <span className="badge ok">Saved</span>}
            </div>
          </div>
        );
      })}

      {error && <div className="error-banner">{error}</div>}
    </div>
  );
}
