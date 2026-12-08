import { getChittiBackendUrl, getOptionalAuth } from '@/lib/chitti/server';

export async function GET(request) {
  const auth = await getOptionalAuth(request);
  let backendHealthy = false;
  let backendReady = false;
  let model = null;

  try {
    if (process.env.CHITTI_PROVIDER === 'huggingface') {
      const { cloudHealth } = await import('@/lib/chitti/huggingface');
      const data = await cloudHealth();
      backendHealthy = Boolean(data);
      backendReady = data?.status === 'ready';
      model = data?.model || null;
    } else {
    const base = getChittiBackendUrl();
    const healthResp = await fetch(`${base}/health`, {
      cache: 'no-store',
      signal: AbortSignal.timeout(2500),
    });
    backendHealthy = healthResp.ok;
    if (backendHealthy) {
      const readyResp = await fetch(`${base}/ready`, {
        cache: 'no-store',
        signal: AbortSignal.timeout(2500),
      });
      if (readyResp.ok) {
        const data = await readyResp.json();
        backendReady = data?.status === 'ready';
        model = data?.model || null;
      }
    }
    }
  } catch {
    backendHealthy = false;
    backendReady = false;
  }

  return Response.json(
    {
      authenticated: Boolean(auth.user),
      authConfigured: auth.configured,
      user: auth.user ? { id: auth.user.id, email: auth.user.email || null } : null,
      backendHealthy,
      backendReady,
      model,
    },
    {
      status: 200,
      headers: { 'Cache-Control': 'no-store' },
    },
  );
}
