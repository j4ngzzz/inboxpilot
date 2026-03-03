"use client";

import { useEffect, useState } from "react";
import { Sun, Moon } from "@phosphor-icons/react";
import { motion } from "framer-motion";

export function ThemeToggle() {
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [mounted, setMounted] = useState(false);

  useEffect(() => {
    setMounted(true);
    const stored = localStorage.getItem("theme") as "light" | "dark" | null;
    const preferred = window.matchMedia("(prefers-color-scheme: dark)").matches
      ? "dark"
      : "light";
    const active = stored ?? preferred;
    setTheme(active);
    document.documentElement.setAttribute("data-theme", active);
  }, []);

  const toggle = () => {
    const next = theme === "light" ? "dark" : "light";
    setTheme(next);
    localStorage.setItem("theme", next);
    document.documentElement.setAttribute("data-theme", next);
  };

  // Prevent hydration mismatch — render placeholder until mounted
  if (!mounted) {
    return (
      <button
        aria-label="Toggle theme"
        className="p-2 rounded"
        style={{ color: "var(--color-text-muted)", width: 36, height: 36 }}
      />
    );
  }

  return (
    <motion.button
      onClick={toggle}
      aria-label={`Switch to ${theme === "light" ? "dark" : "light"} mode`}
      className="p-2 rounded"
      style={{ color: "var(--color-text-muted)" }}
      whileHover={{ scale: 1.1 }}
      whileTap={{ scale: 0.9 }}
      transition={{ duration: 0.15 }}
    >
      <AnimateIcon isDark={theme === "dark"} />
    </motion.button>
  );
}

function AnimateIcon({ isDark }: { isDark: boolean }) {
  return (
    <motion.div
      key={isDark ? "moon" : "sun"}
      initial={{ rotate: -30, opacity: 0, scale: 0.8 }}
      animate={{ rotate: 0, opacity: 1, scale: 1 }}
      exit={{ rotate: 30, opacity: 0, scale: 0.8 }}
      transition={{ duration: 0.2 }}
    >
      {isDark ? (
        <Moon size={18} weight="fill" aria-hidden="true" />
      ) : (
        <Sun size={18} weight="fill" aria-hidden="true" />
      )}
    </motion.div>
  );
}
