import AuthForm from '@/app/auth/AuthForm';
import { forgotPassword } from '@/app/auth/actions';

export default async function ForgotPasswordPage({ searchParams }) {
  const params = await searchParams;
  return <AuthForm mode="forgot" action={forgotPassword} title="Forgot your password?" description="Enter your email address and we’ll send you a recovery link if an account exists." button="Send recovery link" pendingLabel="Sending…" notice={params.link === 'invalid' ? 'This recovery link is invalid or expired. Request a new one below.' : undefined} />;
}
