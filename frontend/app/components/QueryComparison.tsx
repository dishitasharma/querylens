
"use client";

import { useState } from "react";

interface PlanMetrics {
  node_type: string;
  total_cost: number | null;
  plan_rows: number | null;
  index_name: string | null;
  relation_name: string | null;
}

interface ComparisonResponse {
  success: boolean;
  comparison?: {
    before: PlanMetrics;
    after: PlanMetrics;
    scan_changed: boolean;
    cost_reduction_percent: number | null;
    improved: boolean | null;
  };
  message: string;
}

export default function QueryComparison() {
  const [beforeSql, setBeforeSql] = useState(
    "SELECT * FROM public.querylens_demo_customers WHERE status = 'regular';"
  );

  const [afterSql, setAfterSql] = useState(
    "SELECT * FROM public.querylens_demo_customers WHERE status = 'rare';"
  );

  const [result, setResult] = useState<ComparisonResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function compareQueries() {
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch(
        "http://127.0.0.1:8000/api/v1/queries/compare",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
          body: JSON.stringify({
            before_sql: beforeSql,
            after_sql: afterSql,
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Query comparison failed."
        );
      }

      if (!data.success) {
        throw new Error(data.message || "Could not compare queries.");
      }

      setResult(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Could not connect to QueryLens API."
      );
    } finally {
      setLoading(false);
    }
  }

  const comparison = result?.comparison;

  return (
    <section className="space-y-5">
      <div>
        <p className="text-sm text-cyan-400">QUERY OPTIMIZATION</p>
        <h2 className="mt-2 text-2xl font-bold text-white">
          Compare SQL Queries
        </h2>
        <p className="mt-2 text-sm text-slate-400">
          Compare PostgreSQL execution plans to understand the impact
          of query changes.
        </p>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <div className="rounded-xl border border-slate-800 bg-[#111a29] p-5">
          <h3 className="mb-3 font-semibold text-white">
            Original Query
          </h3>
          <textarea
            value={beforeSql}
            onChange={(event) => setBeforeSql(event.target.value)}
            spellCheck={false}
            className="min-h-48 w-full rounded-lg border border-slate-800 bg-[#090e18] p-4 font-mono text-sm leading-6 text-cyan-100 outline-none focus:border-cyan-500"
          />
        </div>

        <div className="rounded-xl border border-slate-800 bg-[#111a29] p-5">
          <h3 className="mb-3 font-semibold text-white">
            Modified Query
          </h3>
          <textarea
            value={afterSql}
            onChange={(event) => setAfterSql(event.target.value)}
            spellCheck={false}
            className="min-h-48 w-full rounded-lg border border-slate-800 bg-[#090e18] p-4 font-mono text-sm leading-6 text-cyan-100 outline-none focus:border-cyan-500"
          />
        </div>
      </div>

      <button
        onClick={compareQueries}
        disabled={loading || !beforeSql.trim() || !afterSql.trim()}
        className="rounded-lg bg-cyan-400 px-6 py-3 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-50"
      >
        {loading ? "Comparing..." : "Compare Execution Plans →"}
      </button>

      {error && (
        <div className="rounded-xl border border-red-500/30 bg-red-500/10 p-4 text-sm text-red-300">
          {error}
        </div>
      )}

      {comparison && (
        <div className="space-y-5">
          <div className="rounded-xl border border-slate-800 bg-[#111a29] p-5">
            <p className="text-sm text-slate-400">
              Estimated planner cost reduction
            </p>

            <p className={`mt-2 text-4xl font-bold ${
              comparison.improved === true
                ? "text-emerald-400"
                : comparison.improved === false
                ? "text-orange-400"
                : "text-white"
            }`}>
              {comparison.cost_reduction_percent === null
                ? "N/A"
                : `${comparison.cost_reduction_percent}%`}
            </p>

            <p className="mt-2 text-sm text-slate-400">
              {comparison.improved === true
                ? "The modified query has a lower estimated planner cost."
                : comparison.improved === false
                ? "The modified query has a higher estimated planner cost."
                : "The planner costs could not be compared."}
            </p>
          </div>

          <div className="grid gap-5 lg:grid-cols-2">
            {[
              { title: "Original Plan", plan: comparison.before },
              { title: "Modified Plan", plan: comparison.after },
            ].map(({ title, plan }) => (
              <div
                key={title}
                className="rounded-xl border border-slate-800 bg-[#111a29] p-5"
              >
                <h3 className="mb-4 font-semibold text-white">
                  {title}
                </h3>

                <div className="space-y-3">
                  <div className="rounded-lg bg-[#090e18] p-3">
                    <p className="text-xs text-slate-500">Scan type</p>
                    <p className="mt-1 font-semibold text-cyan-300">
                      {plan.node_type}
                    </p>
                  </div>

                  <div className="rounded-lg bg-[#090e18] p-3">
                    <p className="text-xs text-slate-500">
                      Estimated cost
                    </p>
                    <p className="mt-1 text-white">
                      {plan.total_cost ?? "N/A"}
                    </p>
                  </div>

                  <div className="rounded-lg bg-[#090e18] p-3">
                    <p className="text-xs text-slate-500">
                      Estimated rows
                    </p>
                    <p className="mt-1 text-white">
                      {plan.plan_rows ?? "N/A"}
                    </p>
                  </div>

                  <div className="rounded-lg bg-[#090e18] p-3">
                    <p className="text-xs text-slate-500">Index</p>
                    <p className="mt-1 break-words text-white">
                      {plan.index_name ?? "Not used"}
                    </p>
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="rounded-xl border border-slate-800 bg-[#111a29] p-5">
            <h3 className="font-semibold text-white">
              Plan Comparison Findings
            </h3>

            <div className="mt-4 space-y-3 text-sm text-slate-300">
              <p>
                <span className="text-slate-500">Scan strategy changed:</span>{" "}
                {comparison.scan_changed ? "Yes" : "No"}
              </p>
              <p>
                <span className="text-slate-500">Estimated improvement:</span>{" "}
                {comparison.improved === null
                  ? "Undetermined"
                  : comparison.improved
                  ? "Improved"
                  : "Not improved"}
              </p>
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
