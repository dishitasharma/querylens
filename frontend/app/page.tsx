
"use client";
import QueryHistory, {
  type HistoryItem,
} from "./components/QueryHistory";
import ExecutionPlan from "./components/ExecutionPlan";
import BenchmarkPanel from "./components/BenchmarkPanel";
import AnalyticsDashboard from "./components/AnalyticsDashboard";
import { useEffect, useState } from "react";
import QueryComparison from "./components/QueryComparison";

const initialQuery = `SELECT
    customer_id,
    customer_name
FROM public.querylens_demo_customers
WHERE status = 'rare';`;

interface QueryAnalysis {
  success: boolean;
  execution_plan?: Array<Record<string, unknown>>;
  analysis?: {
    summary?: {
      total_nodes?: number;
      node_types?: string[];
      estimated_total_cost?: number;
      estimated_rows?: number;
    };
    nodes?: Array<{
      node_type?: string;
      relation_name?: string;
      total_cost?: number;
      plan_rows?: number;
    }>;
  };
  performance?: {
    total_findings?: number;
    findings?: Array<{
      title?: string;
      description?: string;
      severity?: string;
    }>;
  };
  recommendations?: {
    total_recommendations?: number;
    recommendations?: Array<{
      title?: string;
      description?: string;
      recommendation?: string;
    }>;
  };
  message?: string;
}

export default function Home() {
  const [query, setQuery] = useState(initialQuery);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<QueryAnalysis | null>(null);
  const [activePage, setActivePage] = useState("Overview");
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [historyLoaded, setHistoryLoaded] = useState(false);

  useEffect(() => {
    try {
      const saved = localStorage.getItem("querylens_history");

      if (saved) {
        const parsed = JSON.parse(saved);

        if (Array.isArray(parsed)) {
          setHistory(parsed);
        }
      }
    } catch {
      console.error("Could not load query history.");
    }

    setHistoryLoaded(true);
  }, []);

  useEffect(() => {
    if (!historyLoaded) return;

    try {
      localStorage.setItem(
        "querylens_history",
        JSON.stringify(history)
      );
    } catch {
      console.error("Could not save query history.");
    }
  }, [history, historyLoaded]);

  function clearHistory() {
    setHistory([]);

    try {
      localStorage.removeItem("querylens_history");
    } catch {
      console.error("Could not clear query history.");
    }
  }
  async function analyzeQuery() {
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch(
        "http://127.0.0.1:8000/api/v1/queries/explain",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
          body: JSON.stringify({ sql: query }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Query analysis failed."
        );
      }

      if (!data.success) {
        throw new Error(data.message || "Unable to analyze query.");
      }

      const plan = data.execution_plan?.[0]?.Plan;

      if (plan) {
        const historyItem: HistoryItem = {
          id: `${Date.now()}-${Math.random()}`,
          sql: query,
          timestamp: new Date().toISOString(),
          totalCost: Number(plan["Total Cost"] ?? 0),
          estimatedRows: Number(plan["Plan Rows"] ?? 0),
          scanType: String(plan["Node Type"] ?? "Unknown"),
        };

        setHistory((previous) =>
          [historyItem, ...previous].slice(0, 50)
        );
      }

      setResult(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not connect to the QueryLens API."
      );
    } finally {
      setLoading(false);
    }
  }

  const rootPlan = result?.execution_plan?.[0]?.Plan as
    | Record<string, unknown>
    | undefined;

  const findings = result?.performance?.findings ?? [];
  const recommendations = result?.recommendations?.recommendations ?? [];

  return (
    <main className="min-h-screen bg-[#090d16] text-slate-200">
      <div className="flex min-h-screen">
        <aside className="hidden w-64 shrink-0 border-r border-slate-800 bg-[#0d1320] p-5 md:flex md:flex-col">
          <div className="mb-12 flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-cyan-400 text-xl font-bold text-slate-950">
              Q
            </div>
            <div>
              <h1 className="text-lg font-bold text-white">QueryLens</h1>
              <p className="text-xs text-slate-500">
                SQL Intelligence Platform
              </p>
            </div>
          </div>

          <p className="mb-4 text-xs font-semibold uppercase tracking-widest text-slate-500">
            Workspace
          </p>

          
        <nav className="space-y-2">
          {[
            ["Overview", "◫"],
            ["Query Analyzer", "⌘"],
            ["Benchmarks", "◷"],
            ["Query Comparison", "⇄"],
            ["Query History", "▤"],
          ].map(([name, icon]) => (
            <button
              key={name}
              onClick={() => setActivePage(name)}
              className={`flex w-full items-center gap-3 rounded-lg px-3 py-3 text-left text-sm transition ${
                activePage === name
                  ? "bg-cyan-400/10 text-cyan-300"
                  : "text-slate-400 hover:bg-slate-800 hover:text-white"
              }`}
            >
              <span className="text-lg">{icon}</span>
              {name}
            </button>
          ))}
        </nav>


          <div className="mt-auto rounded-xl border border-slate-800 bg-[#111a29] p-4">
            <div className="mb-2 flex items-center gap-2">
              <span className="h-2 w-2 rounded-full bg-emerald-400" />
              <span className="text-xs text-emerald-300">
                API connection configured
              </span>
            </div>
            <p className="text-sm font-medium text-white">PostgreSQL</p>
            <p className="mt-1 text-xs text-slate-500">querylens</p>
          </div>

          <p className="mt-5 border-t border-slate-800 pt-4 text-xs text-slate-500">
            QueryLens v0.1.0
          </p>
        </aside>

        <section className="min-w-0 flex-1">
          <header className="flex items-center justify-between border-b border-slate-800 px-6 py-5 lg:px-10">
            <div>
              <p className="text-xs text-slate-500">
                Workspace / {activePage}``
              </p>
              <h2 className="mt-1 text-xl font-semibold text-white">
                {activePage}
              </h2>
            </div>
            <span className="rounded-full border border-emerald-500/20 bg-emerald-500/10 px-3 py-2 text-xs text-emerald-300">
              ● API configured
            </span>
          </header>

          <div className="mx-auto max-w-[1450px] space-y-7 p-6 lg:p-10">
            <div>
              <p className="text-sm text-cyan-400">
                POSTGRESQL QUERY ANALYSIS
              </p>
              <h1 className="mt-2 text-3xl font-bold text-white">
                Understand your SQL.{" "}
                <span className="text-cyan-400">Optimize everything.</span>
              </h1>
              <p className="mt-3 text-sm leading-6 text-slate-400">
                Submit a query to inspect its execution plan, performance
                findings and optimization recommendations.
              </p>
            </div>
            {activePage === "Query Analyzer" && (
              <>
            <div className="overflow-hidden rounded-xl border border-slate-800 bg-[#111a29]">
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 px-5 py-4">
                <div>
                  <h3 className="font-semibold text-white">SQL Query Editor</h3>
                  <p className="mt-1 text-xs text-slate-500">
                    Enter your PostgreSQL query below
                  </p>
                </div>
                <span className="rounded-md border border-slate-700 px-3 py-1 text-xs text-slate-400">
                  PostgreSQL
                </span>
              </div>

              <div className="p-4">
                <div className="overflow-hidden rounded-lg border border-slate-800 bg-[#090e18]">
                  <div className="flex items-center gap-2 border-b border-slate-800 px-4 py-3">
                    <span className="h-2.5 w-2.5 rounded-full bg-red-400" />
                    <span className="h-2.5 w-2.5 rounded-full bg-yellow-400" />
                    <span className="h-2.5 w-2.5 rounded-full bg-emerald-400" />
                    <span className="ml-3 text-xs text-slate-500">
                      query.sql
                    </span>
                  </div>

                  <textarea
                    value={query}
                    onChange={(event) => {
                      setQuery(event.target.value);
                      setResult(null);
                      setError("");
                    }}
                    spellCheck={false}
                    className="min-h-64 w-full resize-y bg-transparent p-5 font-mono text-sm leading-7 text-cyan-100 outline-none"
                    placeholder="Write your SQL query here..."
                  />
                </div>

                <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                  <p className="text-xs text-slate-500">
                    Analysis runs through your FastAPI backend.
                  </p>
                  <button
                    onClick={analyzeQuery}
                    disabled={loading || !query.trim()}
                    className="rounded-lg bg-cyan-400 px-6 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-50"
                  >
                    {loading ? "Analyzing..." : "Analyze Query →"}
                  </button>
                </div>
              </div>
            </div>

            {error && (
              <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
                <p className="font-semibold">Analysis failed</p>
                <p className="mt-1">{error}</p>
              </div>
            )}

            {loading && (
              <div className="rounded-xl border border-cyan-500/20 bg-cyan-500/5 p-6 text-center text-sm text-cyan-300">
                Sending query to PostgreSQL for analysis...
              </div>
            )}

            {result && (
              <>
                <div className="flex items-center justify-between">
                  <div>
                    <h2 className="text-xl font-semibold text-white">
                      Analysis Results
                    </h2>
                    <p className="mt-1 text-sm text-emerald-400">
                      {result.message}
                    </p>
                  </div>
                  <span className="rounded-full bg-emerald-500/10 px-3 py-1 text-xs text-emerald-300">
                    Analysis successful
                  </span>
                </div>

                <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
                  {[
                    {
                      label: "Plan node",
                      value: String(rootPlan?.["Node Type"] ?? "N/A"),
                    },
                    {
                      label: "Estimated cost",
                      value: String(
                        result.analysis?.summary?.estimated_total_cost ?? "N/A"
                      ),
                    },
                    {
                      label: "Estimated rows",
                      value: String(
                        result.analysis?.summary?.estimated_rows ?? "N/A"
                      ),
                    },
                    {
                      label: "Plan nodes",
                      value: String(
                        result.analysis?.summary?.total_nodes ?? "N/A"
                      ),
                    },
                  ].map((metric) => (
                    <div
                      key={metric.label}
                      className="rounded-xl border border-slate-800 bg-[#111a29] p-5"
                    >
                      <p className="text-sm text-slate-400">{metric.label}</p>
                      <p className="mt-3 break-words text-xl font-semibold text-white">
                        {metric.value}
                      </p>
                    </div>
                  ))}
                </div>

                <div className="space-y-5">
                  <ExecutionPlan executionPlan={result?.execution_plan} />

                  <div className="rounded-xl border border-slate-800 bg-[#111a29] p-5">
                    <h3 className="font-semibold text-white">
                      Performance Findings
                    </h3>

                    {findings.length === 0 ? (
                      <p className="mt-5 rounded-lg bg-slate-800/50 p-4 text-sm text-slate-400">
                        No performance issues were identified by the current analysis rules.
                      </p>
                    ) : (
                      <div className="mt-4 space-y-3">
                        {findings.map((finding, index) => (
                          <div
                            key={index}
                            className="rounded-lg border border-slate-700 p-3"
                          >
                            <p className="font-medium text-white">
                              {finding.title ?? "Performance finding"}
                            </p>
                            <p className="mt-1 text-sm text-slate-400">
                              {finding.description}
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </div>

                <div className="rounded-xl border border-slate-800 bg-[#111a29] p-5">
                  <h3 className="font-semibold text-white">
                    Optimization Recommendations
                  </h3>
                  {recommendations.length === 0 ? (
                    <p className="mt-4 text-sm text-slate-400">
                      No optimization recommendations were generated for this
                      query.
                    </p>
                  ) : (
                    <div className="mt-4 space-y-3">
                      {recommendations.map((item, index) => (
                        <div
                          key={index}
                          className="rounded-lg border border-slate-700 p-4"
                        >
                          <p className="font-medium text-cyan-300">
                            {item.title ?? "Recommendation"}
                          </p>
                          <p className="mt-2 text-sm text-slate-400">
                            {item.description ?? item.recommendation}
                          </p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                <details className="rounded-xl border border-slate-800 bg-[#111a29] p-5">
                  <summary className="cursor-pointer font-semibold text-white">
                    View complete API response
                  </summary>
                  <pre className="mt-4 overflow-x-auto whitespace-pre-wrap break-words text-xs leading-6 text-cyan-100">
                    {JSON.stringify(result, null, 2)}
                  </pre>
                </details>
              </>
            )}
              </>
          )}
            {activePage === "Overview" && (
             <AnalyticsDashboard 
             history={history}
             onNavigate={setActivePage} />
            )}

            {activePage === "Benchmarks" && (
              <BenchmarkPanel sql={query} />
            )}
            {activePage === "Query Comparison" && (
              <QueryComparison />
            )}

            {activePage === "Query History" && (
              <QueryHistory
                history={history}
                onLoadQuery={(sql) => {
                  setQuery(sql);
                  setResult(null);
                  setError("");
                  setActivePage("Query Analyzer");
                }}
                onClearHistory={clearHistory}
              />
            )}
            <footer className="border-t border-slate-800 pt-5 text-center text-xs text-slate-600">
              QueryLens · Intelligent PostgreSQL Query Analysis & Optimization
            </footer>
          </div>
        </section>
      </div>
    </main>
  );
}
