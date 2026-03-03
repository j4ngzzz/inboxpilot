"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { uploadFile } from "@/lib/api";
import { API_PATHS } from "@/lib/constants";
import type { DmarcUploadResponse } from "@/lib/types";

interface UploadArgs {
  file: File;
  domainId: string;
}

export function useDmarcUpload() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: ({ file, domainId }: UploadArgs) =>
      uploadFile<DmarcUploadResponse>(API_PATHS.dmarcUpload, file, {
        domain_id: domainId,
      }),
    onSuccess: (_data, { domainId }) => {
      void queryClient.invalidateQueries({
        queryKey: ["dmarc-summary", domainId],
      });
    },
  });
}
