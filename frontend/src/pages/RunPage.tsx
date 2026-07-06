import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import { api } from "../api";
import type { JobRun } from "../types";

function statusBadgeClass(status: string) {
  if (status === "success" || status === "pass") return "ok";
  if (status === "partial") return "warn";
  if (status === "failed" || status === "fail") return "err";
  return "neutral";
}

export default function RunPage() {
  const { jobId } = useParams();
  const id = Number(jobId);
  const [runs, setRuns] = useState<JobRun[]>([]);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = () => api.listRuns(id).then(setRuns).catch((e) => setError(String(e)));
  useEffect(() => { load(); }, [id]);

  const run = async () => {
    setRunning(true);
    setError(null);
    try {
      await api.runJob(id);
      await load();
    } catch (e) {
      setError(String(e));
    } finally {
      setRunning(false);
    }
  };

  return (
    <div>
      <p className="lede">
        Runs execute in dependency order: parent tables load before the children that reference them. Every table's
        counts and any errors are recorded below.
      </p>

      <button className="primary" onClick={run} disabled={running}>
        {running ? "Running…" : "Run job"}
      </button>

      {error && <div className="error-banner">{error}</div>}

      {runs.map((run) => (
        <div className="card" key={run.id} style={{ marginTop: "1.5rem" }}>
          <div className="row between">
            <h2 style={{ margin: 0 }}>Run #{run.id}</h2>
            <span className={`badge ${statusBadgeClass(run.status)}`}>{run.status}</span>
          </div>
          <table style={{ marginTop: "1rem" }}>
            <thead>
              <tr>
                <th>Step</th><th>Table</th><th>Extracted</th><th>Staged</th><th>Loaded</th><th>Failed</th>
                <th>FK check</th><th>Error</th>
              </tr>
            </thead>
            <tbody>
              {run.table_results
                .slice()
                .sort((a, b) => (a.load_order_step ?? 0) - (b.load_order_step ?? 0))
                .map((r) => (
                  <tr key={r.table_name}>
                    <td className="mono">{r.load_order_step ?? "—"}</td>
                    <td className="mono">{r.table_name}</td>
                    <td>{r.records_extracted}</td>
                    <td>{r.records_staged}</td>
                    <td>{r.records_loaded}</td>
                    <td>{r.records_failed > 0 ? <span className="badge err">{r.records_failed}</span> : 0}</td>
                    <td><span className={`badge ${statusBadgeClass(r.fk_validation_status)}`}>{r.fk_validation_status}</span></td>
                    <td className="hint">{r.error_message ?? "—"}</td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>
      ))}

      {runs.length === 0 && <p className="hint" style={{ marginTop: "1rem" }}>No runs yet.</p>}
    </div>
  );
}
