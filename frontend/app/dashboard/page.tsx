"use client";

import { useState, useMemo } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Plus, Globe } from "@phosphor-icons/react";
import { DomainCard } from "@/components/dashboard/DomainCard";
import { AddDomainModal } from "@/components/dashboard/AddDomainModal";
import { EmptyState } from "@/components/ui/EmptyState";
import { DomainInput } from "@/components/ui/DomainInput";
import { useAppStore } from "@/lib/store";
import { useRegisterDomain } from "@/hooks/useRegisterDomain";

export default function DashboardPage() {
  const { domains } = useAppStore();
  const [isModalOpen, setIsModalOpen] = useState(false);
  const { mutateAsync: register, isPending } = useRegisterDomain();

  // Intelligent List: sort by score (null → end, lower scores first = worst first)
  const sortedDomains = useMemo(
    () =>
      [...domains].sort((a, b) => {
        if (a.lastScore === null && b.lastScore === null) return 0;
        if (a.lastScore === null) return 1;
        if (b.lastScore === null) return -1;
        return a.lastScore - b.lastScore; // worst (lowest) first
      }),
    [domains]
  );

  const handleQuickAdd = async (domain: string) => {
    try {
      await register(domain);
    } catch {
      // ignore
    }
  };

  return (
    <div className="page-container py-8">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1
            style={{
              fontSize: "var(--text-3xl)",
              fontWeight: 700,
              letterSpacing: "-0.02em",
              color: "var(--color-text-primary)",
            }}
          >
            Dashboard
          </h1>
          <p className="mt-1 text-sm" style={{ color: "var(--color-text-muted)" }}>
            {domains.length} domain{domains.length !== 1 ? "s" : ""} monitored
          </p>
        </div>
        {domains.length > 0 && (
          <button
            onClick={() => setIsModalOpen(true)}
            className="btn-interactive flex items-center gap-2 px-4 py-2 rounded text-sm font-medium"
            style={{
              background: "var(--btn-primary-bg)",
              color: "var(--btn-primary-text)",
              boxShadow: "var(--btn-shadow)",
            }}
          >
            <Plus size={16} aria-hidden="true" />
            Add domain
          </button>
        )}
      </div>

      {domains.length === 0 ? (
        <EmptyState
          icon={<Globe size={48} />}
          title="No domains yet"
          description="Add your first domain to start monitoring email deliverability."
          action={
            <div className="w-full max-w-sm mx-auto">
              <DomainInput
                onSubmit={(d) => { void handleQuickAdd(d); }}
                isLoading={isPending}
                buttonLabel="Add domain"
              />
            </div>
          }
        />
      ) : (
        <motion.div
          className="grid gap-4"
          style={{
            gridTemplateColumns: "repeat(auto-fill, minmax(320px, 1fr))",
          }}
          layout
        >
          <AnimatePresence mode="popLayout">
            {sortedDomains.map((entry) => (
              <DomainCard key={entry.domain} entry={entry} />
            ))}
          </AnimatePresence>
        </motion.div>
      )}

      <AddDomainModal
        isOpen={isModalOpen}
        onClose={() => setIsModalOpen(false)}
      />
    </div>
  );
}
