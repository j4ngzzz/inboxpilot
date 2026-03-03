"use client";

import { create } from "zustand";
import { persist } from "zustand/middleware";
import type { DomainEntry } from "./types";

interface ActiveDiagnostic {
  taskId: string;
  domain: string;
}

interface AppStore {
  // User identity — auto-generated UUID, persisted across sessions
  userId: string;

  // Domain list — local workaround for missing GET /api/domains
  domains: DomainEntry[];
  addDomain: (entry: DomainEntry) => void;
  removeDomain: (domain: string) => void;
  updateDomainScore: (domain: string, score: number | null) => void;

  // Active diagnostic (for progress page)
  activeDiagnostic: ActiveDiagnostic | null;
  setActiveDiagnostic: (diag: ActiveDiagnostic | null) => void;
}

export const useAppStore = create<AppStore>()(
  persist(
    (set) => ({
      userId: crypto.randomUUID(),

      domains: [],

      addDomain: (entry) =>
        set((state) => {
          const exists = state.domains.some((d) => d.domain === entry.domain);
          if (exists) return state;
          return { domains: [entry, ...state.domains] };
        }),

      removeDomain: (domain) =>
        set((state) => ({
          domains: state.domains.filter((d) => d.domain !== domain),
        })),

      updateDomainScore: (domain, score) =>
        set((state) => ({
          domains: state.domains.map((d) =>
            d.domain === domain ? { ...d, lastScore: score } : d
          ),
        })),

      activeDiagnostic: null,
      setActiveDiagnostic: (diag) => set({ activeDiagnostic: diag }),
    }),
    {
      name: "inboxpilot-store",
      partialize: (state) => ({
        userId: state.userId,
        domains: state.domains,
      }),
    }
  )
);
