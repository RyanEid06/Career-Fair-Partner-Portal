import { useState, type FormEvent, type ReactNode } from 'react';
import { api, errorText } from '../api';
import { Brand, Icon, Notice } from '../components/Common';
import type { Session } from '../types';

export function AuthFrame({ children }: { children: ReactNode }) {
  return <div className="auth-shell">
    <header className="portal-header"><div className="portal-masthead"><Brand /></div></header>
    <main className="auth-main">
      <section className="auth-intro" aria-labelledby="portal-title">
        <Icon name="map" size={32}/>
        <h1 id="portal-title">Career Fair Partner Portal</h1>
        <p>Explore the campus floor plan, request a booth and follow your booking decision.</p>
      </section>
      <section className="auth-card" aria-label="Portal access">{children}</section>
    </main>
    <footer className="auth-footer">Holy Spirit University of Kaslik · Career Office</footer>
  </div>;
}
export function Login({ mode, onAuthenticated }: { mode: Session['mode']; onAuthenticated: () => Promise<void> | void }) {
  const [role, setRole] = useState<'partner' | 'admin'>(() => new URLSearchParams(location.search).has('auth_error') ? 'admin' : 'partner');
  const [email, setEmail] = useState('');
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState(false);
  const [error, setError] = useState('');
  const externalError = new URLSearchParams(location.search).has('auth_error') || new URLSearchParams(location.search).get('auth') === 'error';
  const change = (next: 'partner' | 'admin') => { setRole(next); setError(''); setDone(false); };
  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    setBusy(true); setError(''); setDone(false);
    try {
      if (role === 'admin') {
        await api('/auth/login/', 'POST', { username: values.get('username'), password: values.get('password') });
        await onAuthenticated();
      } else {
        await api('/auth/email/', 'POST', { email: email.trim() });
        setDone(true);
      }
    } catch (e) { setError(errorText(e)); } finally { setBusy(false); }
  };
  return <AuthFrame>
    <h2>Sign in to the portal</h2>
    <div className="segmented" aria-label="Sign-in type">
      <button type="button" aria-pressed={role === 'partner'} disabled={busy} onClick={() => change('partner')}>Company partner</button>
      <button type="button" aria-pressed={role === 'admin'} disabled={busy} onClick={() => change('admin')}>Career Office</button>
    </div>
    {externalError && role === 'admin' && <Notice kind="error">Microsoft sign-in did not complete. Check that your account is authorized and try again.</Notice>}
    {error && <Notice kind="error">{error}</Notice>}
    {role === 'admin' && mode === 'entra' ? <a className="btn primary full" href="/api/auth/entra/">Sign in with Microsoft <Icon name="arrow"/></a> :
      <form className="fields" onSubmit={submit}>
        {role === 'partner' ? <>
          <label>Company email<input type="email" name="email" autoComplete="email" placeholder="you@company.example" required maxLength={254} value={email} onChange={(e) => setEmail(e.target.value)}/></label>
          <small className="muted">Use the address invited by the Career Office.</small>
        </> : <>
          <label>Administrator username<input name="username" autoComplete="username" required maxLength={150}/></label>
          <label>Password<input name="password" type="password" autoComplete="current-password" maxLength={256} required/></label>
        </>}
        <button type="submit" className="btn primary full" disabled={busy}>{busy ? 'Please wait…' : role === 'partner' ? 'Send sign-in link' : 'Sign in'}<Icon name="arrow"/></button>
      </form>}
    {done && <Notice kind="success">If that email has access, we sent a secure sign-in link. Check your inbox.</Notice>}
    {mode === 'demo' && role === 'partner' && <a className="text-link" href="/demo-mail/" target="_blank" rel="noopener noreferrer"><Icon name="mail"/> Open local test mailbox</a>}
  </AuthFrame>;
}
export function Verify({ token, onAuthenticated }: { token: string; onAuthenticated: () => Promise<void> }) {
  const [state, setState] = useState<'ready' | 'working' | 'failed'>(token ? 'ready' : 'failed');
  const [error, setError] = useState(token ? '' : 'This verification link is missing its code.');
  const submit = async () => {
    setState('working');
    try {
      await api('/auth/verify/', 'POST', { token });
      history.replaceState(null, '', '/');
      await onAuthenticated();
    } catch (e) { setError(errorText(e)); setState('failed'); }
  };
  return <AuthFrame><span className="eyebrow">PARTNER VERIFICATION</span><h2>Verify your email</h2>
    <p className="muted">Continue to confirm the email address approved by the Career Office.</p>
    {error && <Notice kind="error">{error}</Notice>}
    {state !== 'failed' && <button className="btn primary full" type="button" onClick={submit} disabled={state === 'working'}>{state === 'working' ? 'Verifying…' : 'Verify and sign in'}<Icon name="arrow"/></button>}
    <a href="/" className="text-link">Back to sign in</a>
  </AuthFrame>;
}
