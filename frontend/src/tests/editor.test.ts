import { describe, expect, it } from 'vitest';
import { geometryIssue } from '../geometry';
import type { Booth, Fair } from '../types';
const fair = { width: 960, height: 600 } as Fair;
const saved = [{ id: 1, code: 'A01', x: 30, y: 30, w: 90, h: 60 }] as Booth[];
describe('booth geometry', () => {
  it('rejects overlap and geometry outside the floor plan', () => {
    expect(geometryIssue({ x: 50, y: 40, w: 80, h: 60 }, fair, saved)).toMatch(/overlaps A01/);
    expect(geometryIssue({ x: 900, y: 40, w: 80, h: 60 }, fair, saved)).toMatch(/boundary/);
  });
  it('allows shared edges and ignores the booth being edited', () => {
    expect(geometryIssue({ x: 120, y: 30, w: 60, h: 60 }, fair, saved)).toBe('');
    expect(geometryIssue(saved[0], fair, saved, 1)).toBe('');
  });
  it('keeps booths out of the marked pedestrian route without blocking its edge', () => {
    const layout = { ...fair, zones: [{ label: 'Keep clear', kind: 'no_booths', x: 400, y: 0, w: 60, h: 600 }] };
    expect(geometryIssue({ x: 385, y: 100, w: 50, h: 40 }, layout, saved)).toMatch(/Keep clear/);
    expect(geometryIssue({ x: 350, y: 100, w: 50, h: 40 }, layout, saved)).toBe('');
  });
});
