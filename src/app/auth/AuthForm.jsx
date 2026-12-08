'use client';

import { useActionState } from 'react';
import Link from 'next/link';
import './auth.css';

export default function AuthForm({ action, title, description, button, pendingLabel, mode, next = '/', notice }) {
  const [state, formAction, pending] = useActionState(action, {});
  const showEmail = mode !== 'reset';
  const showPassword = mode !== 'forgot';
  return (
    <main className="auth-page">
      <section className="auth-card" aria-labelledby="auth-heading">
        <Link href="/" className="auth-brand">Digital Library</Link>
        <h1 id="auth-heading">{title}</h1>
        <p className="auth-description">{description}</p>
        {notice && !state.message && <p className="auth-message error" role="alert">{notice}</p>}
        {state.message && <p className={`auth-message ${state.success ? 'success' : 'error'}`} role={state.success ? 'status' : 'alert'}>{state.message}</p>}
        {!state.success && <form action={formAction} className="auth-form">
          {(mode === 'login' || mode === 'signup') && <input type="hidden" name="next" value={next} />}
          {showEmail && <label>Email address<input type="email" name="email" autoComplete="email" required maxLength={254} /></label>}
          {showPassword && <label>{mode === 'reset' ? 'New password' : 'Password'}<input type="password" name="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'} required minLength={mode === 'login' ? undefined : 6} maxLength={72} /></label>}
          {(mode === 'signup' || mode === 'reset') && <label>Confirm password<input type="password" name="confirmPassword" autoComplete="new-password" required minLength={6} maxLength={72} /></label>}
          <button type="submit" disabled={pending}>{pending ? pendingLabel : button}</button>
        </form>}
        <nav className="auth-links" aria-label="Account links">
          {mode === 'login' ? <><Link href="/forgot-password">Forgot password?</Link><Link href={`/signup?next=${encodeURIComponent(next)}`}>Create an account</Link></> : <Link href={`/login?next=${encodeURIComponent(next)}`}>Log in</Link>}
          {mode === 'reset' && <Link href="/forgot-password">Request another recovery link</Link>}
        </nav>
      </section>
    </main>
  );
}
