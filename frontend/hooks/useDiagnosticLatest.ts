"use client";

import { useQuery } from "@tanstack/react-query";
import { apiCall } from "@/lib/api";
import { API_PATHS } from "@/lib/constants";
import type { DiagnosticSummaryResponse } from "@/lib/types";

export function useDiagnosticLatest(domain: string | null) {
  return useQuery({
    queryKey: ["diagnostic-latest", domain],
    queryFn: () =>
      apiCall<DiagnosticSummaryResponse>(API_PATHS.diagnosticLatest(domain!)),
    enabled: !!domain,
    staleTime: 2 * 60 * 1000,
    refetchOnWindowFocus: true,
  });
}
