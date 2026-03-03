"use client";

import { FileDropZone } from "@/components/ui/FileDropZone";
import { ErrorAlert } from "@/components/ui/ErrorAlert";
import { useDmarcUpload } from "@/hooks/useDmarcUpload";
import { CheckCircle } from "@phosphor-icons/react";
import type { DmarcUploadResponse } from "@/lib/types";

interface ReportUploaderProps {
  domainId: string;
  onSuccess?: (result: DmarcUploadResponse) => void;
}

export function ReportUploader({ domainId, onSuccess }: ReportUploaderProps) {
  const { mutate, isPending, error, data, reset } = useDmarcUpload();

  const handleFile = (file: File) => {
    reset();
    mutate({ file, domainId }, { onSuccess: onSuccess });
  };

  if (data) {
    return (
      <div
        className="rounded-card p-4 flex items-start gap-3"
        style={{
          background: "var(--color-success-subtle)",
          border: "1px solid var(--color-success)",
        }}
      >
        <CheckCircle
          weight="fill"
          size={18}
          className="flex-shrink-0 mt-0.5"
          style={{ color: "var(--color-success)" }}
          aria-hidden="true"
        />
        <div className="space-y-1">
          <p className="text-sm font-medium" style={{ color: "var(--color-text-primary)" }}>
            Report uploaded successfully
          </p>
          <div className="text-xs space-y-0.5" style={{ color: "var(--color-text-secondary)" }}>
            <p>Org: {data.org_name}</p>
            <p>
              Messages: {data.total_messages.toLocaleString()} —{" "}
              <span style={{ color: "var(--color-success)" }}>
                {data.pass_count} pass
              </span>{" "}
              /{" "}
              <span style={{ color: "var(--color-error)" }}>
                {data.fail_count} fail
              </span>
            </p>
          </div>
          <button
            onClick={reset}
            className="text-xs underline underline-offset-2 mt-1"
            style={{ color: "var(--color-brand)" }}
          >
            Upload another
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-3">
      {error && (
        <ErrorAlert message={(error as Error).message} dismissible={false} />
      )}
      <FileDropZone
        accept=".xml,.gz,.zip"
        onFile={handleFile}
        isUploading={isPending}
        hint="Drop a DMARC aggregate report here"
      />
    </div>
  );
}
