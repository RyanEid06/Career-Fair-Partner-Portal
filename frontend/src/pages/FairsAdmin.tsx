import { useState, type FormEvent } from 'react';
import { api } from '../api';
import { Empty, Icon, Notice } from '../components/Common';
import { Messages } from '../components/Resource';
import { confirmLeavingDraft, useUnsavedDraft } from '../navigation';
import { useMutation } from '../resources';
import type { Fair, Zone } from '../types';
import { BoothEditor } from './BoothEditor';

type FairFields = Omit<Fair, 'id'>;
const blank = (): FairFields => ({ name: '', date: '', location: '', published: false, width: 960, height: 600, zones: [] });
const initial = (fair?: Fair): FairFields => fair ? { name: fair.name, date: fair.date, location: fair.location, published: fair.published, width: fair.width, height: fair.height, zones: fair.zones } : blank();

function FairForm({ fair, onChanged, onCancel }: { fair?: Fair; onChanged: (id: number) => void; onCancel: () => void }) {
  const mutation = useMutation();
  const [draft, setDraft] = useState(() => initial(fair));
  const dirty = JSON.stringify(draft) !== JSON.stringify(initial(fair));
  const outside = draft.zones.some((z) => z.x < 0 || z.y < 0 || z.w < 1 || z.h < 1 || z.x + z.w > draft.width || z.y + z.h > draft.height);
  const changeZone = (index: number, fields: Partial<Zone>) => setDraft((d) => ({ ...d, zones: d.zones.map((z, i) => i === index ? { ...z, ...fields } : z) }));
  useUnsavedDraft(dirty);
  const submit = (e: FormEvent) => {
    e.preventDefault();
    if (outside) return;
    let stored: Fair | undefined;
    void mutation.run(async () => {
      stored = await api<Fair>(fair ? `/fairs/${fair.id}/` : '/fairs/', fair ? 'PATCH' : 'POST', { ...draft, date: draft.date || null });
    }, fair ? 'Fair details saved.' : 'Fair created.', () => {
      if (stored) { setDraft(initial(stored)); onChanged(stored.id); }
    });
  };
  return <section className="card form-card">
    <div className="section-heading"><h2>{fair ? 'Edit fair & layout' : 'Create a career fair'}</h2><Icon name="edit"/></div>
    <Messages error={mutation.error} success={mutation.success}/>
    <form className="fields" onSubmit={submit}>
      <div className="form-grid"><label>Fair name<input required maxLength={160} value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })}/></label>
        <label>Date<input type="date" value={draft.date ?? ''} onChange={(e) => setDraft({ ...draft, date: e.target.value })}/></label></div>
      <label>Location<input required maxLength={180} value={draft.location} onChange={(e) => setDraft({ ...draft, location: e.target.value })}/></label>
      <label className="checkbox"><input type="checkbox" checked={draft.published} onChange={(e) => setDraft({ ...draft, published: e.target.checked })}/> Publish this fair to invited partners</label>
      <div className="form-grid"><label>Map width<input type="number" required min={200} max={4000} step={1} value={draft.width} onChange={(e) => setDraft({ ...draft, width: Number(e.target.value) })}/></label>
        <label>Map height<input type="number" required min={200} max={4000} step={1} value={draft.height} onChange={(e) => setDraft({ ...draft, height: Number(e.target.value) })}/></label></div>
      <details className="zone-details">
        <summary>Campus map zones ({draft.zones.length})</summary>
        <p className="muted">Edit labels and rectangles for buildings, walkways and common areas. Booths are managed on the visual editor.</p>
        {draft.zones.map((z, i) => <fieldset className="zone-editor" key={i}><legend>Zone {i + 1}</legend>
          <div className="form-grid"><label>Zone label<input required maxLength={65} value={z.label} onChange={(e) => changeZone(i, { label: e.target.value })}/></label>
            <label>Zone type<select value={z.kind} onChange={(e) => changeZone(i, { kind: e.target.value })}>
              {!['building', 'walkway', 'cafeteria', 'entrance', 'garden', 'landmark', 'green', 'path', 'fairground', 'no_booths', 'divider'].includes(z.kind) && <option>{z.kind}</option>}
              <option value="building">Building</option><option value="walkway">Walkway</option><option value="cafeteria">Cafeteria</option><option value="entrance">Entrance</option><option value="garden">Garden</option><option value="landmark">Landmark</option><option value="green">Green space</option><option value="path">Path</option><option value="fairground">Fair area</option><option value="no_booths">Keep clear / no booths</option><option value="divider">Unbookable crossing</option>
            </select></label></div>
          <div className="form-grid geometry-fields">
            {([['x','Zone X'], ['y','Zone Y'], ['w','Zone width'], ['h','Zone height']] as const).map(([field, label]) => <label key={field}>{label}<input type="number" min={field === 'x' || field === 'y' ? 0 : 1} step="1" required value={z[field]} onChange={(e) => changeZone(i, { [field]: Number(e.target.value) })}/></label>)}</div>
          <button className="btn secondary danger small" type="button" onClick={() => setDraft({ ...draft, zones: draft.zones.filter((_, index) => index !== i) })}>Remove zone {i + 1}</button></fieldset>)}
        <button className="btn secondary small" type="button" disabled={draft.zones.length >= 40} onClick={() => setDraft({ ...draft, zones: [...draft.zones, { label: '', kind: 'building', x: 10, y: 10, w: 100, h: 80 }] })}>Add zone</button>
      </details>
      {outside && <Notice kind="error">Every map zone must fit inside the floor-plan boundary.</Notice>}
      <div className="actions"><button className="btn primary" disabled={mutation.busy || outside || !dirty}>{fair ? 'Save fair' : 'Create fair'}</button>
        <button type="button" className="btn secondary" onClick={() => { if (!dirty || window.confirm('Discard unsaved fair changes?')) onCancel(); }}>Close</button>
        {dirty && <span className="unsaved">Unsaved changes</span>}</div>
    </form>
  </section>;
}
export function FairsAdmin({ fair, onFairChanged }: { fair: Fair | undefined; onFairChanged: (id: number) => void }) {
  const [form, setForm] = useState<'new' | 'edit' | null>(null);
  return <>
    <div className="page-title"><div><p className="eyebrow">CAREER OFFICE</p><h1>Map editor</h1><p className="muted">Edit the fair, manage booths and preview the partner experience.</p></div>
      <div className="actions">{fair && <button className="btn secondary" type="button" disabled={form !== null} onClick={() => { if (confirmLeavingDraft()) setForm('edit'); }}><Icon name="edit"/> Edit fair details</button>}
        <button className="btn secondary" type="button" disabled={form !== null} onClick={() => { if (confirmLeavingDraft()) setForm('new'); }}><Icon name="plus"/> New fair</button></div></div>
    {form && <FairForm key={form === 'edit' ? fair?.id : 'new'} fair={form === 'edit' ? fair : undefined} onChanged={(id) => { onFairChanged(id); setForm(null); }} onCancel={() => setForm(null)}/>}
    {!form && (fair ? <BoothEditor key={fair.id} fair={fair}/> : <Empty icon="map" title="No fairs yet">Create a fair to build its floor plan.</Empty>)}
  </>;
}
