"use client";

import { useState } from "react";
import { ArrowUp, ArrowDown } from "@phosphor-icons/react";

export interface Column<T> {
  key: keyof T;
  header: string;
  align?: "left" | "right" | "center";
  render?: (value: T[keyof T], row: T) => React.ReactNode;
  sortable?: boolean;
}

interface DataTableProps<T> {
  columns: Column<T>[];
  rows: T[];
  keyField: keyof T;
  emptyText?: string;
}

export function DataTable<T>({
  columns,
  rows,
  keyField,
  emptyText = "No data",
}: DataTableProps<T>) {
  const [sortKey, setSortKey] = useState<keyof T | null>(null);
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");

  const handleSort = (key: keyof T) => {
    if (sortKey === key) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir("asc");
    }
  };

  const sorted = [...rows].sort((a, b) => {
    if (!sortKey) return 0;
    const av = a[sortKey];
    const bv = b[sortKey];
    if (av === bv) return 0;
    const cmp = av < bv ? -1 : 1;
    return sortDir === "asc" ? cmp : -cmp;
  });

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm border-collapse">
        <thead>
          <tr style={{ borderBottom: "1px solid var(--color-border)" }}>
            {columns.map((col) => (
              <th
                key={String(col.key)}
                className="py-2 px-3 text-xs font-medium uppercase select-none"
                style={{
                  color: "var(--color-text-muted)",
                  letterSpacing: "0.10em",
                  textAlign: col.align ?? "left",
                  cursor: col.sortable ? "pointer" : "default",
                  whiteSpace: "nowrap",
                }}
                onClick={() => col.sortable && handleSort(col.key)}
              >
                <span className="inline-flex items-center gap-1">
                  {col.header}
                  {col.sortable && sortKey === col.key && (
                    sortDir === "asc"
                      ? <ArrowUp size={12} aria-hidden="true" />
                      : <ArrowDown size={12} aria-hidden="true" />
                  )}
                </span>
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {sorted.length === 0 ? (
            <tr>
              <td
                colSpan={columns.length}
                className="py-8 text-center text-sm"
                style={{ color: "var(--color-text-muted)" }}
              >
                {emptyText}
              </td>
            </tr>
          ) : (
            sorted.map((row) => (
              <tr
                key={String(row[keyField])}
                style={{ borderBottom: "1px solid var(--color-border-subtle)" }}
              >
                {columns.map((col) => (
                  <td
                    key={String(col.key)}
                    className="py-2.5 px-3"
                    style={{
                      color: "var(--color-text-secondary)",
                      textAlign: col.align ?? "left",
                      fontVariantNumeric:
                        col.align === "right" ? "tabular-nums" : undefined,
                    }}
                  >
                    {col.render
                      ? col.render(row[col.key], row)
                      : String(row[col.key] ?? "")}
                  </td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
