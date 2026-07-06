import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import type { Connection, SourceTable } from "../types";

export default function SelectTablesPage() {
  const navigate = useNavigate();
  const [connections, setConnections] = useState<Connection[]>([]);
  const [sourceConnId, setSourceConnId] = useState<number | null>(null);
  const [targetConnId, setTargetConnId] = useState<number | null>(null);
  const [schemaName, setSchemaName] = useState("");
  const [availableTables, setAvailableTables] = useState<string[]>([]);
  const [checked, setChecked] = useState<Set<string>>(new Set());
  const [selectedTables, setSelectedTables] = useState<SourceTable[]>([]);
  const [jobName, setJobName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.listConnections().then(setConnections).catch((e) => setError(String(e)));
  }, []);

  const sources = connections.filter((c) => c.role === "source");
  const targets = connections.filter((c) => c.role === "target");

  const browseTables = async () => {
    if (!sourceConnId) return;
    setBusy(true);
    setError(null);
    try {
      const res = await api.listSchemaTables(sourceConnId, schemaName || undefined);
      setAvailableTables(res.tables);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };

  const toggle = (t: string) => {
    setChecked((prev) => {
      const next = new Set(prev);
      if (next.has(t)) next.delete(t); else next.add(t);
      return next;
    });
  };

  const confirmSelection = async () => {
    if (!sourceConnId || checked.size === 0) return;
    setBusy(true);
    setError(null);
    try {
      const rows = await api.selectTables({
        connection_id: sourceConnId,
        schema_name: schemaName || null,
        table_names: Array.from(checked),
      });
      setSelectedTables(rows);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };

  const createJob = async () => {
    if (!sourceConnId || !targetConnId || !jobName || selectedTables.length === 0) return;
    setBusy(true);
    setError(null);
    try {
      const job = await api.createJob({
        name: jobName,
        source_connection_id: sourceConnId,
        target_connection_id: targetConnId,
        source_table_ids: selectedTables.map((t) => t.id),
      });
      navigate(`/jobs/${job.id}/relationships`);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <h1>Select tables & create a job</h1>
      <p className="lede">Pick the related tables to move (e.g. Customer, Orders, Order_Items), then pair them with a target connection.</p>

      <div className="card">
        <h2>1. Browse the source schema</h2>
        <div className="row">
          <select value={sourceConnId ?? ""} onChange={(e) => setSourceConnId(Number(e.target.value) || null)}>
            <option value="">Select source connection…</option>
            {sources.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <input placeholder="schema (optional)" value={schemaName} onChange={(e) => setSchemaName(e.target.value)} />
          <button onClick={browseTables} disabled={!sourceConnId || busy}>List tables</button>
        </div>

        {availableTables.length > 0 && (
          <div className="checkbox-list" style={{ marginTop: "1rem" }}>
            {availableTables.map((t) => (
              <label key={t}>
                <input type="checkbox" checked={checked.has(t)} onChange={() => toggle(t)} />
                <span className="mono">{t}</span>
              </label>
            ))}
          </div>
        )}
        {availableTables.length > 0 && (
          <button className="primary" style={{ marginTop: ".75rem" }} onClick={confirmSelection} disabled={checked.size === 0 || busy}>
            Confirm {checked.size} table{checked.size === 1 ? "" : "s"}
          </button>
        )}
      </div>

      {selectedTables.length > 0 && (
        <div className="card">
          <h2>2. Selected tables</h2>
          <table>
            <thead><tr><th>Table</th><th>Primary key</th></tr></thead>
            <tbody>
              {selectedTables.map((t) => (
                <tr key={t.id}><td className="mono">{t.table_name}</td><td className="mono">{t.primary_key_column ?? "—"}</td></tr>
              ))}
            </tbody>
          </table>

          <h2>3. Create the job</h2>
          <div className="form-grid narrow">
            <label>
              Job name
              <input value={jobName} onChange={(e) => setJobName(e.target.value)} placeholder="customer-orders-migration" />
            </label>
            <label>
              Target connection
              <select value={targetConnId ?? ""} onChange={(e) => setTargetConnId(Number(e.target.value) || null)}>
                <option value="">Select target connection…</option>
                {targets.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
              </select>
            </label>
          </div>
          <button className="primary" style={{ marginTop: ".75rem" }} onClick={createJob} disabled={!jobName || !targetConnId || busy}>
            Create job
          </button>
        </div>
      )}

      {error && <div className="error-banner">{error}</div>}
    </div>
  );
}
