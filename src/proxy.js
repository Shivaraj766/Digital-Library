import { createServerClient } from '@supabase/ssr';
import { NextResponse } from 'next/server';
import { isSupabaseConfigured } from '@/lib/supabase/config';

export async function proxy(request) {
  let response = NextResponse.next({ request });
  if (!isSupabaseConfigured()) return response;

  const supabase = createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL.trim(),
    process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY.trim(),
    {
      cookies: {
        getAll() {
          return request.cookies.getAll();
        },
        setAll(cookiesToSet, headers) {
          cookiesToSet.forEach(({ name, value }) => request.cookies.set(name, value));
          response = NextResponse.next({ request });
          cookiesToSet.forEach(({ name, value, options }) => response.cookies.set(name, value, options));
          Object.entries(headers || {}).forEach(([name, value]) => response.headers.set(name, value));
        },
      },
    },
  );

  // Refresh tokens before Server Components read their cookies. Authorization
  // remains the responsibility of each protected page or action.
  try {
    await supabase.auth.getClaims();
  } catch (error) {
    // Public pages must remain available if the authentication service is down.
    // Protected pages independently verify claims and fail closed.
    console.error('Unable to refresh the Supabase session:', error);
  }
  return response;
}

export const config = {
  matcher: [
    '/((?!_next/static|_next/image|favicon.ico|api/|.*\\.(?:svg|png|jpg|jpeg|gif|webp|ico|glb|gltf|pdf|json|woff|woff2|ttf|otf)$).*)',
  ],
};
