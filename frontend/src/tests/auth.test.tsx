import { cleanup, fireEvent, render, screen, waitFor } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { Login } from '../pages/Auth';

const success = (value: unknown) => new Response(JSON.stringify(value), { headers: { 'Content-Type': 'application/json' } });
afterEach(() => { cleanup(); history.replaceState(null, '', '/'); vi.unstubAllGlobals(); });
describe('sign-in choices', () => {
  it('submits company email to the partner email route and shows a generic confirmation', async () => {
    const fetcher = vi.fn(async () => success({}));
    vi.stubGlobal('fetch', fetcher);
    render(<Login mode="demo" onAuthenticated={vi.fn()} />);
    fireEvent.change(screen.getByLabelText('Company email'), { target: { value: 'person@example.test' } });
    fireEvent.click(screen.getByRole('button', { name: 'Send sign-in link' }));
    await waitFor(() => expect(fetcher).toHaveBeenCalledWith('/api/auth/email/', expect.objectContaining({ method: 'POST', body: '{"email":"person@example.test"}' })));
    expect(await screen.findByText(/if that email has access/i)).toBeTruthy();
  });
  it('surfaces the Entra callback failure on the Career Office sign-in form', () => {
    history.replaceState(null, '', '/?auth_error=entra');
    render(<Login mode="entra" onAuthenticated={vi.fn()} />);
    expect(screen.getByRole('alert').textContent).toMatch(/Microsoft sign-in did not complete/);
    expect(screen.getByRole('link', { name: 'Sign in with Microsoft' })).toBeTruthy();
  });
  it('offers Entra for admins and never shows a demo password in Entra mode', () => {
    render(<Login mode="entra" onAuthenticated={vi.fn()} />);
    fireEvent.click(screen.getByRole('button', { name: 'Career Office' }));
    expect(screen.getByRole('link', { name: 'Sign in with Microsoft' }).getAttribute('href')).toBe('/api/auth/entra/');
    expect(screen.queryByLabelText('Password')).toBeNull();
  });
});
