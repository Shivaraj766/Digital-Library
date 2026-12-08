import AuthForm from '@/app/auth/AuthForm';
import { login } from '@/app/auth/actions';
import { safeReturnPath } from '@/lib/auth/redirect';

export default async function LoginPage({ searchParams }) {
  const params = await searchParams;
  const next = safeReturnPath(params.next);
  return <AuthForm mode="login" action={login} next={next} title="Welcome back" description="Log in to access your study materials." button="Log in" pendingLabel="Logging in…" notice={params.link === 'invalid' ? 'This confirmation link is invalid, expired, or already used. Try logging in or create an account again.' : undefined} />;
}
