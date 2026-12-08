import { createServerClient } from '@supabase/ssr';
import { cookies } from 'next/headers';
import { isSupabaseConfigured } from './config';

export { isSupabaseConfigured } from './config';

// Create one client per request so session cookies are never shared between users.
export async function createClient() {
  if (!isSupabaseConfigured()) {
    throw new Error('Supabase authentication is not configured.');
  }

  const cookieStore = await cookies();
  return createServerClient(
    process.env.NEXT_PUBLIC_SUPABASE_URL.trim(),
    process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY.trim(),
    {
      cookies: {
        getAll() {
          return cookieStore.getAll();
        },
        setAll(cookiesToSet) {
          try {
            cookiesToSet.forEach(({ name, value, options }) => {
              cookieStore.set(name, value, options);
            });
          } catch {
            // Server Components cannot set cookies; the proxy refreshes them.
          }
        },
      },
    },
  );
}
