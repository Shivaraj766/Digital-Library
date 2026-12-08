'use server';

import { revalidatePath } from 'next/cache';
import { redirect } from 'next/navigation';
import { createClient, isSupabaseConfigured } from '@/lib/supabase/server';

export async function signOut() {
  if (isSupabaseConfigured()) {
    const supabase = await createClient();
    // Clear this browser's session even if the network revocation fails.
    await supabase.auth.signOut({ scope: 'local' });
  }
  revalidatePath('/', 'layout');
  redirect('/');
}
