import { useCallback, useEffect, useState } from 'react';
import { api, errorText } from './api';

type Result<T> = { key: string; path: string; data?: T; error?: string };
export function useResource<T>(path: string | null) {
  const [revision, setRevision] = useState(0);
  const [result, setResult] = useState<Result<T>>();
  const key = `${path ?? ''}:${revision}`;
  useEffect(() => {
    if (!path) return;
    const request = new AbortController();
    api<T>(path, 'GET', undefined, request.signal).then((data) => {
      if (!request.signal.aborted) setResult({ key, path, data });
    }).catch((error) => {
      if (!request.signal.aborted) setResult({ key, path, error: errorText(error) });
    });
    return () => request.abort();
  }, [key, path]);
  const reload = useCallback(() => setRevision((v) => v + 1), []);
  const data = result?.path === path ? result.data : undefined;
  return { data, error: result?.key === key ? result.error : undefined, pending: path !== null && result?.key !== key && data === undefined, reload };
}
export function useMutation() {
  const [busy, setBusy] = useState(false);
  const [success, setSuccess] = useState('');
  const [error, setError] = useState('');
  const clear = () => { setError(''); setSuccess(''); };
  const run = async (work: () => Promise<unknown>, message: string, next?: () => void) => {
    setBusy(true); clear();
    try {
      await work();
      next?.();
      setSuccess(message);
      return true;
    } catch (error) {
      setError(errorText(error));
      return false;
    } finally { setBusy(false); }
  };
  return { busy, success, error, clear, run };
}
