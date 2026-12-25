import { useState, type FormEvent } from 'react';
import { api } from '../api';
import { BookingList } from '../components/BookingList';
import { Confirm, Icon } from '../components/Common';
import { LoadState, Messages } from '../components/Resource';
import { useMutation, useResource } from '../resources';
import type { Booking, Booth, Company, Fair } from '../types';

function Review({ booking, onDecision, disabled }: { booking: Booking; onDecision: (decision: 'approve' | 'decline', note: string) => Promise<boolean>; disabled: boolean }) {
  const [note, setNote] = useState('');
  if (booking.status !== 'pending') return null;
  return <div className="review-box">
    <label>Decision note <span className="optional">Optional</span><textarea value={note} maxLength={1200} rows={2} onChange={(e) => setNote(e.target.value)} disabled={disabled}/></label>
    <div className="actions">
      <Confirm title="Approve this request?" content="The booth will be booked, and competing pending requests will be declined." label="Approve booking" action={() => onDecision('approve', note.trim())}>Approve</Confirm>
      <Confirm title="Decline this request?" content="The partner will see this decision and your note in their requests." label="Decline request" danger action={() => onDecision('decline', note.trim())}>Decline</Confirm>
    </div>
  </div>;
}

export function BookingAdmin({ fairs, fair }: { fairs: Fair[]; fair: Fair | undefined }) {
  const bookings = useResource<Booking[]>('/bookings/');
  const boothList = useResource<Booth[]>(fair ? `/fairs/${fair.id}/booths/` : null);
  const companies = useResource<Company[]>('/companies/');
  const [filter, setFilter] = useState('all');
  const mutation = useMutation();
  const [reserve, setReserve] = useState<number | null>(null);
  const [company, setCompany] = useState<number | null>(null);
  const [note, setNote] = useState('');
  const [reviewingDirect, setReviewingDirect] = useState(false);
  const eligible = boothList.data?.filter((b) => b.status !== 'booked') ?? [];
  const target = eligible.find((b) => b.id === reserve);
  const partner = companies.data?.find((c) => c.id === company);
  const changeDirect = (event: FormEvent) => { event.preventDefault(); setReviewingDirect(Boolean(target && partner)); };
  const refresh = () => { bookings.reload(); boothList.reload(); };
  return <>
    <div className="page-title"><div><p className="eyebrow">CAREER OFFICE</p><h1>Booking requests</h1><p className="muted">Review requests and reserve booths for partners.</p></div></div>
    <Messages error={mutation.error} success={mutation.success}/>
    <section className="card form-card">
      <div className="section-heading"><div><p className="eyebrow">ADMINISTRATOR ACTION</p><h2>Reserve directly</h2></div><Icon name="calendar"/></div>
      <LoadState pending={boothList.pending || companies.pending} error={boothList.error ?? companies.error} reload={() => { boothList.reload(); companies.reload(); }}>
        <form className="fields" onSubmit={changeDirect}>
          <div className="form-grid"><label>Booth<select required value={reserve ?? ''} onChange={(e) => { setReserve(Number(e.target.value)); setReviewingDirect(false); }}><option value="" disabled>Select an unbooked booth</option>{eligible.map((b) => <option key={b.id} value={b.id}>{b.code} · {b.name}</option>)}</select></label>
          <label>Company<select required value={company ?? ''} onChange={(e) => { setCompany(Number(e.target.value)); setReviewingDirect(false); }}><option value="" disabled>Select an active company</option>{companies.data?.filter((c) => c.active).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></label></div>
          <label>Reservation note <span className="optional">Optional</span><input value={note} maxLength={1200} onChange={(e) => { setNote(e.target.value); setReviewingDirect(false); }}/></label>
          <div className="actions"><button className="btn secondary" disabled={!eligible.length || !companies.data?.some((c) => c.active)}>Review reservation</button>
            {reviewingDirect && target && partner && <Confirm title="Confirm direct reservation?" content={`Reserve ${target.code} for ${partner.name}? Competing pending requests will be declined.`} label="Confirm reservation"
              action={() => mutation.run(() => api('/bookings/reserve/', 'POST', { booth: reserve, company, note: note.trim() }), 'Reservation confirmed.', () => { setReviewingDirect(false); setReserve(null); setNote(''); refresh(); })}>Reserve {target.code}</Confirm>}</div>
        </form>
      </LoadState>
    </section>
    <div className="section-heading"><h2>{fair ? `Requests · ${fair.name}` : 'All requests'}</h2><label className="filter">Status<select value={filter} onChange={(e) => setFilter(e.target.value)}><option value="all">All statuses</option><option value="pending">Pending</option><option value="confirmed">Confirmed</option><option value="declined">Declined</option></select></label></div>
    <LoadState {...bookings}>
      {bookings.data && <BookingList admin bookings={bookings.data.filter((b) => (!fair || b.fair === fair.id) && (filter === 'all' || b.status === filter))} fairs={fairs}
        renderActions={(b) => <Review booking={b} disabled={mutation.busy} onDecision={(decision, note) =>
          mutation.run(() => api(`/bookings/${b.id}/decision/`, 'POST', { decision, note }), decision === 'approve' ? 'Booking approved.' : 'Request declined.', refresh)}/>} />}
    </LoadState>
  </>;
}
