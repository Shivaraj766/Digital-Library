import {
  backendUnavailableResponse,
  buildBackendAuthHeaders,
  getChittiBackendUrl,
  getOptionalAuth,
  relayJsonResponse,
  requireAuth,
} from '@/lib/chitti/server';

function sanitizeChatBody(raw) {
  const body = {
    message: raw?.message,
  };
  if (raw?.mode !== undefined) body.mode = raw.mode;
  if (Array.isArray(raw?.document_ids)) body.document_ids = raw.document_ids;
  if (raw?.conversation_id !== undefined) body.conversation_id = raw.conversation_id;
  if (Array.isArray(raw?.history)) body.history = raw.history;
  if (raw?.library_context !== undefined) body.library_context = raw.library_context;
  return body;
}

export async function POST(request) {
  let payload;
  try {
    payload = sanitizeChatBody(await request.json());
  } catch {
    return Response.json(
      { error: { code: 'invalid_request', message: 'Invalid JSON request body.' } },
      { status: 422 },
    );
  }

  const requiresDocs =
    payload.mode === 'documents' ||
    (Array.isArray(payload.document_ids) && payload.document_ids.length > 0);

  let auth;
  if (requiresDocs) {
    const check = await requireAuth(request);
    if (check.errorResponse) return check.errorResponse;
    auth = check;
  } else {
    auth = await getOptionalAuth(request);
    if (auth.errorResponse) return auth.errorResponse;
  }

  if (process.env.CHITTI_PROVIDER === 'huggingface' && !requiresDocs) {
    const { cloudChat } = await import('@/lib/chitti/cloud');
    return cloudChat(request, payload, auth, true);
  }

  try {
    const upstream = await fetch(`${getChittiBackendUrl()}/v1/chat/stream`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        ...buildBackendAuthHeaders(auth),
      },
      body: JSON.stringify(payload),
      signal: request.signal,
    });

    if (!upstream.ok || !upstream.body) {
      return await relayJsonResponse(upstream);
    }

    return new Response(upstream.body, {
      status: 200,
      headers: {
        'Content-Type': 'text/event-stream; charset=utf-8',
        'Cache-Control': 'no-cache, no-transform',
        'X-Accel-Buffering': 'no',
      },
    });
  } catch (error) {
    if (error?.name === 'AbortError') {
      return new Response(null, { status: 499 });
    }
    return backendUnavailableResponse();
  }
}

// Allow queue wait plus bounded GPU execution on the deployment platform.
export const maxDuration = 180;
