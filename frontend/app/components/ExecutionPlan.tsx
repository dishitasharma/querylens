
"use client";

import { useMemo, useState } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  type Node,
  type Edge,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";

interface PlanNode {
  "Node Type"?: string;
  "Relation Name"?: string;
  "Alias"?: string;
  "Index Name"?: string;
  "Startup Cost"?: number;
  "Total Cost"?: number;
  "Plan Rows"?: number;
  "Actual Rows"?: number;
  "Actual Total Time"?: number;
  Plans?: PlanNode[];
  [key: string]: unknown;
}

interface Props {
  executionPlan?: Array<{ Plan?: PlanNode }>;
}

interface SelectedPlanNode {
  id: string;
  data: {
    label: string;
    details: PlanNode;
  };
}

function countPlanNodes(plan: PlanNode): number {
  return (
    1 +
    (plan.Plans ?? []).reduce(
      (total, child) => total + countPlanNodes(child),
      0
    )
  );
}

function buildFlow(plan: PlanNode) {
  const nodes: Node[] = [];
  const edges: Edge[] = [];
  let nextLeaf = 0;
  let nextId = 0;

  function visit(
    current: PlanNode,
    depth: number,
    parentId?: string
  ): number {
    const id = `plan-${nextId++}`;
    const children = current.Plans ?? [];

    const childCenters = children.map((child) =>
      visit(child, depth + 1, id)
    );

    let center: number;

    if (childCenters.length > 0) {
      center =
        childCenters.reduce((sum, value) => sum + value, 0) /
        childCenters.length;
    } else {
      center = nextLeaf;
      nextLeaf += 1;
    }

    const nodeType = current["Node Type"] ?? "Unknown Node";
    const relation = current["Relation Name"];

    const nodeColors =
    nodeType.includes("Index")
        ? {
            background: "#102b25",
            border: "1px solid #34d399",
        }
        : nodeType === "Seq Scan"
        ? {
            background: "#302016",
            border: "1px solid #fb923c",
        }
        : nodeType.includes("Bitmap")
        ? {
            background: "#292044",
            border: "1px solid #a78bfa",
        }
        : {
            background: "#102334",
            border: "1px solid #22d3ee",
        };

    const label = relation
      ? `${nodeType}\n${relation}`
      : nodeType;

    const cost = current["Total Cost"] ?? 0;
    const rows = current["Plan Rows"] ?? 0;

    nodes.push({
      id,
      position: {
        x: center * 260,
        y: depth * 165,
      },
      data: {
        label: `${label}\nCost: ${cost} | Rows: ${rows}`,
        details: current,
      },
      style: {
        ...nodeColors,
        color: "#e2f5ff",
        borderRadius: "12px",
        padding: "14px",
        width: 210,
        fontSize: "12px",
        fontWeight: 600,
        whiteSpace: "pre-line",
        textAlign: "center",
        },
    });

    if (parentId) {
      edges.push({
        id: `edge-${parentId}-${id}`,
        source: parentId,
        target: id,
        animated: false,
        style: { stroke: "#22d3ee", strokeWidth: 2 },
      });
    }

    return center;
  }

  visit(plan, 0);

  return { nodes, edges };
}

export default function ExecutionPlan({ executionPlan }: Props) {
  const [selectedNode, setSelectedNode] =
    useState<SelectedPlanNode | null>(null);

  const rootPlan = executionPlan?.[0]?.Plan;

  const flow = useMemo(() => {
    if (!rootPlan) {
      return { nodes: [], edges: [] };
    }

    const operationCount = countPlanNodes(rootPlan);
    const totalCost = rootPlan["Total Cost"] ?? 0;
    const estimatedRows = rootPlan["Plan Rows"] ?? 0;

    return buildFlow(rootPlan);
  }, [rootPlan]);

  if (!rootPlan) {
    return (
      <div className="rounded-xl border border-slate-800 bg-[#111a29] p-6">
        <p className="text-sm text-slate-400">
          No execution plan is available to visualize.
        </p>
      </div>
    );
  }

  return (
    <section className="overflow-hidden rounded-xl border border-slate-800 bg-[#111a29]">
      <div className="border-b border-slate-800 p-5">
        <h3 className="font-semibold text-white">
          Interactive Execution Plan
        </h3>
        <p className="mt-1 text-xs text-slate-400">
          Explore PostgreSQL operations. Click any node to inspect its details.
        </p>
      </div>

      <div className="grid grid-cols-1 gap-3 border-b border-slate-800 p-5 sm:grid-cols-3">
        <div className="rounded-lg bg-[#090e18] p-4">
            <p className="text-xs text-slate-400">Total estimated cost</p>
            <p className="mt-2 text-xl font-semibold text-white">
            {(rootPlan["Total Cost"] ?? 0).toLocaleString()}
            </p>
        </div>

        <div className="rounded-lg bg-[#090e18] p-4">
            <p className="text-xs text-slate-400">Estimated rows</p>
            <p className="mt-2 text-xl font-semibold text-white">
            {(rootPlan["Plan Rows"] ?? 0).toLocaleString()}
            </p>
        </div>

        <div className="rounded-lg bg-[#090e18] p-4">
            <p className="text-xs text-slate-400">Plan operations</p>
            <p className="mt-2 text-xl font-semibold text-white">
            {countPlanNodes(rootPlan)}
            </p>
        </div>
        </div>

      <div className="h-[480px] w-full bg-[#090e18]">
        <ReactFlow
          nodes={flow.nodes}
          edges={flow.edges}
          fitView
          fitViewOptions={{ padding: 0.25 }}
          onNodeClick={(_, node) =>
            setSelectedNode({
                id: node.id,
                data: {
                label: String(node.data.label ?? ""),
                details: node.data.details as PlanNode,
                },
            })
            }
          nodesDraggable
          nodesConnectable={false}
          elementsSelectable
          proOptions={{ hideAttribution: true }}
        >
          <Background color="#263548" gap={22} />
          <Controls />
          <MiniMap
            nodeColor="#22d3ee"
            maskColor="rgba(9, 14, 24, 0.7)"
          />
        </ReactFlow>
      </div>

      <div className="border-t border-slate-800 p-5">
        {selectedNode ? (
          <div>
            <div className="flex items-center justify-between gap-3">
              <h4 className="font-semibold text-cyan-300">
                {String(selectedNode.data.details["Node Type"] ?? "Plan node")}
              </h4>
              <button
                onClick={() => setSelectedNode(null)}
                className="text-xs text-slate-400 hover:text-white"
              >
                Clear selection
              </button>
            </div>

            <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {[
                ["Relation", selectedNode.data.details["Relation Name"]],
                ["Index", selectedNode.data.details["Index Name"]],
                ["Startup cost", selectedNode.data.details["Startup Cost"]],
                ["Total cost", selectedNode.data.details["Total Cost"]],
                ["Estimated rows", selectedNode.data.details["Plan Rows"]],
                ["Actual rows", selectedNode.data.details["Actual Rows"]],
                ["Actual time", selectedNode.data.details["Actual Total Time"]],
              ].map(([label, value]) => (
                <div
                  key={String(label)}
                  className="rounded-lg bg-[#090e18] p-3"
                >
                  <p className="text-xs text-slate-500">{label}</p>
                  <p className="mt-1 break-words text-sm text-white">
                    {value === undefined ? "Not available" : String(value)}
                  </p>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <p className="text-sm text-slate-400">
            Select a node in the execution plan to view its details.
          </p>
        )}
      </div>
    </section>
  );
}
