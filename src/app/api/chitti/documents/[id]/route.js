import {
  backendUnavailableResponse,
  buildBackendAuthHeaders,
  getChittiBackendUrl,
  relayJsonResponse,
  requireAuth,
} from '@/lib/chitti/server';

const SAFE_ID = /^[A-Za-z0-9._:-]{1,128}$/;

export async function GET(request, { params }) {
  const auth = await requireAuth(request);
  if (auth.errorResponse) return auth.errorResponse;

  const { id } = await params;
  if (!id || !SAFE_ID.test(id)) {
    return Response.json(
      { error: { code: 'invalid_request', message: 'Invalid document identifier.' } },
      { status: 422 },
    );
  }

  try {
    const upstream = await fetch(
      `${getChittiBackendUrl()}/v1/documents/${encodeURIComponent(id)}`,
      {
        method: 'GET',
        headers: buildBackendAuthHeaders(auth),
        cache: 'no-store',
        signal: request.signal,
      },
    );
    return await relayJsonResponse(upstream);
  } catch {
    return backendUnavailableResponse();
  }
}

export async function DELETE(request, { params }) {
  const auth = await requireAuth(request);
  if (auth.errorResponse) return auth.errorResponse;

  const { id } = await params;
  if (!id || !SAFE_ID.test(id)) {
    return Response.json(
      { error: { code: 'invalid_request', message: 'Invalid document identifier.' } },
      { status: 422 },
    );
  }

  try {
    const upstream = await fetch(
      `${getChittiBackendUrl()}/v1/documents/${encodeURIComponent(id)}`,
      {
        method: 'DELETE',
        headers: buildBackendAuthHeaders(auth),
        signal: request.signal,
      },
    );
    return await relayJsonResponse(upstream);
  } catch {
    return backendUnavailableResponse();
  }
}
