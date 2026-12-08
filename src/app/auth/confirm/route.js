import { NextResponse } from 'next/server';
import { createClient, isSupabaseConfigured } from '@/lib/supabase/server';
import { safeReturnPath } from '@/lib/auth/redirect';

export async function GET(request) {
  const { searchParams, origin } = new URL(request.url);
  const tokenHash = searchParams.get('token_hash');
  const type = searchParams.get('type');
  const retry = type === 'recovery' ? '/forgot-password?link=invalid' : '/login?link=invalid';
  if (!tokenHash || tokenHash.length > 2048 || !['email', 'recovery'].includes(type) || !isSupabaseConfigured()) {
    const response = NextResponse.redirect(new URL(retry, origin));
    response.headers.set('Referrer-Policy', 'no-referrer');
    response.headers.set('Cache-Control', 'no-store');
    return response;
  }
  if (type === 'recovery') {
    // Retain the one-time token until the reset action can verify it and change
    // the password in the same request; an ordinary session cannot substitute.
    const response = NextResponse.redirect(new URL('/reset-password', origin));
    response.cookies.set('library-recovery-token', tokenHash, { httpOnly: true, sameSite: 'lax', secure: process.env.NODE_ENV === 'production', path: '/reset-password', maxAge: 15 * 60 });
    response.headers.set('Referrer-Policy', 'no-referrer');
    response.headers.set('Cache-Control', 'no-store');
    return response;
  }
  try {
    const supabase = await createClient();
    const { error } = await supabase.auth.verifyOtp({ token_hash: tokenHash, type: 'email' });
    if (!error) {
      const response = NextResponse.redirect(new URL(safeReturnPath(searchParams.get('next')), origin));
      response.headers.set('Referrer-Policy', 'no-referrer');
      response.headers.set('Cache-Control', 'no-store');
      return response;
    }
  } catch { /* Show the retry path without exposing service details. */ }
  const response = NextResponse.redirect(new URL(retry, origin));
  response.headers.set('Referrer-Policy', 'no-referrer');
  response.headers.set('Cache-Control', 'no-store');
  return response;
}
