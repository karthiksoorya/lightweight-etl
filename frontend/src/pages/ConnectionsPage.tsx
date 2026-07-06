import { useEffect, useState } from "react";
import { api } from "../api";
import type { Connection, DbType } from "../types";

const DEFAULT_PORTS: Record<DbType, number> = { postgresql: 5432, oracle: 1521, mysql: 3306 };

export default function ConnectionsPage() {
  const [connections, setConnections] = useState<Connection[]>([]);
  const [form, setForm] = useState({
    name: "",
    db_type: "postgresql" as DbType,
    host: "localhost",
    port: DEFAULT_PORTS.postgresql,
    database_name: "",
    username: "",
    password: "",
    role: "source" as "source" | "target",
  });
  const [testResult, setTestResult] = useState<{ ok: boolean; message: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = () => api.listConnections().then(setConnections).catch((e) => setError(String(e)));
  useEffect(() => { load(); }, []);

  const update = (patch: Partial<typeof form>) => setForm((f) => ({ ...f, ...patch }));

  const test = async () => {
    setBusy(true);
    setError(null);
    try {
      const result = await api.testConnection(form);
      setTestResult(result);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };

  const save = async () => {
    setBusy(true);
    setError(null);
    try {
      await api.createConnection(form);
      setTestResult(null);
      update({ name: "" });
      load();
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div>
      <h1>Connections</h1>
      <p className="lede">Configure the source and target databases this instance will move data between.</p>

      <div className="card">
        <h2>New connection</h2>
        <div className="form-grid">
          <label>
            Name
            <input value={form.name} onChange={(e) => update({ name: e.target.value })} placeholder="oracle-orders-source" />
          </label>
          <label>
            Role
            <select value={form.role} onChange={(e) => update({ role: e.target.value as "source" | "target" })}>
              <option value="source">Source</option>
              <option value="target">Target</option>
            </select>
          </label>
          <label>
            Database type
            <select
              value={form.db_type}
              onChange={(e) => {
                const db_type = e.target.value as DbType;
                update({ db_type, port: DEFAULT_PORTS[db_type] });
              }}
            >
              <option value="postgresql">PostgreSQL</option>
              <option value="oracle">Oracle</option>
              <option value="mysql">MySQL</option>
            </select>
          </label>
          <label>
            Host
            <input value={form.host} onChange={(e) => update({ host: e.target.value })} />
          </label>
          <label>
            Port
            <input type="number" value={form.port} onChange={(e) => update({ port: Number(e.target.value) })} />
          </label>
          <label>
            {form.db_type === "oracle" ? "Service name" : "Database name"}
            <input value={form.database_name} onChange={(e) => update({ database_name: e.target.value })} />
          </label>
          <label>
            Username
            <input value={form.username} onChange={(e) => update({ username: e.target.value })} />
          </label>
          <label>
            Password
            <input type="password" value={form.password} onChange={(e) => update({ password: e.target.value })} />
          </label>
        </div>

        <div className="row" style={{ marginTop: "1rem" }}>
          <button onClick={test} disabled={busy}>Test connection</button>
          <button className="primary" onClick={save} disabled={busy || !form.name}>Save connection</button>
        </div>

        {testResult && (
          <div className={`badge ${testResult.ok ? "ok" : "err"}`} style={{ marginTop: ".75rem" }}>
            {testResult.ok ? "Connected" : "Failed"} — {testResult.message}
          </div>
        )}
        {error && <div className="error-banner">{error}</div>}
      </div>

      <h2>Saved connections</h2>
      <div className="card">
        <table>
          <thead>
            <tr><th>Name</th><th>Role</th><th>Type</th><th>Host</th><th>Database</th></tr>
          </thead>
          <tbody>
            {connections.map((c) => (
              <tr key={c.id}>
                <td>{c.name}</td>
                <td><span className="badge neutral">{c.role}</span></td>
                <td className="mono">{c.db_type}</td>
                <td className="mono">{c.host}:{c.port}</td>
                <td className="mono">{c.database_name}</td>
              </tr>
            ))}
            {connections.length === 0 && (
              <tr><td colSpan={5} className="hint">No connections yet.</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
