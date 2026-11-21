import { apiFetch } from '@/services/api';

export interface ApiRequestConfig {
  params?: Record<string, string | number | boolean | undefined | null>;
  headers?: Record<string, string>;
  responseType?: 'json' | 'blob' | 'text';
  signal?: AbortSignal;
}

function buildUrl(path: string, params?: ApiRequestConfig['params']): string {
  if (!params) return path;
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== null && v !== '') {
      sp.append(k, String(v));
    }
  }
  const qs = sp.toString();
  return qs ? `${path}${path.includes('?') ? '&' : '?'}${qs}` : path;
}

async function request<T>(
  method: string,
  path: string,
  body?: unknown,
  config?: ApiRequestConfig
): Promise<{ data: T }> {
  const url = buildUrl(path, config?.params);
  const headers: Record<string, string> = { ...(config?.headers || {}) };
  let payload: BodyInit | undefined;
  if (body instanceof FormData) {
    payload = body;
  } else if (body !== undefined) {
    headers['Content-Type'] = headers['Content-Type'] || 'application/json';
    payload = JSON.stringify(body);
  }
  const res = await apiFetch(url, { method, headers, body: payload, signal: config?.signal });
  if (!res.ok) {
    const errText = await res.text().catch(() => '');
    throw new Error(errText || `Request failed with status ${res.status}`);
  }
  if (config?.responseType === 'blob') {
    return { data: (await res.blob()) as unknown as T };
  }
  if (config?.responseType === 'text') {
    return { data: (await res.text()) as unknown as T };
  }
  const text = await res.text();
  return { data: (text ? JSON.parse(text) : {}) as T };
}

export const api = {
  get: <T = any>(path: string, config?: ApiRequestConfig) => request<T>('GET', path, undefined, config),
  post: <T = any>(path: string, body?: unknown, config?: ApiRequestConfig) => request<T>('POST', path, body, config),
  put: <T = any>(path: string, body?: unknown, config?: ApiRequestConfig) => request<T>('PUT', path, body, config),
  patch: <T = any>(path: string, body?: unknown, config?: ApiRequestConfig) => request<T>('PATCH', path, body, config),
  delete: <T = any>(path: string, config?: ApiRequestConfig) => request<T>('DELETE', path, undefined, config),
};

export default api;
