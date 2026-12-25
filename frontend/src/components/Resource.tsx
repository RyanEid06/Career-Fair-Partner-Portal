import type { ReactNode } from 'react';
import { Notice } from './Common';

export function LoadState({ pending, error, reload, children }: { pending?: boolean; error?: string; reload?: () => void; children: ReactNode }) {
  if (pending) return <div className="loading" role="status"><span className="spinner"/> Loading…</div>;
  if (error) return <Notice kind="error">{error} {reload && <button className="btn secondary small" onClick={reload}>Try again</button>}</Notice>;
  return children;
}
export function Messages({ error, success }: { error?: string; success?: string }) {
  return <>{error && <Notice kind="error">{error}</Notice>}{success && <Notice kind="success">{success}</Notice>}</>;
}
