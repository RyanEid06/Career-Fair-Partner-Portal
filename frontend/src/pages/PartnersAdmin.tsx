import { useState, type FormEvent } from 'react';
import { api } from '../api';
import { Confirm, Empty, fmtDate, Icon } from '../components/Common';
import { LoadState, Messages } from '../components/Resource';
import { useMutation, useResource } from '../resources';
import type { Company, Invitation, Session } from '../types';

function CompanyEditor({ company, busy, save }: { company?: Company; busy: boolean; save: (fields: object) => Promise<boolean> }) {
  const submit = async (e: FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = e.currentTarget;
    const data = new FormData(form);
    if (await save({ name: String(data.get('name')).trim(), contact: String(data.get('contact') ?? '').trim() }) && !company) form.reset();
  };
  return <form className="fields" onSubmit={submit}>
    <label>Company name<input name="name" required maxLength={140} defaultValue={company?.name}/></label>
    <label>Company contact email <span className="optional">Optional</span><input name="contact" type="email" maxLength={254} defaultValue={company?.contact}/></label>
    <button className={company ? 'btn secondary' : 'btn primary'} disabled={busy}>{company ? 'Save company' : 'Create company'}</button>
  </form>;
}

export function PartnersAdmin({ mode }: { mode: Session['mode'] }) {
  const companies = useResource<Company[]>('/companies/');
  const invites = useResource<Invitation[]>('/invitations/');
  const mutation = useMutation();
  const [tab, setTab] = useState<'invitations' | 'companies'>('invitations');
  const [chosen, setChosen] = useState<number | ''>('');
  const reload = () => { companies.reload(); invites.reload(); };
  const invite = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    if (await mutation.run(() => api('/invitations/', 'POST', { company: chosen, email: String(data.get('email')).trim() }), 'Invitation sent.', reload)) form.reset();
  };
  return <>
    <div className="page-title"><div><p className="eyebrow">CAREER OFFICE</p><h1>Partners &amp; access</h1><p className="muted">Manage invited companies, approved email addresses and partner access.</p></div></div>
    <div className="segmented page-tabs" aria-label="Partner management">
      <button type="button" aria-pressed={tab === 'invitations'} onClick={() => { setTab('invitations'); mutation.clear(); }}>Invitations</button>
      <button type="button" aria-pressed={tab === 'companies'} onClick={() => { setTab('companies'); mutation.clear(); }}>Companies</button>
    </div>
    <Messages error={mutation.error} success={mutation.success}/>
    <LoadState pending={companies.pending || invites.pending} error={companies.error ?? invites.error} reload={reload}>
      {tab === 'invitations' ? <>
        <div className="card form-card"><div className="section-heading"><h2>Invite a partner</h2><Icon name="mail"/></div>
          <form className="fields" onSubmit={invite}><div className="form-grid"><label>Company<select value={chosen} required onChange={(e) => setChosen(Number(e.target.value))}>
            <option value="" disabled>Select a company</option>{companies.data?.filter((c) => c.active).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select></label><label>Approved email<input name="email" type="email" placeholder="partner@company.example" maxLength={254} required/></label></div>
          <div className="actions"><button className="btn primary" disabled={mutation.busy || !companies.data?.some((c) => c.active)}>Send invitation</button>
            {mode === 'demo' && <a className="btn secondary" href="/demo-mail/" target="_blank" rel="noopener noreferrer">Open local test mailbox</a>}</div></form>
        </div>
        <h2>Access list</h2>
        {invites.data?.length ? <div className="record-list">{invites.data.map((i) => <article className="card record" key={i.id}>
          <div><h3>{i.email}</h3><p className="muted">{companies.data?.find((c) => c.id === i.company)?.name ?? 'Company'} · {i.accepted_at ? `Verified ${fmtDate(i.accepted_at)}` : `Expires ${fmtDate(i.expires_at, true)}`}</p></div>
          <span className={`access-chip ${i.active ? 'enabled' : ''}`}>{i.active ? i.accepted_at ? 'Active' : 'Invited' : 'Revoked'}</span>
          {i.active ? <>
            {!i.accepted_at && <button className="btn secondary" disabled={mutation.busy} onClick={() => mutation.run(() => api(`/invitations/${i.id}/`, 'PATCH', { active: true }), 'Invitation sent again.', reload)}>Resend invitation</button>}
            <Confirm title="Revoke partner access?" content="This email will no longer be able to sign in or use the portal. Existing bookings remain on record." label="Revoke access" danger
              action={() => mutation.run(() => api(`/invitations/${i.id}/`, 'PATCH', { active: false }), 'Access revoked.', reload)}>Revoke access</Confirm></>
            : <Confirm title="Restore partner access?" content="The approved address will receive a new sign-in invitation." label="Restore access"
              action={() => mutation.run(() => api(`/invitations/${i.id}/`, 'PATCH', { active: true }), 'Access restored.', reload)}>Restore access</Confirm>}
        </article>)}</div> : <Empty icon="users" title="No invitations yet">Use the form above to invite the first company contact.</Empty>}
      </> : <>
        <div className="card form-card"><div className="section-heading"><h2>Add a company</h2><Icon name="users"/></div>
          <CompanyEditor busy={mutation.busy} save={(fields) => mutation.run(() => api('/companies/', 'POST', fields), 'Company added.', reload)}/></div>
        <h2>Companies</h2>
        {companies.data?.length ? <div className="record-list">{companies.data.map((c) => <article className="card editable-record" key={c.id}>
          <div className="booking-head"><h3>{c.name}</h3><span className={`access-chip ${c.active ? 'enabled' : ''}`}>{c.active ? 'Active' : 'Inactive'}</span></div>
          <CompanyEditor key={`${c.id}:${c.name}:${c.contact}`} company={c} busy={mutation.busy} save={(fields) => mutation.run(() => api(`/companies/${c.id}/`, 'PATCH', fields), 'Company updated.', reload)}/>
          <Confirm title={c.active ? 'Deactivate this company?' : 'Reactivate this company?'}
            content={c.active ? 'Company partners will no longer have access. Booking history stays on record.' : 'Previously authorized company partners can use the portal again.'}
            label={c.active ? 'Deactivate company' : 'Reactivate company'} danger={c.active}
            action={() => mutation.run(() => api(`/companies/${c.id}/`, 'PATCH', { active: !c.active }), c.active ? 'Company deactivated.' : 'Company reactivated.', reload)}>
            {c.active ? 'Deactivate company' : 'Reactivate company'}
          </Confirm>
        </article>)}</div> : <Empty title="No companies yet"/>}
      </>}
    </LoadState>
  </>;
}
