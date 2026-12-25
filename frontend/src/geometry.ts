import type { Booth, Fair, Geometry } from './types';
export const overlap = (a: Geometry, b: Geometry) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
export function geometryIssue(g: Geometry, fair: Pick<Fair, 'width' | 'height'> & Partial<Pick<Fair, 'zones'>>, booths: Booth[], ignored?: number) {
  if (!([g.x, g.y, g.w, g.h].every(Number.isFinite)) || g.x < 0 || g.y < 0 || g.w < 24 || g.h < 24 || g.x + g.w > fair.width || g.y + g.h > fair.height) return 'The booth must fit inside the floor-plan boundary.';
  const reserved = fair.zones?.find((z) => (z.kind === 'no_booths' || z.kind === 'divider') && overlap(z, g));
  if (reserved) return `Keep the booth outside this no-booth area: ${reserved.label}.`;
  if (fair.zones?.some((z) => z.kind === 'divider') && !fair.zones.some((z) => z.kind === 'fairground' && z.x <= g.x && z.y <= g.y && g.x + g.w <= z.x + z.w && g.y + g.h <= z.y + z.h)) return 'Keep the entire booth inside one of the shaded fair areas.';
  const hit = booths.find((b) => b.id !== ignored && overlap(b, g));
  return hit ? `This booth overlaps ${hit.code}. Adjust its position or size.` : '';
}
