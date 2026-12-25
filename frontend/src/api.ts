import type { Session } from './types';

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) { super(message); this.name = 'ApiError'; this.status = status; }
}
let csrfToken = '';
const toMessage = (data: unknown): string => {
  if (typeof data === 'string') return data;
  if (Array.isArray(data)) return data.map(toMessage).join(' ');
  if (data && typeof data === 'object') {
    if ('detail' in data && typeof data.detail === 'string') return data.detail;
    return Object.entries(data).map(([field, error]) => field === 'non_field_errors' ? toMessage(error) : `${field.replaceAll('_', ' ')}: ${toMessage(error)}`).join(' ');
  }
  return '';
};
export async function api<T>(path: string, method = 'GET', data?: object, signal?: AbortSignal): Promise<T> {
  const headers = new Headers({ Accept: 'application/json' });
  const write = !['GET', 'HEAD'].includes(method);
  if (write) headers.set('X-CSRFToken', csrfToken);
  if (data && !(data instanceof FormData)) headers.set('Content-Type', 'application/json');
  const response = await fetch(`/api${path}`, {
    method, credentials: 'same-origin', headers, signal,
    body: data instanceof FormData ? data : data === undefined ? undefined : JSON.stringify(data),
  });
  if (response.status === 204) return undefined as T;
  const json = response.headers.get('content-type')?.includes('application/json') ? await response.json() : null;
  if (!response.ok) throw new ApiError(toMessage(json) || `The request failed (HTTP ${response.status}).`, response.status);
  if (json === null) throw new ApiError('The portal server returned an unexpected response.', response.status);
  return json as T;
}
export async function readSession(signal?: AbortSignal) {
  const session = await api<Session>('/auth/session/', 'GET', undefined, signal);
  csrfToken = session.csrfToken;
  return session;
}
export const errorText = (error: unknown) => error instanceof Error ? error.message : 'Something went wrong. Please try again.';
