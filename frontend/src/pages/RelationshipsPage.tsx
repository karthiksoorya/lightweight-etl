import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api";
import type { JobTable, Relationship } from "../types";

export default function RelationshipsPage() {
  const { jobId } = useParams();
  const id = Number(jobId);
  const [tables, setTables] = useState<JobTable[]>([]);
  const [relationships, setRelationships] = useState<Relationship[]>([]);
  const [manual, setManual] = useState({ parent_table_id: "", child_table_id: "", parent_column: "", child_column: "" });
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = async () => {
    const [t, r] = await Promise.all([api.listJobTables(id), api.listRelationships(id)]);
    setTables(t);
    setRelationships(r);
  };

  useEffect(() => { load().catch((e) => setError(String(e))); }, [id]);

  const tableName = (sourceTableId: number) => tables.find((t) => t.source_table_id === sourceTableId)?.table_name ?? "?";

  const autoDetect = async () => {
    setBusy(true);
    setError(null);
    try {
      const rels = await api.autoDetectRelationships(id);
      setRelationships(rels);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };

  const addManual = async () => {
    if (!manual.parent_table_id || !manual.child_table_id || !manual.parent_column || !manual.child_column) return;
    setBusy(true);
    setError(null);
    try {
      await api.addRelationship(id, {
        parent_table_id: Number(manual.parent_table_id),
        child_table_id: Number(manual.child_table_id),
        parent_column: manual.parent_column,
        child_column: manual.child_column,
      });
      setManual({ parent_table_id: "", child_table_id: "", parent_column: "", child_column: "" });
      load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };

  const remove = async (relId: number) => {
    await api.deleteRelationship(id, relId);
    load();
  };

  return (
    <div>
      <p className="lede">
        Foreign-key relationships determine load order. Auto-detect reads FK constraints from the source database;
        add one manually if the source doesn't enforce it.
      </p>

      <div className="card">
        <h2>Selected tables</h2>
        <table>
          <thead><tr><th>Table</th><th>Primary key</th></tr></thead>
          <tbody>
            {tables.map((t) => (
              <tr key={t.source_table_id}><td className="mono">{t.table_name}</td><td className="mono">{t.primary_key_column ?? "—"}</td></tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card">
        <div className="row between">
          <h2 style={{ margin: 0 }}>Relationships</h2>
          <button onClick={autoDetect} disabled={busy}>Auto-detect from source</button>
        </div>
        <table style={{ marginTop: "1rem" }}>
          <thead><tr><th>Child</th><th>Column</th><th>Parent</th><th>Column</th><th>Detected</th><th></th></tr></thead>
          <tbody>
            {relationships.map((r) => (
              <tr key={r.id}>
                <td className="mono">{tableName(r.child_table_id)}</td>
                <td className="mono">{r.child_column}</td>
                <td className="mono">{tableName(r.parent_table_id)}</td>
                <td className="mono">{r.parent_column}</td>
                <td><span className="badge neutral">{r.detection_type}</span></td>
                <td><button className="danger" onClick={() => remove(r.id)}>Remove</button></td>
              </tr>
            ))}
            {relationships.length === 0 && <tr><td colSpan={6} className="hint">No relationships yet.</td></tr>}
          </tbody>
        </table>

        <h2>Add manually</h2>
        <div className="row">
          <select value={manual.parent_table_id} onChange={(e) => setManual((m) => ({ ...m, parent_table_id: e.target.value }))}>
            <option value="">Parent table…</option>
            {tables.map((t) => <option key={t.source_table_id} value={t.source_table_id}>{t.table_name}</option>)}
          </select>
          <input placeholder="parent column" value={manual.parent_column} onChange={(e) => setManual((m) => ({ ...m, parent_column: e.target.value }))} />
          <select value={manual.child_table_id} onChange={(e) => setManual((m) => ({ ...m, child_table_id: e.target.value }))}>
            <option value="">Child table…</option>
            {tables.map((t) => <option key={t.source_table_id} value={t.source_table_id}>{t.table_name}</option>)}
          </select>
          <input placeholder="child (FK) column" value={manual.child_column} onChange={(e) => setManual((m) => ({ ...m, child_column: e.target.value }))} />
          <button className="primary" onClick={addManual} disabled={busy}>Add relationship</button>
        </div>
      </div>

      {error && <div className="error-banner">{error}</div>}
    </div>
  );
}
