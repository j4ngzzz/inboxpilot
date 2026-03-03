"use client";

import { useRef, useState, useCallback, type DragEvent, type ChangeEvent } from "react";
import { UploadSimple } from "@phosphor-icons/react";
import { motion } from "framer-motion";

interface FileDropZoneProps {
  accept?: string;
  onFile: (file: File) => void;
  isUploading?: boolean;
  hint?: string;
}

export function FileDropZone({
  accept = ".xml,.gz,.zip",
  onFile,
  isUploading = false,
  hint = "Drop a DMARC report here",
}: FileDropZoneProps) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [isDragging, setIsDragging] = useState(false);

  const handleFile = useCallback(
    (file: File | null) => {
      if (!file) return;
      onFile(file);
    },
    [onFile]
  );

  const onDrop = useCallback(
    (e: DragEvent<HTMLDivElement>) => {
      e.preventDefault();
      setIsDragging(false);
      const file = e.dataTransfer.files?.[0] ?? null;
      handleFile(file);
    },
    [handleFile]
  );

  const onDragOver = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const onDragLeave = () => setIsDragging(false);

  const onInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    handleFile(e.target.files?.[0] ?? null);
    if (inputRef.current) inputRef.current.value = "";
  };

  return (
    <div
      className="relative rounded-card flex flex-col items-center justify-center gap-3 p-8 cursor-pointer"
      style={{
        border: `2px dashed ${isDragging ? "var(--color-brand)" : "var(--color-border)"}`,
        background: isDragging ? "var(--color-brand-subtle)" : "var(--color-bg-subtle)",
        transition: "border-color 0.15s ease, background 0.15s ease",
        minHeight: 160,
      }}
      onDrop={onDrop}
      onDragOver={onDragOver}
      onDragLeave={onDragLeave}
      onClick={() => inputRef.current?.click()}
      role="button"
      tabIndex={0}
      aria-label="Upload file"
      onKeyDown={(e) => {
        if (e.key === "Enter" || e.key === " ") inputRef.current?.click();
      }}
    >
      <input
        ref={inputRef}
        type="file"
        accept={accept}
        className="sr-only"
        onChange={onInputChange}
        aria-hidden="true"
      />

      {isUploading ? (
        <motion.div
          animate={{ rotate: 360 }}
          transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
          style={{ color: "var(--color-brand)" }}
        >
          <UploadSimple size={32} />
        </motion.div>
      ) : (
        <UploadSimple
          size={32}
          style={{ color: isDragging ? "var(--color-brand)" : "var(--color-text-muted)" }}
        />
      )}

      <div className="text-center">
        <p className="text-sm font-medium" style={{ color: "var(--color-text-primary)" }}>
          {isUploading ? "Uploading…" : hint}
        </p>
        <p className="text-xs mt-1" style={{ color: "var(--color-text-muted)" }}>
          {accept.split(",").join(", ")} supported
        </p>
      </div>
    </div>
  );
}
