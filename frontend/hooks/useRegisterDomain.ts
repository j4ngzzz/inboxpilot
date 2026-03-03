"use client";

import { useMutation } from "@tanstack/react-query";
import { apiCall, ApiError } from "@/lib/api";
import { useAppStore } from "@/lib/store";
import { API_PATHS } from "@/lib/constants";
import type { DomainResponse } from "@/lib/types";

export function useRegisterDomain() {
  const { userId, addDomain } = useAppStore();

  return useMutation({
    mutationFn: async (domain: string): Promise<DomainResponse> => {
      return apiCall<DomainResponse>(API_PATHS.domains, {
        method: "POST",
        body: JSON.stringify({ domain, user_id: userId }),
      });
    },
    onSuccess: (data) => {
      addDomain({
        domain: data.domain,
        domainId: data.id,
        addedAt: data.created_at,
        lastScore: null,
      });
    },
    onError: (err) => {
      // 409 = domain already registered — not a real error in this context
      if (err instanceof ApiError && err.status === 409) return;
    },
  });
}
