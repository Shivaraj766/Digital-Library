import { cookies } from 'next/headers';
import Link from 'next/link';
import AuthForm from '@/app/auth/AuthForm';
import { resetPassword } from '@/app/auth/actions';
import '@/app/auth/auth.css';

export default async function ResetPasswordPage() {
  const token = (await cookies()).get('library-recovery-token')?.value;
  if (!token) return <main className="auth-page"><section className="auth-card"><h1>Recovery link required</h1><p className="auth-description">Open a recovery link from your email to set a new password.</p><nav className="auth-links"><Link href="/forgot-password">Request a recovery link</Link></nav></section></main>;
  return <AuthForm mode="reset" action={resetPassword} title="Set a new password" description="Choose a new password for your account." button="Update password" pendingLabel="Updating password…" />;
}
