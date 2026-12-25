import { useState, type FormEvent } from 'react';
import { api } from '../api';
import { Confirm, Empty, Icon, Notice, StatusBadge } from '../components/Common';
import { FloorMap } from '../components/FloorMap';
import { LoadState, Messages } from '../components/Resource';
import { geometryIssue } from '../geometry';
import { useUnsavedDraft } from '../navigation';
import { useMutation, useResource } from '../resources';
import type { Booth, Fair, Geometry, Photo } from '../types';

type Draft = Geometry & { code: string; name: string; description: string };
const fromBooth = ({ x, y, w, h, code, name, description }: Booth): Draft => ({ x, y, w, h, code, name, description });
const newDraft = (fair: Fair, booths: Booth[]): Draft => {
  const w = Math.min(80, fair.width), h = Math.min(60, fair.height);
  for (let y = 10; y + h <= fair.height; y += 20) {
    for (let x = 10; x + w <= fair.width; x += 20) {
      const geometry = { x, y, w, h };
      if (!geometryIssue(geometry, fair, booths)) return { ...geometry, code: '', name: '', description: '' };
    }
  }
  return { x: 0, y: 0, w, h, code: '', name: '', description: '' };
};
function PhotoControl({ booth, photo, busy, onUpdate }: { booth: number; photo?: Photo; busy: boolean; onUpdate: (path: string, method: string, data: FormData) => Promise<boolean> }) {
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    const data = new FormData(form);
    const uploaded = data.get('file');
    if (!(uploaded instanceof File) || uploaded.size === 0) data.delete('file');
    if (await onUpdate(photo ? `/photos/${photo.id}/` : `/booths/${booth}/photos/`, photo ? 'PATCH' : 'POST', data)) {
      if (!photo) form.reset();
      else (form.elements.namedItem('file') as HTMLInputElement).value = '';
    }
  }
  return <form className="fields photo-form" onSubmit={submit}>
    <label>{photo ? 'Replace photo file' : 'Booth photograph'}<input type="file" name="file" accept="image/jpeg,image/png,image/webp" required={!photo}/></label>
    <label>Photo description<input name="alt" defaultValue={photo?.alt ?? ''} placeholder="Describe the image for screen readers" required maxLength={160}/></label>
    <button type="submit" className="btn secondary" disabled={busy}>{photo ? 'Save photo changes' : 'Upload photo'}</button>
  </form>;
}
function Photos({ booth, reload }: { booth: Booth; reload: () => void }) {
  const mutation = useMutation();
  const update = (path: string, method: string, data: FormData) => mutation.run(() => api(path, method, data), method === 'POST' ? 'Photo uploaded.' : 'Photo updated.', reload);
  return <div className="photo-edit">
    <h3>Booth photos</h3>
    <Messages error={mutation.error} success={mutation.success}/>
    {booth.photos.map((photo) => <div key={photo.id} className="photo-item">
      <img className="booth-photo" src={photo.url} alt={photo.alt}/>
      <PhotoControl booth={booth.id} photo={photo} busy={mutation.busy} onUpdate={update}/>
      <Confirm title="Remove this photo?" content="The image will no longer appear on the booth." label="Remove photo" danger
        action={() => mutation.run(() => api(`/photos/${photo.id}/`, 'DELETE'), 'Photo removed.', reload)}>Remove photo</Confirm>
    </div>)}
    <PhotoControl booth={booth.id} busy={mutation.busy} onUpdate={update}/>
  </div>;
}

export function BoothEditor({ fair }: { fair: Fair }) {
  const resource = useResource<Booth[]>(`/fairs/${fair.id}/booths/`);
  const mutation = useMutation();
  const [selected, setSelected] = useState<number | null>(null);
  const [draft, setDraft] = useState<Draft>();
  const [saved, setSaved] = useState<Draft>();
  const [preview, setPreview] = useState(false);
  const [selectedPreview, setSelectedPreview] = useState<number | null>(null);
  const dirty = draft !== undefined && JSON.stringify(draft) !== JSON.stringify(saved);
  useUnsavedDraft(dirty);
  const booths = resource.data ?? [];
  const current = booths.find((b) => b.id === selected);
  const placementLocked = current?.status === 'booked';
  const issue = draft ? geometryIssue(draft, fair, booths, selected ?? undefined) : '';
  const cleanOrWarn = () => !dirty || window.confirm('Discard unsaved booth changes?');
  const choose = (id: number) => {
    if (id === selected) return;
    const choice = booths.find((b) => b.id === id);
    if (!choice || !cleanOrWarn()) return;
    const value = fromBooth(choice);
    setSelected(id); setDraft(value); setSaved(value); mutation.clear();
  };
  const add = () => {
    if (!cleanOrWarn()) return;
    setSelected(null); setSaved(undefined); setDraft(newDraft(fair, booths)); mutation.clear();
  };
  const submit = async (event: FormEvent) => {
    event.preventDefault();
    if (!draft || issue) return;
    const clean = { ...draft, name: draft.name.trim(), code: draft.code.trim(), description: draft.description.trim() };
    let result: Booth | undefined;
    await mutation.run(async () => { result = await api<Booth>(selected ? `/booths/${selected}/` : `/fairs/${fair.id}/booths/`, selected ? 'PATCH' : 'POST', clean); }, selected ? 'Booth updated.' : 'Booth added.', () => {
      if (result) { setSelected(result.id); setSaved(fromBooth(result)); setDraft(fromBooth(result)); }
      resource.reload();
    });
  };
  const shownBooths: Booth[] = draft && selected === null && !preview ? [...booths, { id: -1, fair: fair.id, ...draft, code: draft.code || 'NEW', status: 'available', photos: [] }] : booths;
  const previewBooth = booths.find((b) => b.id === selectedPreview);
  return <>
    <div className="section-heading">
      <div><h2>{fair.name}</h2><p className="muted">Select a booth, or drag it on the map. Use the fields for precise placement.</p></div>
      <div className="actions"><button type="button" className="btn secondary" aria-pressed={preview} onClick={() => setPreview((p) => !p)}>{preview ? 'Back to editing' : 'Preview partner map'}</button>
        {!preview && <button type="button" className="btn primary" onClick={add}><Icon name="plus"/> Add booth</button>}</div>
    </div>
    <Messages error={mutation.error} success={mutation.success}/>
    <LoadState {...resource}>
      <div className="map-layout">
        <FloorMap key={preview ? 'preview' : 'edit'} fair={fair} booths={shownBooths} selectedId={preview ? selectedPreview : selected ?? (draft ? -1 : null)}
          onSelect={preview ? setSelectedPreview : choose} previewGeometry={preview ? undefined : draft}
          onGeometry={preview ? undefined : (id, geometry) => {
            if (id === -1 && selected === null) setDraft((d) => d && ({ ...d, ...geometry }));
            else if (id === selected) setDraft((d) => d && ({ ...d, ...geometry }));
          }}/>
        {preview ? <aside className="card booth-detail"><h2>Partner preview</h2><p className="muted">Shows saved booths only. Preview cannot submit a request.</p>
          {previewBooth && <><StatusBadge status={previewBooth.status}/><h3>{previewBooth.code} · {previewBooth.name}</h3><p>{previewBooth.description}</p>
            {previewBooth.photos[0] && <img className="booth-photo" src={previewBooth.photos[0].url} alt={previewBooth.photos[0].alt}/>}</>}</aside>
          : <aside className="card booth-detail">
            <label className="booth-picker">Select a booth<select value={selected ?? ''} onChange={(e) => choose(Number(e.target.value))}><option disabled value="">Select a booth</option>{booths.map((b) => <option key={b.id} value={b.id}>{b.code} · {b.name}</option>)}</select></label>
            {draft ? <>
              <h2>{current ? `Edit ${current.code}` : 'New booth'}</h2>
              {dirty && <p className="unsaved" role="status">Unsaved changes</p>}
              {issue && <Notice kind="error">{issue}</Notice>}
              {placementLocked && <Notice>A confirmed booking locks the booth code and placement.</Notice>}
              <form className="fields" onSubmit={submit}>
                <label>Booth code<input value={draft.code} disabled={placementLocked} required maxLength={18} pattern="[A-Za-z0-9][A-Za-z0-9\-]{0,17}" title="Use letters, digits or hyphens (18 characters maximum)" onChange={(e) => setDraft({ ...draft, code: e.target.value })}/></label>
                <label>Booth name<input value={draft.name} required maxLength={100} onChange={(e) => setDraft({ ...draft, name: e.target.value })}/></label>
                <label>Booth description<textarea value={draft.description} rows={2} maxLength={1600} onChange={(e) => setDraft({ ...draft, description: e.target.value })}/></label>
                <div className="form-grid geometry-fields">
                  {([['x','Position X'], ['y','Position Y'], ['w','Width'], ['h','Height']] as const).map(([field, label]) => <label key={field}>{label}<input type="number" disabled={placementLocked} required value={draft[field]} min={field === 'x' || field === 'y' ? 0 : 24} step="1" onChange={(e) => setDraft({ ...draft, [field]: Number(e.target.value) })}/></label>)}
                </div>
                <div className="actions"><button className="btn primary" disabled={mutation.busy || Boolean(issue) || !dirty}>Save booth</button>
                  <button type="button" className="btn secondary" disabled={!dirty} onClick={() => { if (cleanOrWarn()) setDraft(saved); }}>Discard</button></div>
              </form>
              {current && <><Photos booth={current} reload={resource.reload}/>
                <Confirm title="Remove this booth?" content="Booths with booking history cannot be removed." label="Remove booth" danger action={() => mutation.run(() => api(`/booths/${current.id}/`, 'DELETE'), 'Booth removed.', () => { setSelected(null); setDraft(undefined); setSaved(undefined); resource.reload(); })}>Remove booth</Confirm></>}
            </> : <Empty icon="map" title="No booth selected">Select an existing booth or add a new one.</Empty>}
          </aside>}
      </div>
    </LoadState>
  </>;
}
