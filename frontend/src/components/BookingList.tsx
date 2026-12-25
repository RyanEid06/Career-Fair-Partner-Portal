import type { ReactNode } from 'react';
import type { Booking, Fair } from '../types';
import { Empty, fmtDate, StatusBadge } from './Common';

export function BookingList({ bookings, fairs, admin = false, renderActions, empty }: {
  bookings: Booking[]; fairs: Fair[]; admin?: boolean; renderActions?: (booking: Booking) => ReactNode; empty?: ReactNode;
}) {
  if (bookings.length === 0) return <Empty title={admin ? 'No requests match this view' : 'No booth requests yet'}>{empty ?? (admin ? 'New requests will appear here.' : <a className="btn secondary" href="#plan">Find a booth</a>)}</Empty>;
  return <div className="booking-list">{bookings.map((b) => <article className="card booking-card" key={b.id}>
    <div className="booking-head"><div><p className="eyebrow">{fairs.find((f) => f.id === b.fair)?.name ?? 'Career fair'}</p>
      <h3>{b.booth_code}{admin && ` · ${b.company_name}`}</h3></div><StatusBadge status={b.status}/></div>
    {b.note && <p><strong>{admin ? 'Partner note' : 'Your note'}:</strong> {b.note}</p>}
    {b.decision_note && <p><strong>Career Office decision:</strong> {b.decision_note}</p>}
    <p className="meta">Requested {fmtDate(b.created_at, true)}{b.decided_at && ` · Reviewed ${fmtDate(b.decided_at, true)}`}</p>
    {renderActions?.(b)}
  </article>)}</div>;
}
