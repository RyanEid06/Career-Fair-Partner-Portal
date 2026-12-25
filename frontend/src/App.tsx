import { useCallback, useEffect, useRef, useState } from 'react';
import { api, errorText, readSession } from './api';
import { Brand, Icon, Notice, type IconName } from './components/Common';
import { LoadState } from './components/Resource';
import { AdminOverview, AuditPage } from './pages/AdminOverview';
import { AuthFrame, Login, Verify } from './pages/Auth';
import { BookingAdmin } from './pages/BookingsAdmin';
import { FairsAdmin } from './pages/FairsAdmin';
import { FairPicker, PartnerPlan, PartnerRequests } from './pages/Partner';
import { PartnersAdmin } from './pages/PartnersAdmin';
import { confirmLeavingDraft } from './navigation';
import { useResource } from './resources';
import type { Booking, Fair, Session } from './types';

type Item = { id: string; title: string; icon: IconName };
const adminNav: Item[] = [
  { id: 'overview', title: 'Overview', icon: 'grid' }, { id: 'map-editor', title: 'Map editor', icon: 'map' },
  { id: 'bookings', title: 'Bookings', icon: 'file' }, { id: 'partners', title: 'Partners & access', icon: 'users' },
  { id: 'audit', title: 'Audit trail', icon: 'shield' },
];
const partnerNav: Item[] = [{ id: 'plan', title: 'Floor plan', icon: 'map' }, { id: 'requests', title: 'My requests', icon: 'file' }];
const hash = () => location.hash.slice(1);

function Workspace({ session, signOut, logoutError, signingOut }: { session: Session & { user: NonNullable<Session['user']> }; signOut: () => void; logoutError: string; signingOut: boolean }) {
  const admin = session.user.role === 'admin';
  const nav = admin ? adminNav : partnerNav;
  const [locationHash, setLocationHash] = useState(hash);
  const lastHash = useRef(locationHash);
  const current = nav.find((i) => i.id === locationHash) ?? nav[0];
  const [fairId, setFairId] = useState<number | null>(null);
  const fairs = useResource<Fair[]>('/fairs/');
  const bookings = useResource<Booking[]>(admin ? null : '/bookings/');
  const fair = fairs.data?.find((f) => f.id === fairId) ?? fairs.data?.[0];
  const page = useRef<HTMLElement>(null);
  useEffect(() => {
    const onHash = () => {
      const next = hash();
      if (next === lastHash.current) return;
      if (!confirmLeavingDraft()) { history.replaceState(null, '', lastHash.current ? `#${lastHash.current}` : location.pathname); return; }
      lastHash.current = next;
      setLocationHash(next);
      scrollTo({ top: 0 });
      page.current?.focus({ preventScroll: true });
    };
    window.addEventListener('hashchange', onHash);
    return () => window.removeEventListener('hashchange', onHash);
  }, []);
  return <>
    <a className="skip" href="#main-content" onClick={(event) => { event.preventDefault(); page.current?.focus(); }}>Skip to content</a>
    <div className="workspace">
      <aside className="sidebar">
        <Brand />
        <nav aria-label={admin ? 'Administrator navigation' : 'Partner navigation'}>
          <span className="nav-overline">{admin ? 'CAREER OFFICE' : 'PARTNER WORKSPACE'}</span>
          {nav.map((item) => <a aria-current={current.id === item.id ? 'page' : undefined} href={`#${item.id}`} key={item.id}><Icon name={item.icon}/><span>{item.title}</span></a>)}
        </nav>
      </aside>
      <div className="workspace-body">
        <header className="workspace-top">
          <div className="top-route"><span className="muted">Partner Portal</span><span aria-hidden="true">/</span><strong>{current.title}</strong></div>
          <div className="identity"><span className="avatar" aria-hidden="true">{(session.user.name || session.user.email).slice(0, 1).toUpperCase()}</span><div className="identity-name"><strong>{session.user.name || session.user.email}</strong><small>{admin ? 'Career Office administrator' : 'Company partner'}</small></div>
            <button type="button" className="btn secondary small" onClick={() => { if (confirmLeavingDraft()) signOut(); }} disabled={signingOut} aria-label="Sign out"><Icon name="exit" size={16}/><span>{signingOut ? 'Signing out…' : 'Sign out'}</span></button></div>
        </header>
        <main className="workspace-main" id="main-content" ref={page} tabIndex={-1}>
          {logoutError && <Notice kind="error">{logoutError}</Notice>}
          <LoadState {...fairs}>
            {admin && ['overview','map-editor','bookings'].includes(current.id) && (fairs.data?.length ?? 0) > 1 && <div className="fair-filter"><FairPicker fairs={fairs.data ?? []} fairId={fair?.id ?? null} choose={(id) => { if (confirmLeavingDraft()) setFairId(id); }}/></div>}
            {!admin && current.id === 'plan' && <PartnerPlan key={fair?.id} fairs={fairs.data ?? []} fair={fair} chooseFair={setFairId} bookings={bookings}/>}
            {!admin && current.id === 'requests' && <PartnerRequests fairs={fairs.data ?? []} bookings={bookings}/>}
            {admin && current.id === 'overview' && <AdminOverview fair={fair}/>}
            {admin && current.id === 'map-editor' && <FairsAdmin fair={fair} onFairChanged={(id) => { setFairId(id); fairs.reload(); }}/>}
            {admin && current.id === 'bookings' && <BookingAdmin key={fair?.id} fairs={fairs.data ?? []} fair={fair}/>}
            {admin && current.id === 'partners' && <PartnersAdmin mode={session.mode}/>}
            {admin && current.id === 'audit' && <AuditPage/>}
          </LoadState>
        </main>
      </div>
    </div>
  </>;
}
export function App() {
  const [session, setSession] = useState<Session>();
  const [error, setError] = useState('');
  const [outError, setOutError] = useState('');
  const [signingOut, setSigningOut] = useState(false);
  const [initialVerify] = useState(() => ({ active: location.pathname === '/verify' || location.pathname === '/verify/', token: new URLSearchParams(location.hash.slice(1)).get('token') ?? new URLSearchParams(location.search).get('token') ?? '' }));
  const [verified, setVerified] = useState(false);
  useEffect(() => {
    if (initialVerify.active && (location.hash || location.search)) history.replaceState(null, '', '/verify');
  }, [initialVerify.active]);
  useEffect(() => {
    const controller = new AbortController();
    readSession(controller.signal).then(setSession).catch((e) => { if (!controller.signal.aborted) setError(errorText(e)); });
    return () => controller.abort();
  }, []);
  const refresh = useCallback(async () => setSession(await readSession()), []);
  const signOut = async () => {
    setSigningOut(true); setOutError('');
    try {
      await api('/auth/logout/', 'POST', {});
      history.replaceState(null, '', '/');
      await refresh();
    } catch (e) { setOutError(errorText(e)); } finally { setSigningOut(false); }
  };
  if (!session) return <AuthFrame>{error ? <Notice kind="error">{error} <button type="button" className="btn secondary" onClick={() => location.reload()}>Try again</button></Notice> : <div className="loading" role="status"><span className="spinner"/> Opening the portal…</div>}</AuthFrame>;
  if (initialVerify.active && !verified) return <Verify token={initialVerify.token} onAuthenticated={async () => { await refresh(); setVerified(true); }}/>;
  if (!session.user) return <Login mode={session.mode} onAuthenticated={refresh}/>;
  return <Workspace key={session.user.id} session={{ ...session, user: session.user }} signOut={() => { void signOut(); }} logoutError={outError} signingOut={signingOut}/>;
}
