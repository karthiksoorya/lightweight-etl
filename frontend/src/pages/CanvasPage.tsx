import { useEffect, useState, useCallback } from "react";
import { useParams } from "react-router-dom";
import {
  ReactFlow,
  Background,
  Controls,
  type Node,
  type Edge,
  type NodeProps,
  Handle,
  Position,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
import { api } from "../api";
import type { JobTable, Relationship, TableColumnsResponse } from "../types";

interface TableNodeData {
  step: number | null;
  tableName: string;
  primaryKey: string[];
  fkColumns: string[];
  [key: string]: unknown;
}

function TableNode({ data }: NodeProps<Node<TableNodeData>>) {
  return (
    <div className="table-node">
      <Handle type="target" position={Position.Left} />
      <div className="head">
        {data.step != null && <span className="step-badge">{data.step}</span>}
        {data.tableName}
      </div>
      <div className="body">
        {data.primaryKey.map((pk) => (
          <div className="col-row" key={pk}><span className="pk-tag">PK</span>{pk}</div>
        ))}
        {data.fkColumns.map((fk) => (
          <div className="col-row" key={fk}><span className="fk-tag">FK</span>{fk}</div>
        ))}
      </div>
      <Handle type="source" position={Position.Right} />
    </div>
  );
}

const nodeTypes = { tableNode: TableNode };

export default function CanvasPage() {
  const { jobId } = useParams();
  const id = Number(jobId);
  const [nodes, setNodes] = useState<Node<TableNodeData>[]>([]);
  const [edges, setEdges] = useState<Edge[]>([]);
  const [error, setError] = useState<string | null>(null);

  const build = useCallback(async () => {
    try {
      const order = await api.computeLoadOrder(id);
      const [tables, relationships] = await Promise.all([api.listJobTables(id), api.listRelationships(id)]);
      const stepByTable = new Map(order.map((o) => [o.source_table_id, o.load_order_step]));

      const columnsByTable = new Map<number, TableColumnsResponse>();
      await Promise.all(
        tables.map(async (t: JobTable) => {
          const cols = await api.getTableColumns(t.source_table_id);
          columnsByTable.set(t.source_table_id, cols);
        })
      );

      const fkColumnsFor = (sourceTableId: number) =>
        relationships
          .filter((r: Relationship) => r.child_table_id === sourceTableId)
          .map((r: Relationship) => r.child_column);

      const byStep = new Map<number, JobTable[]>();
      for (const t of tables) {
        const step = stepByTable.get(t.source_table_id) ?? 1;
        if (!byStep.has(step)) byStep.set(step, []);
        byStep.get(step)!.push(t);
      }

      const newNodes: Node<TableNodeData>[] = [];
      for (const [step, tablesInStep] of byStep.entries()) {
        tablesInStep.forEach((t, idx) => {
          newNodes.push({
            id: `t${t.source_table_id}`,
            type: "tableNode",
            position: { x: (step - 1) * 260, y: idx * 160 },
            data: {
              step: stepByTable.get(t.source_table_id) ?? null,
              tableName: t.table_name,
              primaryKey: columnsByTable.get(t.source_table_id)?.primary_key ?? [],
              fkColumns: fkColumnsFor(t.source_table_id),
            },
          });
        });
      }

      const newEdges: Edge[] = relationships.map((r: Relationship) => ({
        id: `e${r.id}`,
        source: `t${r.parent_table_id}`,
        target: `t${r.child_table_id}`,
        label: r.child_column,
        animated: false,
      }));

      setNodes(newNodes);
      setEdges(newEdges);
    } catch (e) {
      setError(String(e));
    }
  }, [id]);

  useEffect(() => { build(); }, [build]);

  return (
    <div>
      <p className="lede">
        Tables lay out left-to-right by load order. Arrows show parent → child dependency; step numbers are the order
        rows will be inserted into the target.
      </p>
      <div className="canvas-wrap">
        <ReactFlow nodes={nodes} edges={edges} nodeTypes={nodeTypes} fitView proOptions={{ hideAttribution: true }}>
          <Background />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>
      {error && <div className="error-banner">{error}</div>}
    </div>
  );
}
