import { useState, type FormEvent, type ReactNode } from 'react';
import { api, errorText } from '../api';
import { Brand, Icon, Notice } from '../components/Common';
import type { Session } from '../types';

export function AuthFrame({ children }: { children: ReactNode }) {
  return <main className="auth-shell">
    <aside className="auth-visual">
      <Brand />
      <div className="auth-hero"><div className="eyebrow">EXHIBITOR SERVICES</div><h1>Make room for<br/>what’s next.</h1>
        <p>Meet the next generation of talent at the USEK Career Fair.</p>
      </div>
      <div className="auth-decoration" aria-hidden="true"><svg width="620" height="390" viewBox="0 0 620 390" fill="none">
        <defs><pattern id="authgrid" width="25" height="25" patternUnits="userSpaceOnUse"><path d="M0 25V0H25" stroke="#78989a" opacity=".15"/></pattern></defs>
        <path fill="url(#authgrid)" d="M0 0h620v390H0z"/><g transform="translate(102 83) rotate(-14 210 180)" stroke="#7da8a0" strokeWidth="2">
          <rect x="7" y="8" width="420" height="288" rx="22" strokeDasharray="7 9"/>
          <path d="M135 11v44m65 0V11m81 286v-49m55 49v-49M28 142h384m-358 51h317"/>
          <g fill="#31565a"><rect x="33" y="57" width="71" height="55" rx="6"/><rect x="126" y="57" width="71" height="55" rx="6"/><rect x="220" y="57" width="71" height="55" rx="6"/><rect x="314" y="57" width="71" height="55" rx="6"/>
          <rect x="33" y="223" width="71" height="50" rx="6"/><rect x="126" y="223" width="71" height="50" rx="6"/><rect x="220" y="223" width="71" height="50" rx="6"/><rect x="314" y="223" width="71" height="50" rx="6"/></g>
          <rect x="220" y="57" width="71" height="55" rx="6" fill="#9ebc8f" stroke="#b8caa7"/>
          <circle cx="255" cy="84" r="11" stroke="#1f4743"/><path d="m250 84 4 4 6-8" stroke="#1f4743"/>
        </g></svg></div>
      <div className="auth-foot"><span className="map-live"/> CAREER FAIR PARTNER PORTAL</div>
    </aside>
    <div className="auth-form-area"><div className="mobile-brand"><Brand /></div><div className="auth-card">{children}</div><footer>Holy Spirit University of Kaslik · Career Office</footer></div>
  </main>;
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
    <span className="eyebrow">AUTHORIZED ACCESS</span>
    <h2>Sign in to the portal</h2>
    <p className="muted">Choose how you’re attending the fair.</p>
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
