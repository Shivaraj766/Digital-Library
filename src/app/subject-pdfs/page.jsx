import { Suspense } from 'react';
import { redirect } from 'next/navigation';
import SubjectPDFs from './SubjectPDFs';
import RouteLoading from '@/app/route-loading';
import { createClient, isSupabaseConfigured } from '@/lib/supabase/server';

export default async function Page({ searchParams }) {
  const params = await searchParams;
  const query = new URLSearchParams();
  for (const [key, value] of Object.entries(params || {})) {
    for (const item of Array.isArray(value) ? value : [value]) {
      if (typeof item === 'string') query.append(key, item);
    }
  }
  const search = query.toString();
  const destination = `/subject-pdfs${search ? `?${search}` : ''}`;

  let authenticated = false;
  if (isSupabaseConfigured()) {
    try {
      const supabase = await createClient();
      const { data, error } = await supabase.auth.getClaims();
      authenticated = !error && Boolean(data?.claims?.sub);
    } catch {
      // Deny access when claims cannot be verified.
    }
  }

  if (!authenticated) {
    redirect(`/login?${new URLSearchParams({ next: destination }).toString()}`);
  }

  return <Suspense fallback={<RouteLoading />}><SubjectPDFs /></Suspense>;
}
