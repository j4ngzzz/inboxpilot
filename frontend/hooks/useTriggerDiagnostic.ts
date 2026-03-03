"use client";

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { apiCallWithMeta } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { API_PATHS } from "@/lib/constants";
import type { DiagnosticRequest, DiagnosticTriggerResponse } from "@/lib/types";

export function useTriggerDiagnostic() {
  const router = useRouter();
  const queryClient = useQueryClient();
  const { userId, setActiveDiagnostic } = useAppStore();

  return useMutation({
    mutationFn: async (
      req: Omit<DiagnosticRequest, "user_id">
    ): Promise<DiagnosticTriggerResponse> => {
      const { data } = await apiCallWithMeta<DiagnosticTriggerResponse>(
        API_PATHS.diagnosticTrigger(req.domain),
        {
          method: "POST",
          body: JSON.stringify({ ...req, user_id: userId }),
        }
      );
      return data;
    },
    onSuccess: (data) => {
      setActiveDiagnostic({ taskId: data.task_id, domain: data.domain });
      // Invalidate stale diagnostic data
      void queryClient.invalidateQueries({
        queryKey: ["diagnostic-latest", data.domain],
      });
      router.push(`/diagnostics/${data.task_id}`);
    },
  });
}
