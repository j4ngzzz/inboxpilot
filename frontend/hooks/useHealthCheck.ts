"use client";

import { useQuery } from "@tanstack/react-query";
import { apiCall } from "@/lib/api";
import { API_PATHS } from "@/lib/constants";
import type { DnsCheckResponse } from "@/lib/types";

export function useHealthCheck(domain: string | null) {
  return useQuery({
    queryKey: ["health", domain],
    queryFn: () =>
      apiCall<DnsCheckResponse>(API_PATHS.domainHealth(domain!)),
    enabled: !!domain,
    staleTime: 5 * 60 * 1000,
    refetchOnWindowFocus: true,
  });
}
