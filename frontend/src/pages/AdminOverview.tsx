import { useState, type FormEvent } from 'react';
import { Empty, fmtDate, Icon, type IconName } from '../components/Common';
import { LoadState } from '../components/Resource';
import { useResource } from '../resources';
import type { Audit, Dashboard, Fair } from '../types';

const metrics: { key: keyof Dashboard; name: string; icon: IconName; description: string }[] = [
  { key: 'booths', name: 'Total booths', icon: 'map', description: 'On the floor plan' },
  { key: 'available', name: 'Available booths', icon: 'grid', description: 'Without a request or booking' },
  { key: 'pending', name: 'Pending requests', icon: 'file', description: 'Waiting for a decision' },
  { key: 'confirmed', name: 'Confirmed bookings', icon: 'shield', description: 'Reserved for partners' },
];
export function AdminOverview({ fair }: { fair: Fair | undefined }) {
  const dashboard = useResource<Dashboard>(fair ? `/dashboard/?fair=${fair.id}` : '/dashboard/');
  return <>
    <div className="page-title"><div><p className="eyebrow">CAREER OFFICE</p><h1>Admin overview</h1><p className="muted">Monitor fair readiness, booking activity and partner access.</p></div></div>
    {fair && <section className="fair-banner"><div className="fair-banner-icon"><Icon name="fair" size={28}/></div>
      <div className="fair-summary"><span className="eyebrow">{fair.published ? 'PUBLISHED FAIR' : 'DRAFT FAIR'}</span><h2>{fair.name}</h2>
        <div className="fair-meta">{fair.date && <span><Icon name="calendar" size={15}/>{fmtDate(fair.date)}</span>}<span><Icon name="pin" size={15}/>{fair.location}</span></div></div>
      <a className="btn banner-btn" href="#map-editor">Manage floor plan <Icon name="arrow"/></a></section>}
    <LoadState {...dashboard}>
      {dashboard.data && <div className="metric-grid">{metrics.map((m) => <section className="card metric" key={m.key}>
        <span className="metric-icon"><Icon name={m.icon}/></span><p className="metric-number">{dashboard.data?.[m.key]}</p><h2>{m.name}</h2><p className="muted">{m.description}</p>
      </section>)}</div>}
    </LoadState>
    <h2 className="dashboard-subtitle">Manage this fair</h2>
    <div className="quick-grid">
      {([['bookings', 'file', 'Review requests', 'Approve, decline or reserve booths.'], ['partners', 'users', 'Manage partners', 'Invite companies and control access.'], ['audit', 'shield', 'View audit trail', 'See decisions and access changes.']] as const).map(([route, icon, label, description]) =>
        <a key={route} className="card quick-link" href={`#${route}`}><span className="metric-icon"><Icon name={icon}/></span><span><strong>{label}</strong><small>{description}</small></span><Icon name="arrow"/></a>)}
    </div>
  </>;
}

export function AuditPage() {
  const [filters, setFilters] = useState({ q: '', action: '' });
  const query = new URLSearchParams(filters).toString();
  const entries = useResource<Audit[]>(`/audit/?${query}`);
  const search = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setFilters({ q: String(data.get('q') ?? '').trim(), action: String(data.get('action') ?? '').trim() });
  };
  return <>
    <div className="page-title"><div><p className="eyebrow">CAREER OFFICE</p><h1>Audit trail</h1><p className="muted">Review security and business events, including booking decisions.</p></div></div>
    <form className="card audit-search" onSubmit={search}><label>Search audit records<input type="search" name="q" maxLength={100} placeholder="Search actor, resource or action"/></label>
      <label>Action filter<input name="action" maxLength={40} placeholder="Filter by action name"/></label>
      <div className="actions"><button className="btn primary">Search</button><button type="reset" className="btn secondary" onClick={() => setFilters({ q: '', action: '' })}>Clear</button></div></form>
    <LoadState {...entries}>{entries.data?.length ? <div className="record-list">{entries.data.map((e) => <article className="card audit-record" key={e.id}>
      <div className="booking-head"><h3>{e.action}</h3><span className="access-chip">{e.outcome}</span></div>
      <p><strong>Actor:</strong> {e.actor ?? 'System'} · <strong>Resource:</strong> {e.resource}</p>
      <p className="meta">{fmtDate(e.created_at, true)}</p>
      {e.details && Object.keys(e.details).length > 0 && <details><summary>Event details</summary><pre>{JSON.stringify(e.details, null, 2)}</pre></details>}
    </article>)}</div> : <Empty icon="shield" title="No matching audit events">Try clearing the filters.</Empty>}</LoadState>
  </>;
}
