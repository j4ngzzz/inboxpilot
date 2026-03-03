import type { APIResponse, APIResponseWithMeta, APIMeta } from "./types";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

// ─────────────────────────────────────────────────────────────────
// ERROR CLASS
// ─────────────────────────────────────────────────────────────────

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
    public readonly body?: unknown
  ) {
    super(message);
    this.name = "ApiError";
  }
}

// ─────────────────────────────────────────────────────────────────
// CORE FETCH WRAPPER
// ─────────────────────────────────────────────────────────────────

async function fetchJSON<T>(
  path: string,
  options: RequestInit = {}
): Promise<APIResponse<T>> {
  const url = `${BASE_URL}${path}`;
  const res = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    ...options,
  });

  let json: APIResponse<T>;
  try {
    json = (await res.json()) as APIResponse<T>;
  } catch {
    throw new ApiError(res.status, `Non-JSON response from ${path}`, null);
  }

  if (!res.ok) {
    throw new ApiError(res.status, json.error ?? `HTTP ${res.status}`, json);
  }

  return json;
}

// ─────────────────────────────────────────────────────────────────
// PUBLIC API HELPERS
// ─────────────────────────────────────────────────────────────────

/**
 * Standard call — unwraps envelope and returns data (or throws).
 */
export async function apiCall<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  const { data, error } = await fetchJSON<T>(path, options);
  if (error) throw new ApiError(400, error);
  if (data === null) throw new ApiError(404, "No data returned");
  return data;
}

/**
 * Call that also returns meta alongside data.
 * Used for POST /api/diagnostics/{domain} which returns websocket_url in meta.
 */
export async function apiCallWithMeta<T>(
  path: string,
  options: RequestInit = {}
): Promise<{ data: T; meta: APIMeta }> {
  const url = `${BASE_URL}${path}`;
  const res = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...options.headers,
    },
    ...options,
  });

  let json: APIResponseWithMeta<T>;
  try {
    json = (await res.json()) as APIResponseWithMeta<T>;
  } catch {
    throw new ApiError(res.status, `Non-JSON response from ${path}`, null);
  }

  if (!res.ok) {
    throw new ApiError(res.status, json.error ?? `HTTP ${res.status}`, json);
  }

  if (json.error) throw new ApiError(400, json.error);
  if (json.data === null) throw new ApiError(404, "No data returned");

  return { data: json.data, meta: json.meta ?? {} };
}

/**
 * Multipart file upload — do NOT set Content-Type header (browser sets boundary).
 */
export async function uploadFile<T>(
  path: string,
  file: File,
  params: Record<string, string> = {}
): Promise<T> {
  const url = new URL(`${BASE_URL}${path}`);
  Object.entries(params).forEach(([k, v]) => url.searchParams.set(k, v));

  const formData = new FormData();
  formData.append("file", file);

  const res = await fetch(url.toString(), {
    method: "POST",
    body: formData,
    // Do NOT set Content-Type — browser sets multipart boundary automatically
  });

  let json: APIResponse<T>;
  try {
    json = (await res.json()) as APIResponse<T>;
  } catch {
    throw new ApiError(res.status, `Non-JSON response from ${path}`, null);
  }

  if (!res.ok) {
    throw new ApiError(res.status, json.error ?? `HTTP ${res.status}`, json);
  }

  if (json.error) throw new ApiError(400, json.error);
  if (json.data === null) throw new ApiError(404, "No data returned");
  return json.data;
}
