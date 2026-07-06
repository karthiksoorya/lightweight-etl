import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api";
import type { Job } from "../types";

export default function JobsListPage() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    api.listJobs().then(setJobs).catch((e) => setError(String(e)));
  }, []);

  return (
    <div>
      <h1>Jobs</h1>
      <p className="lede">An ETL job bundles a source connection, a target connection, and the tables to move between them.</p>

      <div className="card">
        <table>
          <thead><tr><th>Name</th><th>Status</th><th></th></tr></thead>
          <tbody>
            {jobs.map((j) => (
              <tr key={j.id}>
                <td>{j.name}</td>
                <td><span className="badge neutral">{j.status}</span></td>
                <td><Link to={`/jobs/${j.id}/relationships`}>Open →</Link></td>
              </tr>
            ))}
            {jobs.length === 0 && <tr><td colSpan={3} className="hint">No jobs yet — create one from Select Tables & Job.</td></tr>}
          </tbody>
        </table>
      </div>
      {error && <div className="error-banner">{error}</div>}
    </div>
  );
}
