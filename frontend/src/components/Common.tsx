import { useEffect, useRef, useState, type ReactNode } from 'react';
import usekLogo from '../assets/usek-logo-blue.svg';
import { statusLabel } from '../types';

const paths = {
  fair: 'M3 21h18M5 21V8l7-5 7 5v13M8 10h8M9 14h1m4 0h1m-6 4h1m4 0h1',
  map: 'm3 6 6-3 6 3 6-3v15l-6 3-6-3-6 3V6zm6-3v15m6-12v15',
  calendar: 'M5 21h14a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2H5a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2zm-2-11h18M8 3v4m8-4v4',
  arrow: 'M4 12h15m-6-6 6 6-6 6',
  grid: 'M3 3h7v7H3zm11 0h7v7h-7zM3 14h7v7H3zm11 0h7v7h-7z',
  mail: 'M3 5h18v14H3zm0 1 9 7 9-7',
  file: 'M6 3h8l4 4v14H6zm8 0v5h4M9 12h6m-6 4h6',
  edit: 'm4 20 4-1L20 7l-3-3L5 16l-1 4zm10-13 3 3',
  users: 'M15 21v-2a4 4 0 0 0-4-4H7a4 4 0 0 0-4 4v2m14-6a4 4 0 0 1 4 4v2M13 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0zm4-4a4 4 0 0 1 0 8',
  shield: 'm12 22 5-3a6 6 0 0 0 3-5V6l-8-3-8 3v8a6 6 0 0 0 3 5l5 3zM9 12l2 2 4-4',
  exit: 'M10 17l5-5-5-5m5 5H3m9-8h7a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-7',
  camera: 'M3 7h4l2-3h6l2 3h4v13H3zM12 10a3.5 3.5 0 1 0 0 7 3.5 3.5 0 0 0 0-7z',
  pin: 'M12 22s7-6 7-13a7 7 0 0 0-14 0c0 7 7 13 7 13zm0-10a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5z',
  info: 'M12 11v6m0-10v1m10 4a10 10 0 1 0-20 0 10 10 0 0 0 20 0z',
  plus: 'M12 5v14M5 12h14',
  close: 'm5 5 14 14M5 19 19 5',
} as const;
export type IconName = keyof typeof paths;
export function Icon({ name, size = 19 }: { name: IconName; size?: number }) {
  return <svg className="icon" viewBox="0 0 24 24" width={size} height={size} fill="none" stroke="currentColor" strokeWidth={1.65} strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name]}/></svg>;
}
export function Brand() {
  return <div className="brand">
    <img className="brand-logo" src={usekLogo} alt="USEK" />
    <div><strong>Career Office</strong><span>Career Fair Partner Portal</span></div>
  </div>;
}
export function StatusBadge({ status }: { status: keyof typeof statusLabel }) {
  return <span className={`status-badge ${status}`}><span className={`status-dot ${status}`}/>{statusLabel[status]}</span>;
}
export function Notice({ children, kind = 'info' }: { children: ReactNode; kind?: 'info' | 'error' | 'success' }) {
  return <div className={`notice ${kind}`} role={kind === 'error' ? 'alert' : 'status'}><Icon name={kind === 'success' ? 'shield' : 'info'} /> <div>{children}</div></div>;
}
export function Empty({ title, children, icon = 'file' }: { title: string; children?: ReactNode; icon?: IconName }) {
  return <div className="empty"><span className="empty-icon"><Icon name={icon} size={25}/></span><h3>{title}</h3>{children && <div>{children}</div>}</div>;
}
export function Confirm({ title, content, label, action, children, danger = false }: {
  title: string; content: string; label: string; action: () => Promise<boolean | void>; children: ReactNode; danger?: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const [busy, setBusy] = useState(false);
  useEffect(() => () => { if (ref.current?.open) ref.current.close(); }, []);
  return <>
    <button type="button" className={danger ? 'btn secondary danger' : 'btn secondary'} ref={trigger} onClick={() => ref.current?.showModal()}>{children}</button>
    <dialog ref={ref} aria-label={title} onClose={() => trigger.current?.focus()}>
      <h2>{title}</h2><p>{content}</p>
      <div className="actions"><button type="button" className="btn secondary" autoFocus disabled={busy} onClick={() => ref.current?.close()}>Cancel</button>
        <button type="button" className={danger ? 'btn destructive' : 'btn primary'} disabled={busy} onClick={async () => {
          setBusy(true);
          try { if (await action() !== false) ref.current?.close(); } finally { setBusy(false); }
        }}>{busy ? 'Working…' : label}</button></div>
    </dialog>
  </>;
}
export const fmtDate = (date: string | null, includeTime = false) => {
  if (!date) return '—';
  const dt = new Date(date.includes('T') ? date : `${date}T12:00:00`);
  if (Number.isNaN(dt.valueOf())) return date;
  return new Intl.DateTimeFormat('en', includeTime ? { dateStyle: 'medium', timeStyle: 'short' } : { dateStyle: 'long' }).format(dt);
};
