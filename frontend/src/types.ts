export type Role = 'admin' | 'partner';
export type Session = { csrfToken: string; mode: 'demo' | 'entra'; user: User | null };
export type User = { id: number; role: Role; name: string; email: string; company_id: number | null };
export type Status = 'available' | 'pending' | 'booked';
export type Geometry = { x: number; y: number; w: number; h: number };
export type Zone = Geometry & { label: string; kind: string };
export type Fair = { id: number; name: string; date: string | null; location: string; published: boolean; width: number; height: number; zones: Zone[] };
export type Photo = { id: number; url: string; alt: string };
export type Booth = Geometry & { id: number; fair: number; code: string; name: string; description: string; status: Status; photos: Photo[] };
export type Booking = { id: number; booth: number; booth_code: string; fair: number; company: number; company_name: string; status: 'pending' | 'confirmed' | 'declined'; note: string; decision_note: string; created_at: string; decided_at: string | null };
export type Company = { id: number; name: string; contact: string; active: boolean };
export type Invitation = { id: number; company: number; email: string; active: boolean; accepted_at: string | null; expires_at: string };
export type Audit = { id: number; actor: string | number | null; action: string; resource: string; outcome: string; details: Record<string, unknown>; created_at: string };
export type Dashboard = { available: number; pending: number; confirmed: number; booths: number };

export const statusLabel = { available: 'Available', pending: 'Pending', booked: 'Booked', confirmed: 'Confirmed', declined: 'Declined' } as const;
