import { cleanup, fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { App } from '../App';
import type { Booth, Fair } from '../types';

const item: Booth = { id: 5, fair: 1, name: 'Window booth', code: 'A05', description: 'Test booth', x: 70, y: 80, w: 60, h: 50, status: 'available', photos: [] };
const fair: Fair = { id: 1, name: 'Sample Fair', date: '2027-03-18', location: 'USEK', published: true, width: 1000, height: 640, zones: [] };
const response = (value: unknown, status = 200) => new Response(JSON.stringify(value), { status, headers: { 'content-type': 'application/json' } });
afterEach(() => { cleanup(); history.replaceState(null, '', '/'); vi.unstubAllGlobals(); });

describe('partner workspace', () => {
  it('does not expose administrative navigation and submits a selected booth without accepting a company override', async () => {
    history.replaceState(null, '', '/#map-editor');
    const mock = vi.fn(async (url: string, init: RequestInit) => {
      if (url === '/api/auth/session/') return response({ csrfToken: 'test-value', mode: 'demo', user: { id: 3, role: 'partner', name: 'Example partner', email: 'partner@example.test', company_id: 2 } });
      if (url === '/api/fairs/') return response([fair]);
      if (url === '/api/fairs/1/booths/') return response([item]);
      if (url === '/api/bookings/' && init.method === 'GET') return response([]);
      if (url === '/api/bookings/' && init.method === 'POST') return response({ id: 20 }, 201);
      return response({ detail: 'Unexpected network call' }, 400);
    });
    vi.stubGlobal('fetch', mock);
    render(<App/>);
    expect(await screen.findByRole('heading', { name: 'Explore the floor plan' })).toBeTruthy();
    const masthead = within(screen.getByRole('banner'));
    expect(masthead.getByRole('img', { name: 'USEK' }).getAttribute('src')).toContain('usek-logo-blue.svg');
    const nav = within(masthead.getByRole('navigation', { name: 'Partner navigation' }));
    expect(nav.getByRole('link', { name: 'Floor plan' }).getAttribute('aria-current')).toBe('page');
    expect(nav.getByRole('link', { name: 'My requests' }).getAttribute('href')).toBe('#requests');
    expect(screen.queryByRole('link', { name: 'Map editor' })).toBeNull();
    const picker = await screen.findByLabelText('Jump to a booth');
    fireEvent.change(picker, { target: { value: '5' } });
    expect(await screen.findByRole('heading', { name: 'Window booth' })).toBeTruthy();
    fireEvent.change(screen.getByLabelText(/Note to Career Office/), { target: { value: 'Access near entrance.' } });
    fireEvent.click(screen.getByRole('button', { name: 'Request booth' }));
    await waitFor(() => expect(mock).toHaveBeenCalledWith('/api/bookings/', expect.objectContaining({
      method: 'POST', body: '{"booth":5,"note":"Access near entrance."}',
    })));
    expect(await screen.findByText(/Request sent/)).toBeTruthy();
  });
  it('exposes a loading announcement and an explicit no-fairs state', async () => {
    const mock = vi.fn(async (url: string) => {
      if (url === '/api/auth/session/') return response({ csrfToken: 'test-value', mode: 'demo', user: { id: 3, role: 'partner', name: 'Example partner', email: 'partner@example.test', company_id: 2 } });
      return response([]);
    });
    vi.stubGlobal('fetch', mock);
    render(<App/>);
    expect(screen.getByRole('status').textContent).toMatch(/Opening the portal/);
    expect(await screen.findByRole('heading', { name: 'No fairs are open yet' })).toBeTruthy();
  });
  it('shows the portal error instead of an empty booking workspace when fairs do not load', async () => {
    const mock = vi.fn(async (url: string) => {
      if (url === '/api/auth/session/') return response({ csrfToken: 'test-value', mode: 'demo', user: { id: 3, role: 'partner', name: 'Example partner', email: 'partner@example.test', company_id: 2 } });
      if (url === '/api/fairs/') return response({ detail: 'Fair service temporarily unavailable.' }, 503);
      return response([]);
    });
    vi.stubGlobal('fetch', mock);
    render(<App/>);
    expect(await screen.findByText(/Fair service temporarily unavailable/)).toBeTruthy();
    expect(screen.getByRole('button', { name: 'Try again' })).toBeTruthy();
  });
});
