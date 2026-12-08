import AuthForm from '@/app/auth/AuthForm';
import { signup } from '@/app/auth/actions';
import { safeReturnPath } from '@/lib/auth/redirect';

export default async function SignupPage({ searchParams }) {
  const params = await searchParams;
  return <AuthForm mode="signup" action={signup} next={safeReturnPath(params.next)} title="Create an account" description="Join Digital Library to access your study materials." button="Sign up" pendingLabel="Creating account…" />;
}
