
"use client";

import { useState } from "react";

interface BenchmarkResult {
  success: boolean;
  repetitions: number;
  execution_times_ms: number[];
  minimum_execution_time_ms: number;
  maximum_execution_time_ms: number;
  median_execution_time_ms: number;
  planning_times_ms: number[];
  total_buffer_metrics: {
    shared_hit_blocks: number;
    shared_read_blocks: number;
    shared_dirtied_blocks: number;
    shared_written_blocks: number;
  };
  message: string;
}

interface Props {
  sql: string;
}

export default function BenchmarkPanel({ sql }: Props) {
  const [repetitions, setRepetitions] = useState(3);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState<BenchmarkResult | null>(null);

  async function runBenchmark() {
    setLoading(true);
    setError("");
    setResult(null);

    try {
      const response = await fetch(
        "http://127.0.0.1:8000/api/v1/queries/benchmark",
        {
          method: "POST",
          headers: {
            "Content-Type": "application/json",
            Accept: "application/json",
          },
          body: JSON.stringify({
            sql,
            repetitions,
          }),
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(
          typeof data.detail === "string"
            ? data.detail
            : "Benchmark request failed."
        );
      }

      if (!data.success) {
        throw new Error(data.message || "Benchmark failed.");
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

  return (
    <section className="space-y-5 rounded-xl border border-slate-800 bg-[#111a29] p-5">
      <div>
        <p className="text-sm font-semibold text-white">Query Benchmark</p>
        <p className="mt-1 text-xs text-slate-400">
          Measure actual PostgreSQL query execution time across repeated runs.
        </p>
      </div>

      <div className="flex flex-wrap items-end gap-4">
        <div>
          <label className="mb-2 block text-xs text-slate-400">
            Number of repetitions
          </label>
          <select
            value={repetitions}
            onChange={(event) => setRepetitions(Number(event.target.value))}
            className="rounded-lg border border-slate-700 bg-[#090e18] px-4 py-2.5 text-sm text-white outline-none focus:border-cyan-400"
          >
            <option value={1}>1 run</option>
            <option value={2}>2 runs</option>
            <option value={3}>3 runs</option>
          </select>
        </div>

        <button
          onClick={runBenchmark}
          disabled={loading || !sql.trim()}
          className="rounded-lg bg-cyan-400 px-5 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-cyan-300 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading ? "Benchmarking..." : "Run Benchmark →"}
        </button>
      </div>

      {error && (
        <div className="rounded-lg border border-red-500/30 bg-red-500/10 p-3 text-sm text-red-300">
          {error}
        </div>
      )}

      {loading && (
        <p className="text-sm text-cyan-300">
          Running your query and collecting performance metrics...
        </p>
      )}

      {result && (
        <div className="space-y-5">
          <div className="flex items-center gap-2 text-sm text-emerald-400">
            <span>●</span>
            {result.message}
          </div>

          <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
            {[
              ["Median execution", result.median_execution_time_ms],
              ["Fastest execution", result.minimum_execution_time_ms],
              ["Slowest execution", result.maximum_execution_time_ms],
            ].map(([label, value]) => (
              <div
                key={String(label)}
                className="rounded-lg border border-slate-800 bg-[#090e18] p-4"
              >
                <p className="text-xs text-slate-400">{label}</p>
                <p className="mt-2 text-2xl font-semibold text-white">
                  {Number(value).toFixed(3)}
                  <span className="ml-1 text-sm font-normal text-slate-400">
                    ms
                  </span>
                </p>
              </div>
            ))}
          </div>

          <div>
            <h4 className="mb-3 text-sm font-semibold text-white">
              Execution time by run
            </h4>

            <div className="space-y-3">
              {result.execution_times_ms.map((time, index) => {
                const maximum = Math.max(
                  ...result.execution_times_ms,
                  0.001
                );

                return (
                  <div key={index}>
                    <div className="mb-1 flex justify-between text-xs">
                      <span className="text-slate-400">
                        Run {index + 1}
                      </span>
                      <span className="text-white">
                        {time.toFixed(3)} ms
                      </span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-slate-800">
                      <div
                        className="h-full rounded-full bg-cyan-400"
                        style={{
                          width: `${Math.max((time / maximum) * 100, 1)}%`,
                        }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          <div>
            <h4 className="mb-3 text-sm font-semibold text-white">
              Buffer metrics
            </h4>

            <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
              {[
                ["Shared hits", result.total_buffer_metrics.shared_hit_blocks],
                ["Shared reads", result.total_buffer_metrics.shared_read_blocks],
                ["Dirtied blocks", result.total_buffer_metrics.shared_dirtied_blocks],
                ["Written blocks", result.total_buffer_metrics.shared_written_blocks],
              ].map(([label, value]) => (
                <div
                  key={String(label)}
                  className="rounded-lg bg-[#090e18] p-3"
                >
                  <p className="text-xs text-slate-500">{label}</p>
                  <p className="mt-2 text-lg font-semibold text-white">
                    {value}
                  </p>
                </div>
              ))}
            </div>
          </div>

          <div>
            <h4 className="mb-2 text-sm font-semibold text-white">
              Planning times
            </h4>
            <div className="flex flex-wrap gap-2">
              {result.planning_times_ms.map((time, index) => (
                <span
                  key={index}
                  className="rounded-md border border-slate-700 px-3 py-2 text-xs text-slate-300"
                >
                  Run {index + 1}: {time.toFixed(3)} ms
                </span>
              ))}
            </div>
          </div>
        </div>
      )}
    </section>
  );
}
