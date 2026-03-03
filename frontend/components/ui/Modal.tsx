"use client";

import { useEffect, useRef, type ReactNode } from "react";
import { X } from "@phosphor-icons/react";
import { AnimatePresence, motion } from "framer-motion";

interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title: string;
  children: ReactNode;
}

export function Modal({ isOpen, onClose, title, children }: ModalProps) {
  const dialogRef = useRef<HTMLDialogElement>(null);

  // Close on Escape
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === "Escape" && isOpen) onClose();
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [isOpen, onClose]);

  // Focus trap — move focus into modal when opened
  useEffect(() => {
    if (isOpen) {
      const focusable = dialogRef.current?.querySelector<HTMLElement>(
        'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
      );
      focusable?.focus();
    }
  }, [isOpen]);

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          {/* Backdrop */}
          <motion.div
            key="backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="fixed inset-0 z-40"
            style={{ background: "oklch(0 0 0 / 0.5)", backdropFilter: "blur(4px)" }}
            onClick={onClose}
            aria-hidden="true"
          />

          {/* Dialog */}
          <motion.dialog
            ref={dialogRef}
            key="dialog"
            initial={{ opacity: 0, scale: 0.96, y: 8 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.96, y: 8 }}
            transition={{ duration: 0.2, ease: [0.16, 1, 0.3, 1] }}
            open
            aria-modal="true"
            aria-labelledby="modal-title"
            className="fixed inset-0 z-50 m-auto rounded-card p-6 shadow-lg w-full max-w-md"
            style={{
              background: "var(--color-surface)",
              border: "var(--card-border)",
              maxHeight: "90dvh",
              overflowY: "auto",
            }}
          >
            <div className="flex items-center justify-between mb-4">
              <h2
                id="modal-title"
                className="text-lg font-semibold"
                style={{ color: "var(--color-text-primary)" }}
              >
                {title}
              </h2>
              <button
                onClick={onClose}
                aria-label="Close modal"
                className="rounded p-1"
                style={{ color: "var(--color-text-muted)" }}
              >
                <X size={18} aria-hidden="true" />
              </button>
            </div>
            {children}
          </motion.dialog>
        </>
      )}
    </AnimatePresence>
  );
}
