import { useState, type FormEvent } from 'react';
import { api } from '../api';
import { BookingList } from '../components/BookingList';
import { Empty, fmtDate, Icon, Notice, StatusBadge } from '../components/Common';
import { FloorMap } from '../components/FloorMap';
import { LoadState, Messages } from '../components/Resource';
import { useMutation, useResource } from '../resources';
import { statusLabel, type Booking, type Booth, type Fair } from '../types';

export function FairPicker({ fairs, fairId, choose }: { fairs: Fair[]; fairId: number | null; choose: (id: number) => void }) {
  if (fairs.length < 2) return null;
  return <label className="fair-picker">Career fair<select value={fairId ?? ''} onChange={(e) => choose(Number(e.target.value))}>
    {fairs.map((f) => <option value={f.id} key={f.id}>{f.name}</option>)}
  </select></label>;
}

function BoothDetail({ booth, own, onSubmit, busy }: { booth: Booth; own: Booking | undefined; onSubmit: (note: string) => Promise<boolean>; busy: boolean }) {
  const [note, setNote] = useState('');
  const [photo, selectPhoto] = useState(0);
  const image = booth.photos[photo] ?? booth.photos[0];
  const submit = async (event: FormEvent) => { event.preventDefault(); if (await onSubmit(note.trim())) setNote(''); };
  return <aside className="card booth-detail" aria-label="Selected booth details">
    <div className="booking-head"><span className="eyebrow">BOOTH {booth.code}</span><StatusBadge status={booth.status}/></div>
    <h2>{booth.name}</h2>
    {booth.description && <p className="muted">{booth.description}</p>}
    {image && <><img className="booth-photo" src={image.url} alt={image.alt}/>{booth.photos.length > 1 &&
      <div className="actions photo-controls">{booth.photos.map((p, i) => <button key={p.id} type="button" className="btn secondary small" aria-pressed={i === photo} onClick={() => selectPhoto(i)}>Photo {i + 1}</button>)}</div>}</>}
    {own && own.status !== 'declined' ? <Notice>Your request is <strong>{statusLabel[own.status].toLowerCase()}</strong>. See <a href="#requests">My requests</a> for its status.</Notice> :
      booth.status === 'booked' ? <Notice>This booth is already booked. Choose another booth on the map.</Notice> :
      <form className="fields" onSubmit={submit}>
        {booth.status === 'pending' && <Notice>Other partners have requested this booth. You can still request it until a booking is confirmed.</Notice>}
        <label>Note to Career Office <span className="optional">Optional</span><textarea value={note} maxLength={1200} rows={3} onChange={(e) => setNote(e.target.value)} placeholder="Any accessibility or equipment needs?"/></label>
        <button className="btn primary full" disabled={busy}>{busy ? 'Sending…' : 'Request booth'}<Icon name="arrow"/></button>
      </form>}
  </aside>;
}

export function PartnerPlan({ fairs, fair, chooseFair, bookings }: {
  fairs: Fair[]; fair: Fair | undefined; chooseFair: (id: number) => void;
  bookings: ReturnType<typeof useResource<Booking[]>>;
}) {
  const booths = useResource<Booth[]>(fair ? `/fairs/${fair.id}/booths/` : null);
  const [selected, setSelected] = useState<number | null>(null);
  const mutation = useMutation();
  const booth = booths.data?.find((b) => b.id === selected);
  return <>
    <div className="page-title"><div><p className="eyebrow">PARTNER WORKSPACE</p><h1>Explore the floor plan</h1><p className="muted">Find the right spot for your team and send a booth request.</p></div>
      <FairPicker fairs={fairs} fairId={fair?.id ?? null} choose={chooseFair}/></div>
    {!fair ? <Empty icon="map" title="No fairs are open yet">Your Career Office will publish the floor plan here.</Empty> : <>
      <section className="fair-banner"><div className="fair-banner-icon"><Icon name="fair" size={28}/></div>
        <div className="fair-summary"><div className="eyebrow">CAREER FAIR</div><h2>{fair.name}</h2><div className="fair-meta">{fair.date && <span><Icon name="calendar" size={15}/>{fmtDate(fair.date)}</span>}<span><Icon name="pin" size={15}/>{fair.location}</span></div></div>
      </section>
      <Messages error={mutation.error} success={mutation.success}/>
      <LoadState {...booths}>
        {booths.data && <div className="map-layout">
          <div><FloorMap key={fair.id} fair={fair} booths={booths.data} selectedId={selected} onSelect={(id) => { mutation.clear(); setSelected(id); }}/>
            {booths.data.length > 0 && <label className="booth-picker">Jump to a booth<select value={booth?.id ?? ''} onChange={(e) => { mutation.clear(); setSelected(Number(e.target.value)); }}>
              <option value="" disabled>Select a booth</option>{booths.data.map((b) => <option key={b.id} value={b.id}>{b.code} · {b.name} · {statusLabel[b.status]}</option>)}
            </select></label>}
          </div>
          {booth ? <BoothDetail key={booth.id} booth={booth}
            own={bookings.data?.find((b) => b.booth === booth.id && b.status !== 'declined')} busy={mutation.busy || bookings.pending}
            onSubmit={(note) => mutation.run(() => api('/bookings/', 'POST', { booth: booth.id, note }), 'Request sent. Track the decision in My requests.', () => { booths.reload(); bookings.reload(); })}/>
            : <aside className="card step-card"><Empty icon="map" title="Select a booth">Choose a booth on the map to review its availability and details.</Empty><a className="btn secondary full" href="#requests">My requests <Icon name="arrow"/></a></aside>}
        </div>}
      </LoadState>
    </>}
  </>;
}

export function PartnerRequests({ fairs, bookings }: { fairs: Fair[]; bookings: ReturnType<typeof useResource<Booking[]>> }) {
  return <>
    <div className="page-title"><div><p className="eyebrow">PARTNER WORKSPACE</p><h1>My requests</h1><p className="muted">Track your own booth requests and Career Office decisions.</p></div><a href="#plan" className="btn secondary"><Icon name="map"/> Floor plan</a></div>
    <LoadState {...bookings}>{bookings.data && <BookingList bookings={bookings.data} fairs={fairs}/>}</LoadState>
  </>;
}
