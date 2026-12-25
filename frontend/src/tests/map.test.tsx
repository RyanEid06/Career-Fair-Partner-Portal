import { cleanup, fireEvent, render, screen } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { FloorMap } from '../components/FloorMap';
import type { Booth, Fair } from '../types';

const fair: Fair = { id: 1, name: 'Spring Fair', date: '2027-03-01', location: 'USEK', published: true, width: 960, height: 600, zones: [{ label: 'Building C', kind: 'building', x: 20, y: 20, w: 100, h: 100 }] };
const booth: Booth = { id: 1, fair: 1, name: 'Atrium', code: 'A01', description: 'Corner booth', status: 'pending', x: 220, y: 100, w: 70, h: 60, photos: [] };
afterEach(cleanup);
describe('floor plan navigation', () => {
  it('presents visible text for every status and activates the selected booth by keyboard', () => {
    const choose = vi.fn();
    render(<FloorMap fair={fair} booths={[booth]} selectedId={null} onSelect={choose} />);
    const node = screen.getByRole('button', { name: 'A01 Atrium, Pending' });
    fireEvent.keyDown(node, { key: 'Enter' });
    expect(choose).toHaveBeenCalledWith(1);
    expect(node.getAttribute('tabindex')).toBe('0');
    fireEvent.keyDown(node, { key: ' ' });
    expect(choose).toHaveBeenCalledTimes(2);
    expect(screen.getByText('Booked')).toBeTruthy();
    expect(screen.getByText('Building C')).toBeTruthy();
  });
  it('zooms and resets the actual SVG viewport', () => {
    render(<FloorMap fair={fair} booths={[booth]} selectedId={1} onSelect={vi.fn()} />);
    const plan = screen.getByLabelText('Interactive floor plan');
    const full = plan.getAttribute('viewBox');
    fireEvent.click(screen.getByRole('button', { name: 'Zoom in' }));
    expect(plan.getAttribute('viewBox')).not.toBe(full);
    fireEvent.click(screen.getByRole('button', { name: 'Reset view' }));
    expect(plan.getAttribute('viewBox')).toBe(full);
  });
  it('keeps the selected booth and its availability when switching between 2D and 3D', () => {
    const choose = vi.fn();
    render(<FloorMap fair={fair} booths={[booth]} selectedId={1} onSelect={choose} />);
    const map = screen.getByLabelText('Interactive floor plan');
    const flat = map.getAttribute('viewBox');
    fireEvent.click(screen.getByRole('button', { name: '3D view' }));
    expect(map.getAttribute('viewBox')).not.toBe(flat);
    const target = screen.getByRole('button', { name: 'A01 Atrium, Pending', pressed: true });
    expect(target.querySelectorAll('polygon')).toHaveLength(2);
    fireEvent.keyDown(target, { key: 'Enter' });
    expect(choose).toHaveBeenCalledWith(booth.id);
    fireEvent.click(screen.getByRole('button', { name: '2D map' }));
    expect(map.getAttribute('viewBox')).toBe(flat);
  });
  it('keeps a reserved booth selectable without offering drag or resize in the editor', () => {
    render(<FloorMap fair={fair} booths={[{ ...booth, status: 'booked' }]} selectedId={1} onSelect={vi.fn()} onGeometry={vi.fn()} />);
    const target = screen.getByRole('button', { name: 'A01 Atrium, Booked', pressed: true });
    expect(target.classList.contains('editable')).toBe(false);
    expect(target.querySelector('.resize-handle')).toBeNull();
    expect(screen.queryByRole('button', { name: '3D view' })).toBeNull();
  });
});
