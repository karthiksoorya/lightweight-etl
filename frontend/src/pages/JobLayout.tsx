import { useEffect, useState } from "react";
import { NavLink, Outlet, useParams } from "react-router-dom";
import { api } from "../api";
import type { Job } from "../types";

export default function JobLayout() {
  const { jobId } = useParams();
  const [job, setJob] = useState<Job | null>(null);

  useEffect(() => {
    if (jobId) api.getJob(Number(jobId)).then(setJob);
  }, [jobId]);

  const tabStyle = ({ isActive }: { isActive: boolean }) => ({
    padding: ".4rem .8rem",
    borderRadius: "6px",
    textDecoration: "none",
    color: isActive ? "var(--accent-ink)" : "var(--ink-soft)",
    background: isActive ? "var(--accent)" : "transparent",
    fontSize: ".85rem",
  });

  return (
    <div>
      <h1>{job?.name ?? `Job #${jobId}`}</h1>
      <div className="row" style={{ marginBottom: "1.5rem", borderBottom: "1px solid var(--border)", paddingBottom: ".75rem" }}>
        <NavLink to="relationships" style={tabStyle}>Relationships</NavLink>
        <NavLink to="canvas" style={tabStyle}>Canvas</NavLink>
        <NavLink to="mapping" style={tabStyle}>Transform & Mapping</NavLink>
        <NavLink to="run" style={tabStyle}>Run & Results</NavLink>
      </div>
      <Outlet context={{ job }} />
    </div>
  );
}
