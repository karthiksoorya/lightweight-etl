import { NavLink, Route, Routes } from "react-router-dom";
import ConnectionsPage from "./pages/ConnectionsPage";
import SelectTablesPage from "./pages/SelectTablesPage";
import JobsListPage from "./pages/JobsListPage";
import JobLayout from "./pages/JobLayout";
import RelationshipsPage from "./pages/RelationshipsPage";
import CanvasPage from "./pages/CanvasPage";
import MappingPage from "./pages/MappingPage";
import RunPage from "./pages/RunPage";

function App() {
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">Lightweight ETL</div>
        <NavLink to="/" end>
          <span className="step-n">1</span> Connections
        </NavLink>
        <NavLink to="/tables">
          <span className="step-n">2</span> Select Tables & Job
        </NavLink>
        <NavLink to="/jobs">
          <span className="step-n">3</span> Jobs
        </NavLink>
      </aside>
      <main className="content">
        <Routes>
          <Route path="/" element={<ConnectionsPage />} />
          <Route path="/tables" element={<SelectTablesPage />} />
          <Route path="/jobs" element={<JobsListPage />} />
          <Route path="/jobs/:jobId" element={<JobLayout />}>
            <Route index element={<RelationshipsPage />} />
            <Route path="relationships" element={<RelationshipsPage />} />
            <Route path="canvas" element={<CanvasPage />} />
            <Route path="mapping" element={<MappingPage />} />
            <Route path="run" element={<RunPage />} />
          </Route>
        </Routes>
      </main>
    </div>
  );
}

export default App;
