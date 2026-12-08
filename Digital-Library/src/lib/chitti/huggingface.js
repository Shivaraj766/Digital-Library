// Server gateway transport. Never import from a client component.
import { createHmac, randomBytes } from 'node:crypto';
import { Client } from '@gradio/client';

export class CloudError extends Error {
  constructor(code, message, status = 503) { super(message); this.code = code; this.status = status; }
}

export function cloudError(error) {
  if (error instanceof CloudError) return error;
  const text = String(error?.message || error || '');
  if (/quota|rate_limited|queue.*full|too many|exceeded.*limit/i.test(text)) {
    return new CloudError('rate_limited', 'Free Chitti GPU quota is busy or exhausted. Please try later.', 429);
  }
  if (/invalid_request|context_too_long/i.test(text)) {
    return new CloudError('invalid_request', 'Shorten your question or conversation and try again.', 422);
  }
  return new CloudError('backend_unavailable', 'Chitti cloud is currently unavailable. Please try again later.');
}

export function signRequest(body, auth, secret = process.env.CHITTI_CLOUD_SECRET) {
  if (typeof secret !== 'string' || secret.length < 32) {
    throw new CloudError('auth_unavailable', 'Cloud authentication is not configured.');
  }
  if (typeof body.message !== 'string' || !body.message.trim() || body.message.length > 4000 ||
      (body.history && (!Array.isArray(body.history) || body.history.length > 12)) ||
      (body.mode && !['general', 'library'].includes(body.mode)) || body.document_ids?.length) {
    throw new CloudError('invalid_request', 'Invalid chat request.', 422);
  }
  for (const turn of body.history || []) {
    if (!turn || !['user', 'assistant'].includes(turn.role) || typeof turn.content !== 'string' ||
        !turn.content.trim() || turn.content.length > 2000) {
      throw new CloudError('invalid_request', 'Invalid conversation history.', 422);
    }
  }
  const envelope = JSON.stringify({ issued_at: Math.floor(Date.now() / 1000), nonce: randomBytes(16).toString('hex'),
    subject: auth?.user?.id ? `supabase:${auth.user.id}` : 'anonymous',
    body: { message: body.message, history: body.history || [], mode: body.mode || 'general', context: body.context || '' } });
  return [envelope, createHmac('sha256', secret).update(envelope).digest('hex')];
}

function options() {
  return { events: ['data', 'status'], ...(process.env.CHITTI_HF_TOKEN ? { token: process.env.CHITTI_HF_TOKEN } : {}) };
}

export async function* cloudEvents(body, auth, signal, connect = (...args) => Client.connect(...args)) {
  const signed = signRequest(body, auth);
  let client, job, listener;
  let rejectAbort;
  const interrupted = new Promise((_, reject) => { rejectAbort = reject; });
  // The rejection is also consumed when cancellation arrives between yields.
  interrupted.catch(() => {});
  const abort = () => { rejectAbort(new DOMException('Request cancelled', 'AbortError')); void job?.cancel().catch(() => {}); client?.close(); };
  try {
    if (signal?.aborted) throw new DOMException('Request cancelled', 'AbortError');
    listener = abort;
    signal?.addEventListener('abort', listener, { once: true });
    const connection = connect(process.env.CHITTI_HF_SPACE || 'shivaraj07/chitti-ai', options());
    connection.then(value => { if (signal?.aborted) value.close(); }).catch(() => {});
    client = await Promise.race([connection, interrupted]);
    job = client.submit('/generate', signed);
    const iterator = job[Symbol.asyncIterator]();
    let answer = '', terminal = false;
    while (true) {
      const next = await Promise.race([iterator.next(), interrupted]);
      if (next.done) break;
      const event = next.value;
      if (event.type === 'status' && event.stage === 'error') throw cloudError(event.message);
      if (event.type !== 'data') continue;
      const value = event.data?.[0];
      if (!value || typeof value.answer !== 'string' || !value.answer.startsWith(answer) || value.answer.length > 20000) {
        throw new CloudError('invalid_upstream_response', 'Chitti returned an invalid response.');
      }
      const delta = value.answer.slice(answer.length);
      answer = value.answer;
      if (delta) yield { event: 'token', data: { text: delta, model: value.model } };
      if (value.done === true) {
        terminal = true;
        yield { event: 'done', data: { model: value.model, statistics: value.statistics || {},
          duration_ms: value.duration_ms, done_reason: value.done_reason || 'stop' } };
        break;
      }
    }
    if (!terminal) throw new CloudError('invalid_upstream_response', 'Chitti stopped before completing the response.');
  } finally {
    signal?.removeEventListener('abort', listener);
    if (job) await job.cancel().catch(() => {});
    client?.close();
  }
}

export async function cloudHealth() {
  let client;
  const timeout = AbortSignal.timeout(8000);
  const connection = Client.connect(process.env.CHITTI_HF_SPACE || 'shivaraj07/chitti-ai', options());
  connection.then(value => { if (timeout.aborted) value.close(); }).catch(() => {});
  const interrupted = new Promise((_, reject) => timeout.addEventListener('abort', () => {
    client?.close(); reject(new Error('timeout'));
  }, { once: true }));
  try {
    client = await Promise.race([connection, interrupted]);
    const result = await Promise.race([client.predict('/health', []), interrupted]);
    return result.data?.[0];
  } finally { client?.close(); }
}
