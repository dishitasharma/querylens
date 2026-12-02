
"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

interface HistoryItem {
  id: string;
  sql: string;
  timestamp: string;
  totalCost: number;
  estimatedRows: number;
  scanType: string;
}

interface Props {
  history: HistoryItem[];
  onNavigate?: (page: string) => void;
}

const COLORS = ["#34d399", "#fb923c", "#a78bfa", "#22d3ee", "#f472b6"];

export default function AnalyticsDashboard({
  history,
  onNavigate,
}: Props) {
  const totalQueries = history.length;

  const averageCost =
    totalQueries > 0
      ? history.reduce((sum, item) => sum + item.totalCost, 0) /
        totalQueries
      : 0;

  const optimizedCount = history.filter((item) =>
    item.scanType.toLowerCase().includes("index")
  ).length;

  const optimizedPercentage =
    totalQueries > 0
      ? (optimizedCount / totalQueries) * 100
      : 0;

  const scanCounts = history.reduce<Record<string, number>>(
    (counts, item) => {
      counts[item.scanType] = (counts[item.scanType] ?? 0) + 1;
      return counts;
    },
    {}
  );

  const scanData = Object.entries(scanCounts).map(([name, value]) => ({
    name,
    value,
  }));

  const recentQueries = [...history]
    .slice(0, 8)
    .reverse()
    .map((item, index) => ({
      name: `Q${index + 1}`,
      cost: item.totalCost,
    }));

  const recentActivity = history.slice(0, 5);

  const mostCommonScan =
    scanData.length > 0
      ? [...scanData].sort((a, b) => b.value - a.value)[0].name
      : "N/A";

  function navigate(page: string) {
    onNavigate?.(page);
  }

  return (
    <section className="space-y-7">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <p className="text-sm font-medium tracking-wider text-cyan-400">
            WORKSPACE OVERVIEW
          </p>
          <h2 className="mt-2 text-3xl font-bold text-white">
            Database Performance
          </h2>
          <p className="mt-2 text-sm text-slate-400">
            Monitor your PostgreSQL query analysis and optimization activity.
          </p>
        </div>

        <button
          onClick={() => navigate("Query Analyzer")}
          className="rounded-lg bg-cyan-400 px-5 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300"
        >
          Analyze a query →
        </button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {[
          {
            label: "Total analyses",
            value: totalQueries.toString(),
            description: "Saved query analyses",
            color: "text-white",
          },
          {
            label: "Average estimated cost",
            value: averageCost.toFixed(2),
            description: "PostgreSQL planner cost",
            color: "text-cyan-300",
          },
          {
            label: "Most common scan",
            value: mostCommonScan,
            description: "Across saved analyses",
            color: "text-emerald-300",
          },
          {
            label: "Index scan share",
            value: `${optimizedPercentage.toFixed(1)}%`,
            description: "Queries with an Index Scan at the root",
            color: "text-violet-300",
          },
        ].map((metric) => (
          <div
            key={metric.label}
            className="rounded-xl border border-slate-800 bg-[#111a29] p-5"
          >
            <p className="text-sm text-slate-400">{metric.label}</p>
            <p className={`mt-3 break-words text-2xl font-bold ${metric.color}`}>
              {metric.value}
            </p>
            <p className="mt-2 text-xs text-slate-500">
              {metric.description}
            </p>
          </div>
        ))}
      </div>

      <div className="grid gap-5 xl:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-[#111a29] p-5">
          <div>
            <h3 className="font-semibold text-white">
              Estimated Query Cost
            </h3>
            <p className="mt-1 text-xs text-slate-400">
              Planner cost across recent saved analyses
            </p>
          </div>

          {recentQueries.length === 0 ? (
            <p className="mt-8 rounded-lg bg-[#090e18] p-5 text-sm text-slate-400">
              Analyze queries to populate this chart.
            </p>
          ) : (
            <div className="mt-5 h-[280px]">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={recentQueries}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#263548" />
                  <XAxis dataKey="name" stroke="#94a3b8" />
                  <YAxis stroke="#94a3b8" />
                  <Tooltip
                    contentStyle={{
                      background: "#111a29",
                      border: "1px solid #334155",
                      borderRadius: "8px",
                      color: "#fff",
                    }}
                    formatter={(value) => [String(value), "Estimated cost"]}
                  />
                  <Bar
                    dataKey="cost"
                    fill="#22d3ee"
                    radius={[5, 5, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#111a29] p-5">
          <div>
            <h3 className="font-semibold text-white">
              Scan Distribution
            </h3>
            <p className="mt-1 text-xs text-slate-400">
              Root-level scan operations in saved plans
            </p>
          </div>

          {scanData.length === 0 ? (
            <p className="mt-8 rounded-lg bg-[#090e18] p-5 text-sm text-slate-400">
              Scan distribution will appear after query analysis.
            </p>
          ) : (
            <div className="mt-5 h-[280px]">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={scanData}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={95}
                    label
                  >
                    {scanData.map((entry, index) => (
                      <Cell
                        key={entry.name}
                        fill={COLORS[index % COLORS.length]}
                      />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={{
                      background: "#111a29",
                      border: "1px solid #334155",
                      borderRadius: "8px",
                      color: "#fff",
                    }}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          )}
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-[#111a29] p-5">
        <div className="flex items-center justify-between gap-3">
          <div>
            <h3 className="font-semibold text-white">Recent Activity</h3>
            <p className="mt-1 text-xs text-slate-400">
              Your latest query analyses
            </p>
          </div>

          <button
            onClick={() => navigate("Query History")}
            className="text-xs font-medium text-cyan-400 hover:text-cyan-300"
          >
            View all →
          </button>
        </div>

        {recentActivity.length === 0 ? (
          <p className="mt-5 rounded-lg bg-[#090e18] p-5 text-sm text-slate-400">
            No activity yet. Analyze your first SQL query to get started.
          </p>
        ) : (
          <div className="mt-4 space-y-3">
            {recentActivity.map((item) => (
              <div
                key={item.id}
                className="flex flex-col gap-3 rounded-lg border border-slate-800 bg-[#090e18] p-4 sm:flex-row sm:items-center sm:justify-between"
              >
                <div className="min-w-0">
                  <p className="truncate font-mono text-sm text-slate-200">
                    {item.sql.replace(/\s+/g, " ").trim()}
                  </p>
                  <p className="mt-2 text-xs text-slate-500">
                    {new Date(item.timestamp).toLocaleString()}
                  </p>
                </div>

                <div className="flex shrink-0 flex-wrap items-center gap-3 text-xs">
                  <span className="rounded-full bg-cyan-400/10 px-3 py-1 text-cyan-300">
                    {item.scanType}
                  </span>
                  <span className="text-slate-400">
                    Cost: {item.totalCost}
                  </span>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="rounded-xl border border-slate-800 bg-[#111a29] p-5">
        <h3 className="font-semibold text-white">Quick Actions</h3>
        <p className="mt-1 text-xs text-slate-400">
          Continue working with your SQL queries
        </p>

        <div className="mt-4 grid gap-3 sm:grid-cols-2">
          <button
            onClick={() => navigate("Query Analyzer")}
            className="rounded-lg border border-slate-700 bg-[#090e18] p-4 text-left transition hover:border-cyan-500"
          >
            <p className="font-medium text-white">Query Analyzer →</p>
            <p className="mt-1 text-xs text-slate-400">
              Inspect execution plans and recommendations.
            </p>
          </button>

          <button
            onClick={() => navigate("Query Comparison")}
            className="rounded-lg border border-slate-700 bg-[#090e18] p-4 text-left transition hover:border-cyan-500"
          >
            <p className="font-medium text-white">Compare Queries →</p>
            <p className="mt-1 text-xs text-slate-400">
              Compare two PostgreSQL execution plans.
            </p>
          </button>
        </div>
      </div>
    </section>
  );
}
