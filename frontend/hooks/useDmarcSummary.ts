"use client";

import { useQuery } from "@tanstack/react-query";
import { apiCall } from "@/lib/api";
import { API_PATHS } from "@/lib/constants";
import type { DmarcSummaryResponse } from "@/lib/types";

export function useDmarcSummary(domainId: string | null, days: number = 30) {
  return useQuery({
    queryKey: ["dmarc-summary", domainId, days],
    queryFn: () =>
      apiCall<DmarcSummaryResponse>(
        `${API_PATHS.dmarcSummary(domainId!)}?days=${days}`
      ),
    enabled: !!domainId,
    staleTime: 5 * 60 * 1000,
  });
}
