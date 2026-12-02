
"use client";

import { useMemo, useState } from "react";

export interface HistoryItem {
  id: string;
  sql: string;
  timestamp: string;
  totalCost: number;
  estimatedRows: number;
  scanType: string;
}

interface Props {
  history: HistoryItem[];
  onLoadQuery: (sql: string) => void;
  onClearHistory: () => void;
}

export default function QueryHistory({
  history,
  onLoadQuery,
  onClearHistory,
}: Props) {
  const [search, setSearch] = useState("");
  const [filter, setFilter] = useState("All");

  const filteredHistory = useMemo(() => {
    return history.filter((item) => {
      const matchesSearch = item.sql
        .toLowerCase()
        .includes(search.toLowerCase());

      const matchesFilter =
        filter === "All" ||
        (filter === "Index Scan" &&
          item.scanType.toLowerCase().includes("index")) ||
        (filter === "Sequential Scan" &&
          item.scanType === "Seq Scan") ||
        (filter === "Other" &&
          !item.scanType.toLowerCase().includes("index") &&
          item.scanType !== "Seq Scan");

      return matchesSearch && matchesFilter;
    });
  }, [history, search, filter]);

  return (
    <section className="rounded-xl border border-slate-800 bg-[#111a29] p-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="font-semibold text-white">Query History</h3>
          <p className="mt-1 text-xs text-slate-400">
            {filteredHistory.length} of {history.length} queries
          </p>
        </div>

        {history.length > 0 && (
          <button
            onClick={onClearHistory}
            className="text-xs text-red-400 hover:text-red-300"
          >
            Clear history
          </button>
        )}
      </div>

      <div className="mt-4 flex flex-col gap-3 sm:flex-row">
        <input
          type="text"
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Search SQL queries..."
          className="min-w-0 flex-1 rounded-lg border border-slate-700 bg-[#090e18] px-4 py-3 text-sm text-white outline-none placeholder:text-slate-500 focus:border-cyan-500"
        />

        <select
          value={filter}
          onChange={(event) => setFilter(event.target.value)}
          className="rounded-lg border border-slate-700 bg-[#090e18] px-4 py-3 text-sm text-white outline-none focus:border-cyan-500"
        >
          <option value="All">All scan types</option>
          <option value="Index Scan">Index Scan</option>
          <option value="Sequential Scan">Sequential Scan</option>
          <option value="Other">Other operations</option>
        </select>
      </div>

      {history.length === 0 ? (
        <p className="mt-5 rounded-lg bg-[#090e18] p-4 text-sm text-slate-400">
          No query history yet. Analyze a query to save it here.
        </p>
      ) : filteredHistory.length === 0 ? (
        <p className="mt-5 rounded-lg bg-[#090e18] p-4 text-sm text-slate-400">
          No queries match your search or selected filter.
        </p>
      ) : (
        <div className="mt-4 space-y-3">
          {filteredHistory.map((item) => (
            <div
              key={item.id}
              className="rounded-lg border border-slate-800 bg-[#090e18] p-4"
            >
              <pre className="overflow-x-auto whitespace-pre-wrap break-words text-xs text-slate-300">
                {item.sql}
              </pre>

              <div className="mt-3 flex flex-wrap gap-3 text-xs text-slate-400">
                <span>{item.scanType}</span>
                <span>Cost: {item.totalCost}</span>
                <span>Rows: {item.estimatedRows}</span>
                <span>
                  {new Date(item.timestamp).toLocaleString()}
                </span>
              </div>

              <button
                onClick={() => onLoadQuery(item.sql)}
                className="mt-3 text-xs font-medium text-cyan-400 hover:text-cyan-300"
              >
                Load query into editor →
              </button>
            </div>
          ))}
        </div>
      )}
    </section>
  );
}
