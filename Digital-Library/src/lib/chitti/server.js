import 'server-only';
import { createClient, isSupabaseConfigured } from '@/lib/supabase/server';

const DEFAULT_BACKEND_URL = 'http://127.0.0.1:8000';

export function getChittiBackendUrl() {
  const raw = process.env.CHITTI_BACKEND_URL?.trim() || DEFAULT_BACKEND_URL;
  const url = new URL(raw);
  if (!['http:', 'https:'].includes(url.protocol) || url.username || url.password ||
      url.search || url.hash || url.pathname !== '/') {
    throw new Error('CHITTI_BACKEND_URL must be an HTTP(S) origin without credentials.');
  }
  return url.origin;
}

export function buildBackendAuthHeaders({ user, accessToken } = {}) {
  if (!user && !accessToken) return {};
  if (!user?.id || !/^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$/.test(user.id) ||
      typeof accessToken !== 'string' || !/^[\x21-\x7e]{1,8192}$/.test(accessToken)) {
    throw new Error('A verified user and session token are required.');
  }
  const headers = { Authorization: `Bearer ${accessToken}` };
  const sharedSecret = process.env.CHITTI_BACKEND_SHARED_SECRET;
  if (sharedSecret) {
    if (!/^[\x21-\x7e]{32,}$/.test(sharedSecret)) {
      throw new Error('CHITTI_BACKEND_SHARED_SECRET must contain at least 32 non-whitespace ASCII characters.');
    }
    headers['X-Chitti-Internal-Secret'] = sharedSecret;
    headers['X-Chitti-User-Id'] = user.id;
  }
  return headers;
}

function authError(status = 401) {
  return Response.json(
    { error: {
      code: status === 503 ? 'auth_unavailable' : 'unauthorized',
      message: status === 503
        ? 'Authentication verification is currently unavailable.'
        : 'Please log in to continue.',
    } },
    { status, headers: { 'Cache-Control': 'no-store' } },
  );
}

export async function getOptionalAuth(request) {
  if (!isSupabaseConfigured()) {
    return { configured: false, user: null, accessToken: null,
      ...(request?.headers?.has('authorization') ? { errorResponse: authError(503) } : {}),
    };
  }
  try {
    const supabase = await createClient();
    // Verify the exact token being forwarded; session.user is not authorization.
    const authorization = request?.headers?.get('authorization');
    let suppliedToken;
    if (authorization !== null && authorization !== undefined) {
      const match = /^Bearer ([\x21-\x7e]{1,8192})$/i.exec(authorization);
      if (!match) return { configured: true, user: null, accessToken: null, errorResponse: authError() };
      suppliedToken = match[1];
    }
    const { data: sessionData, error: sessionError } = suppliedToken
      ? { data: { session: { access_token: suppliedToken } }, error: null }
      : await supabase.auth.getSession();
    if (sessionError) {
      return { configured: true, user: null, accessToken: null, errorResponse: authError() };
    }
    const accessToken = sessionData?.session?.access_token;
    if (!sessionData?.session) {
      return { configured: true, user: null, accessToken: null };
    }
    if (!accessToken) {
      return { configured: true, user: null, accessToken: null, errorResponse: authError() };
    }
    const { data: userData, error: userError } = await supabase.auth.getUser(accessToken);
    if (userError || !userData?.user?.id) {
      const status = userError?.status >= 500 || userError?.status === 0 ? 503 : 401;
      return { configured: true, user: null, accessToken: null, errorResponse: authError(status) };
    }
    return {
      configured: true,
      user: userData.user,
      accessToken,
    };
  } catch {
    return { configured: true, user: null, accessToken: null, errorResponse: authError(503) };
  }
}

export async function requireAuth(request) {
  const auth = await getOptionalAuth(request);
  if (auth.errorResponse) return auth;
  if (!auth.configured) {
    return {
      errorResponse: Response.json(
        {
          error: {
            code: 'auth_unavailable',
            message: 'Authentication is not configured on the server.',
          },
        },
        { status: 503 },
      ),
    };
  }
  if (!auth.user) {
    return {
      errorResponse: Response.json(
        {
          error: {
            code: 'unauthorized',
            message: 'Please log in to upload and query documents.',
          },
        },
        { status: 401 },
      ),
    };
  }
  return { user: auth.user, accessToken: auth.accessToken };
}

export function backendUnavailableResponse() {
  return Response.json(
    {
      error: {
        code: 'backend_unavailable',
        message: 'Chitti AI backend is currently unreachable.',
      },
    },
    { status: 503 },
  );
}

export async function relayJsonResponse(upstream) {
  const text = await upstream.text();
  return new Response(text, {
    status: upstream.status,
    headers: {
      'Content-Type': upstream.headers.get('content-type') || 'application/json',
      'Cache-Control': 'no-store',
      ...(upstream.headers.has('retry-after')
        ? { 'Retry-After': upstream.headers.get('retry-after') } : {}),
    },
  });
}
