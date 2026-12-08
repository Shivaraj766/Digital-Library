import {
  backendUnavailableResponse,
  buildBackendAuthHeaders,
  getChittiBackendUrl,
  relayJsonResponse,
  requireAuth,
} from '@/lib/chitti/server';

export async function POST(request) {
  const auth = await requireAuth(request);
  if (auth.errorResponse) return auth.errorResponse;

  let raw;
  try {
    raw = await request.json();
  } catch {
    return Response.json(
      { error: { code: 'invalid_request', message: 'Invalid JSON request body.' } },
      { status: 422 },
    );
  }

  const payload = {
    query: raw?.query,
    document_ids: Array.isArray(raw?.document_ids) ? raw.document_ids : [],
    limit: typeof raw?.limit === 'number' ? raw.limit : 6,
  };

  try {
    const upstream = await fetch(`${getChittiBackendUrl()}/v1/documents/search`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...buildBackendAuthHeaders(auth),
      },
      body: JSON.stringify(payload),
      signal: request.signal,
    });
    return await relayJsonResponse(upstream);
  } catch {
    return backendUnavailableResponse();
  }
}
