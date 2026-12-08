'use server';

import { cookies, headers } from 'next/headers';
import { redirect } from 'next/navigation';
import { createClient, isSupabaseConfigured } from '@/lib/supabase/server';
import { safeReturnPath } from '@/lib/auth/redirect';

const unavailable = { message: 'Authentication is not configured. Please try again later.' };
const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
function emailFrom(formData) {
  const value = formData.get('email');
  return typeof value === 'string' ? value.trim() : '';
}
function validEmail(email) { return email.length <= 254 && emailPattern.test(email); }
function validPassword(password) {
  return typeof password === 'string' && password.length >= 6 && new TextEncoder().encode(password).length <= 72;
}
async function confirmationUrl(next = '/') {
  // Server Actions validate Origin against the request host. Supabase additionally
  // requires this redirect URL to match the dashboard redirect allow list.
  const origin = (await headers()).get('origin');
  try {
    const base = new URL(origin);
    if (!['https:', 'http:'].includes(base.protocol) || base.origin !== origin) return null;
    const target = new URL('/auth/confirm', base.origin);
    target.searchParams.set('next', safeReturnPath(next));
    return target.toString();
  } catch { return null; }
}

export async function login(_previous, formData) {
  const email = emailFrom(formData);
  const password = formData.get('password');
  if (!validEmail(email) || typeof password !== 'string' || !password || new TextEncoder().encode(password).length > 72) return { message: 'Enter a valid email address and password.' };
  if (!isSupabaseConfigured()) return unavailable;
  try {
    const supabase = await createClient();
    const { error } = await supabase.auth.signInWithPassword({ email, password });
    if (error) return { message: 'Unable to log in. Check your email and password, and confirm your email address.' };
  } catch { return { message: 'Unable to reach the authentication service. Please try again.' }; }
  redirect(safeReturnPath(formData.get('next')));
}

export async function signup(_previous, formData) {
  const email = emailFrom(formData);
  const password = formData.get('password');
  if (!validEmail(email)) return { message: 'Enter a valid email address.' };
  if (!validPassword(password)) return { message: 'Use a password of at least 6 characters and at most 72 bytes.' };
  if (password !== formData.get('confirmPassword')) return { message: 'Passwords do not match.' };
  if (!isSupabaseConfigured()) return unavailable;
  const emailRedirectTo = await confirmationUrl(formData.get('next'));
  if (!emailRedirectTo) return { message: 'Unable to determine the confirmation destination. Please try again.' };
  try {
    const supabase = await createClient();
    const { error } = await supabase.auth.signUp({ email, password, options: { emailRedirectTo } });
    if (error) return { message: 'Unable to create an account right now. Please check your details and try again.' };
    return { success: true, message: 'Check your email for a confirmation link. If you already have an account, try logging in.' };
  } catch { return { message: 'Unable to reach the authentication service. Please try again.' }; }
}

export async function forgotPassword(_previous, formData) {
  const email = emailFrom(formData);
  if (!validEmail(email)) return { message: 'Enter a valid email address.' };
  if (!isSupabaseConfigured()) return unavailable;
  const redirectTo = await confirmationUrl();
  if (!redirectTo) return { message: 'Unable to determine the recovery destination. Please try again.' };
  try {
    const supabase = await createClient();
    // Keep the same response for existing and non-existing addresses.
    await supabase.auth.resetPasswordForEmail(email, { redirectTo });
  } catch { /* Do not reveal whether an account exists. */ }
  return { success: true, message: 'If an account exists for that email, a recovery link has been sent. Check your inbox.' };
}

export async function resetPassword(_previous, formData) {
  const password = formData.get('password');
  if (!validPassword(password)) return { message: 'Use a password of at least 6 characters and at most 72 bytes.' };
  if (password !== formData.get('confirmPassword')) return { message: 'Passwords do not match.' };
  if (!isSupabaseConfigured()) return unavailable;
  const cookieStore = await cookies();
  const tokenHash = cookieStore.get('library-recovery-token')?.value;
  if (!tokenHash) return { message: 'Your recovery link is missing or expired. Request a new recovery email.' };
  try {
    const supabase = await createClient();
    // Recovery token hashes are one-use. Exchange only when submitting so the
    // session used to update the password is proven to come from this link.
    const { error: verifyError } = await supabase.auth.verifyOtp({ token_hash: tokenHash, type: 'recovery' });
    cookieStore.delete({ name: 'library-recovery-token', path: '/reset-password' });
    if (verifyError) return { message: 'This recovery link has expired or has already been used. Request a new one.' };
    const { data, error: claimsError } = await supabase.auth.getClaims();
    if (claimsError || !data?.claims?.sub) return { message: 'Unable to verify your recovery session. Request a new link.' };
    const { error } = await supabase.auth.updateUser({ password });
    if (error) return { message: 'Unable to update your password. Request a new recovery link and try again.' };
    return { success: true, message: 'Your password has been updated. You can now log in with your new password.' };
  } catch { return { message: 'Unable to complete password recovery. Request a new link and try again.' }; }
}
