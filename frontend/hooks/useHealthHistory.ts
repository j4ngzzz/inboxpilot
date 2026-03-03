"use client";

import { useQuery } from "@tanstack/react-query";
import { apiCall } from "@/lib/api";
import { API_PATHS } from "@/lib/constants";
import type { DnsCheckHistoryItem } from "@/lib/types";

export function useHealthHistory(domain: string | null) {
  return useQuery({
    queryKey: ["health-history", domain],
    queryFn: () =>
      apiCall<DnsCheckHistoryItem[]>(API_PATHS.domainHistory(domain!)),
    enabled: !!domain,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: true,
  });
}
