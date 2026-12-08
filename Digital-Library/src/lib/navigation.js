'use client';

import { useCallback, useMemo } from 'react';
import { usePathname, useRouter, useSearchParams } from 'next/navigation';

export function useNavigate() {
  const router = useRouter();

  return useCallback((destination) => {
    if (typeof destination === 'number') {
      router.back();
      return;
    }

    router.push(destination);
  }, [router]);
}

export function useLocation() {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const search = searchParams.toString();

  return useMemo(() => ({
    pathname,
    search: search ? `?${search}` : '',
  }), [pathname, search]);
}
