import {
  backendUnavailableResponse,
  buildBackendAuthHeaders,
  getChittiBackendUrl,
  relayJsonResponse,
  requireAuth,
} from '@/lib/chitti/server';

export async function GET(request) {
  const auth = await requireAuth(request);
  if (auth.errorResponse) return auth.errorResponse;

  const target = new URL(`${getChittiBackendUrl()}/v1/documents`);
  const convId = request.nextUrl.searchParams.get('conversation_id');
  if (convId) {
    target.searchParams.set('conversation_id', convId);
  }

  try {
    const upstream = await fetch(target, {
      method: 'GET',
      headers: buildBackendAuthHeaders(auth),
      cache: 'no-store',
      signal: request.signal,
    });
    return await relayJsonResponse(upstream);
  } catch {
    return backendUnavailableResponse();
  }
}
