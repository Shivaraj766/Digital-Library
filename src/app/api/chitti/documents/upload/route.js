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

  let incomingForm;
  try {
    incomingForm = await request.formData();
  } catch {
    return Response.json(
      { error: { code: 'invalid_request', message: 'Expected multipart form upload.' } },
      { status: 422 },
    );
  }

  const file = incomingForm.get('file');
  if (!file || typeof file === 'string' || typeof file.arrayBuffer !== 'function') {
    return Response.json(
      { error: { code: 'invalid_request', message: 'Missing document file.' } },
      { status: 422 },
    );
  }

  const outgoingForm = new FormData();
  outgoingForm.set('file', file, file.name);
  const conversationId = incomingForm.get('conversation_id');
  if (typeof conversationId === 'string' && conversationId.trim()) {
    outgoingForm.set('conversation_id', conversationId.trim());
  }
  const wait = incomingForm.get('wait');
  if (typeof wait === 'string' && wait.trim()) {
    outgoingForm.set('wait', wait.trim());
  }

  try {
    const upstream = await fetch(`${getChittiBackendUrl()}/v1/documents/upload`, {
      method: 'POST',
      headers: buildBackendAuthHeaders(auth),
      body: outgoingForm,
      signal: request.signal,
    });
    return await relayJsonResponse(upstream);
  } catch {
    return backendUnavailableResponse();
  }
}
