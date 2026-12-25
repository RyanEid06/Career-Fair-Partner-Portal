import { useId, useRef, useState, type KeyboardEvent, type PointerEvent } from 'react';
import { statusLabel, type Booth, type Fair, type Geometry, type Status } from '../types';

type Props = {
  fair: Fair; booths: Booth[]; selectedId: number | null; onSelect: (id: number) => void;
  previewGeometry?: Geometry; onGeometry?: (id: number, geometry: Geometry) => void;
};
type Drag = { pointer: number; clientX: number; clientY: number; scale: number; x: number; y: number; id?: number; geometry?: Geometry; resize?: boolean; moved?: boolean };
type Project = (x: number, y: number) => [number, number];
const limits = (v: number, min: number, max: number) => Math.min(Math.max(v, min), max);
const snap = (n: number) => Math.round(n / 5) * 5;
const states: Status[] = ['available', 'pending', 'booked'];
const fit = { x: 0, y: 0, zoom: 1 };
const tilt = { shearX: -.32, shearY: .14, depth: .66, margin: 22 };

function RaisedEdges({ shape, project, height }: { shape: Geometry; project: Project; height: number }) {
  const { x, y, w, h } = shape;
  const southWest = project(x, y + h);
  const southEast = project(x + w, y + h);
  const northEast = project(x + w, y);
  const face = (a: [number, number], b: [number, number]) => `${a} ${b} ${b[0]},${b[1] - height} ${a[0]},${a[1] - height}`;
  return <g aria-hidden="true">
    <polygon className="map-solid-side" points={face(northEast, southEast)} />
    <polygon className="map-solid-front" points={face(southEast, southWest)} />
  </g>;
}

export function FloorMap({ fair, booths, selectedId, onSelect, previewGeometry, onGeometry }: Props) {
  const grid = useId();
  const split = fair.zones.some((zone) => zone.kind === 'divider');
  const reference = fair.zones.some((zone) => zone.kind === 'fairground');
  const map = useRef<SVGSVGElement>(null);
  const drag = useRef<Drag | null>(null);
  const [view, setView] = useState(fit);
  const [show3D, setShow3D] = useState(false);
  const angled = !onGeometry && show3D;
  const [dragging, setDragging] = useState(false);
  const offsetX = tilt.margin - tilt.shearX * fair.height;
  const offsetY = tilt.margin + 26;
  const width = angled ? fair.width + offsetX + tilt.margin : fair.width;
  const height = angled ? fair.width * tilt.shearY + fair.height * tilt.depth + offsetY + tilt.margin : fair.height;
  const plane = angled ? `matrix(1 ${tilt.shearY} ${tilt.shearX} ${tilt.depth} ${offsetX} ${offsetY})` : undefined;
  const project: Project = (x, y) => angled
    ? [x + tilt.shearX * y + offsetX, tilt.shearY * x + tilt.depth * y + offsetY]
    : [x, y];
  const w = width / view.zoom, h = height / view.zoom;
  const canPan = view.zoom > 1;
  const changeView = (is3D: boolean) => {
    if (angled === is3D) return;
    setShow3D(is3D);
    setView(fit);
  };
  const zoom = (factor: number) => {
    setView((v) => {
      const next = limits(v.zoom * factor, 1, 4);
      const diff = (1 / v.zoom - 1 / next) / 2;
      return {
        x: limits(v.x + width * diff, 0, width * (1 - 1 / next)),
        y: limits(v.y + height * diff, 0, height * (1 - 1 / next)),
        zoom: next,
      };
    });
  };
  const pan = (x: number, y: number) => setView((v) => ({ ...v, x: limits(x, 0, width - w), y: limits(y, 0, height - h) }));
  const start = (event: PointerEvent, booth?: Booth, resize = false) => {
    if (!event.isPrimary || event.button !== 0 || !map.current) return;
    if (booth ? !onGeometry : !canPan) return;
    event.stopPropagation();
    if (booth) onSelect(booth.id);
    drag.current = {
      pointer: event.pointerId, clientX: event.clientX, clientY: event.clientY,
      scale: map.current.getScreenCTM()?.a || 1, x: view.x, y: view.y,
      geometry: booth && (booth.id === selectedId ? previewGeometry ?? booth : booth), id: booth?.id, resize,
    };
    map.current.setPointerCapture(event.pointerId);
  };
  const move = (event: PointerEvent) => {
    const d = drag.current;
    if (!d || event.pointerId !== d.pointer) return;
    const px = event.clientX - d.clientX, py = event.clientY - d.clientY;
    if (!d.moved && Math.hypot(px, py) < 3) return;
    d.moved = true;
    setDragging(true);
    const dx = px / d.scale, dy = py / d.scale, g = d.geometry;
    if (g && d.id !== undefined && onGeometry) {
      onGeometry(d.id, d.resize ? {
        ...g, w: limits(snap(g.w + dx), 24, fair.width - g.x), h: limits(snap(g.h + dy), 24, fair.height - g.y),
      } : { ...g, x: limits(snap(g.x + dx), 0, fair.width - g.w), y: limits(snap(g.y + dy), 0, fair.height - g.h) });
      return;
    }
    pan(d.x - dx, d.y - dy);
  };
  const stop = (event: PointerEvent) => {
    if (drag.current?.pointer !== event.pointerId) return;
    drag.current = null;
    setDragging(false);
  };
  const keyPan = (event: KeyboardEvent) => {
    if (!canPan || event.target !== event.currentTarget) return;
    const delta: Record<string, number[]> = { ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1] };
    if (event.key in delta) {
      event.preventDefault();
      pan(view.x + delta[event.key][0] * w / 6, view.y + delta[event.key][1] * h / 6);
    }
  };
  const orderedBooths = angled ? [...booths].sort((a, b) => project(a.x + a.w, a.y + a.h)[1] - project(b.x + b.w, b.y + b.h)[1]) : booths;
  return <section className="map-frame" aria-label="Floor plan and booth legend">
    <div className="map-toolbar">
      <div><span className="map-live" /> {reference ? 'Campus reference plan' : 'Illustrative campus plan'}</div>
      <div className="map-controls">
        {!onGeometry && <div className="map-view-controls" role="group" aria-label="Map view">
          <button type="button" aria-pressed={!angled} onClick={() => changeView(false)}>2D map</button>
          <button type="button" aria-pressed={angled} onClick={() => changeView(true)}>3D view</button>
        </div>}
        <button aria-label="Zoom out" type="button" onClick={() => zoom(.8)} disabled={view.zoom === 1}>−</button>
        <button aria-label="Zoom in" type="button" onClick={() => zoom(1.25)} disabled={view.zoom === 4}>+</button>
        <button aria-label="Reset view" type="button" onClick={() => setView(fit)}>Fit</button>
      </div>
    </div>
    <svg className={`floor-map${angled ? ' angled-map' : ''}${canPan || onGeometry ? ' pan-enabled' : ''}${dragging ? ' dragging' : ''}`} ref={map} tabIndex={0} aria-label="Interactive floor plan"
      viewBox={`${view.x} ${view.y} ${w} ${h}`} width={width} height={height}
      onPointerDown={(e) => start(e)} onPointerMove={move} onPointerUp={stop} onPointerCancel={stop} onLostPointerCapture={stop} onKeyDown={keyPan}>
      <defs>
        <pattern id={grid} width="22" height="22" patternUnits="userSpaceOnUse">
          <path d="M22 0H0V22" className="grid-line" fill="none" />
        </pattern>
      </defs>
      <g transform={plane}>
        <rect width={fair.width} height={fair.height} className="map-ground" />
        <rect width={fair.width} height={fair.height} fill={`url(#${grid})`} />
      </g>
      {fair.zones.map((z, i) => {
        const titleAtTop = z.kind === 'fairground';
        const pathCrossesTitle = titleAtTop && fair.zones.some((route) => route.kind === 'divider'
          && route.x < z.x + z.w && z.x < route.x + route.w
          && route.y <= z.y + 19 && z.y + 19 < route.y + route.h);
        const x = titleAtTop && !pathCrossesTitle ? z.x + 12 : z.x + z.w / 2;
        const y = pathCrossesTitle ? z.y - 13 : titleAtTop ? z.y + 19 : z.y + z.h / 2;
        const paved = split && titleAtTop && z.w === z.h;
        const rotate = !angled && (z.kind === 'no_booths' || z.kind === 'divider') && z.h > z.w * 2;
        const rise = angled && z.kind === 'building' ? 24 : 0;
        const [textX, textY] = project(x, y);
        return <g className={`zone zone-${z.kind}${paved ? ' zone-paved' : ''}`} key={`${z.label}-${i}`}>
          {rise > 0 && <RaisedEdges shape={z} project={project} height={rise} />}
          <g transform={rise ? `translate(0 ${-rise})` : undefined}>
            <rect transform={plane} x={z.x} y={z.y} width={z.w} height={z.h} rx={angled || z.kind === 'divider' ? 0 : Math.min(15, z.h / 4)} />
          </g>
          <text x={textX} y={textY - rise} textAnchor={titleAtTop && !pathCrossesTitle ? 'start' : 'middle'} dominantBaseline="middle"
            transform={rotate ? `rotate(-90 ${x} ${y})` : undefined}>{z.label}</text>
        </g>;
      })}
      {orderedBooths.map((b) => {
        const active = selectedId === b.id;
        const g = active && previewGeometry ? previewGeometry : b;
        const rise = angled ? Math.min(18, g.h * .33) : 0;
        const editable = Boolean(onGeometry) && b.status !== 'booked';
        const [codeX, codeY] = project(g.x + g.w / 2, g.y + g.h * (g.h > 37 ? (angled ? .37 : .43) : .53));
        const [stateX, stateY] = project(g.x + g.w / 2, g.y + g.h * (angled ? .78 : .72));
        return <g role="button" tabIndex={0} aria-pressed={active}
          aria-label={`${b.code} ${b.name}, ${statusLabel[b.status]}`} key={b.id}
          className={`map-booth ${b.status}${active ? ' selected' : ''}${editable ? ' editable' : ''}`}
          onClick={(event) => { event.stopPropagation(); onSelect(b.id); }}
          onPointerDown={(e) => { e.stopPropagation(); if (editable) start(e, b); }}
          onKeyDown={(e) => { if (e.key === ' ' || e.key === 'Enter') { e.preventDefault(); onSelect(b.id); } }}>
          <title>{b.name} · {statusLabel[b.status]}</title>
          {angled && <RaisedEdges shape={g} project={project} height={rise} />}
          <rect className="booth-top" transform={angled ? `translate(0 ${-rise}) ${plane}` : undefined}
            x={g.x} y={g.y} width={g.w} height={g.h} rx={angled ? 1 : Math.min(7, g.h / 4)} />
          <text className="booth-code" x={codeX} y={codeY - rise}
            fontSize={Math.min(16, g.w / (b.code.length * .65 || 1), g.h * .56)} textAnchor="middle" dominantBaseline="middle">{b.code}</text>
          {g.h > 37 && g.w > 48 && <text className="booth-state" x={stateX} y={stateY - rise}
            fontSize={Math.min(angled ? 9 : 11, g.w / 6)} textAnchor="middle" dominantBaseline="middle">{statusLabel[b.status]}</text>}
          {active && editable && <rect className="resize-handle" aria-hidden="true" x={g.x + g.w - 10} y={g.y + g.h - 10} width={15} height={15} rx={3}
            onPointerDown={(event) => start(event, b, true)} />}
        </g>;
      })}
    </svg>
    <div className="map-footer">
      <ul className="legend" aria-label="Availability legend">{states.map((status) => <li key={status}><span className={`status-dot ${status}`}/>{statusLabel[status]}</li>)}</ul>
      <span className="map-hint">{onGeometry ? 'Drag to move · corner to resize' : 'Drag to pan when zoomed'}</span>
    </div>
  </section>;
}
