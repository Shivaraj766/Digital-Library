import 'server-only';
import { cloudEvents, cloudError } from './huggingface';
import { getSyllabusStore } from '@/lib/syllabus-store';

// Catalogue retrieval remains on the trusted gateway. Never accept client-supplied context text.
export function libraryEvidence(payload) {
  const terms = `${payload.message} ${payload.library_context?.subject || ''}`.toLowerCase().match(/[a-z0-9]{3,}/g) || [];
  const filter = payload.library_context || {};
  const rows = [];
  const tree = getSyllabusStore().data;
  for (const [regulation, universities] of Object.entries(tree || {}))
    for (const [university, branches] of Object.entries(universities || {}))
      for (const [branch, years] of Object.entries(branches || {}))
        for (const [year, semesters] of Object.entries(years || {}))
          for (const [semester, value] of Object.entries(semesters || {})) {
            const scope = { regulation, university, branch, year, semester };
            if (Object.entries(scope).some(([k, v]) => filter[k] && String(filter[k]).toLowerCase() !== v.toLowerCase())) continue;
            for (const subject of value.subjects || []) {
              const name = subject.name || subject.subjectName || '';
              const record = JSON.stringify({ ...scope, subject: name, units: subject.unitNames });
              const score = terms.filter(term => record.toLowerCase().includes(term)).length;
              if (score) rows.push({ score, record });
            }
          }
  rows.sort((a, b) => b.score - a.score);
  const selected = []; let length = 0;
  for (const { record } of rows.slice(0, 3)) {
    if (length + record.length > 2400) continue;
    selected.push(record); length += record.length;
  }
  return selected.join('\n') || 'No matching catalogue evidence was found. Ask for the university, regulation, branch and subject; do not invent syllabus details.';
}

function failure(error) {
  const safe = cloudError(error);
  return Response.json({ error: { code: safe.code, message: safe.message } }, {
    status: safe.status, headers: { 'Cache-Control': 'no-store', ...(safe.status === 429 ? { 'Retry-After': '60' } : {}) },
  });
}

export async function cloudChat(request, payload, auth, streaming) {
  const cancelled = new AbortController();
  const signal = AbortSignal.any([request.signal, cancelled.signal, AbortSignal.timeout(150000)]);
  let iterator;
  try {
    const body = { ...payload, context: payload.mode === 'library' ? libraryEvidence(payload) : '' };
    iterator = cloudEvents(body, auth, signal);
    const first = await iterator.next();
    if (!streaming) {
      let answer = '', final = {};
      const consume = value => { if (value.event === 'token') answer += value.data.text; if (value.event === 'done') final = value.data; };
      if (!first.done) consume(first.value);
      for await (const event of iterator) consume(event);
      return Response.json({ answer, ...final, mode: payload.mode || 'general', citations: [] }, { headers: { 'Cache-Control': 'no-store' } });
    }
    const encoder = new TextEncoder(); let pending = first;
    const stream = new ReadableStream({
      async pull(controller) {
        try {
          const next = pending || await iterator.next(); pending = null;
          if (next.done) { controller.close(); return; }
          controller.enqueue(encoder.encode(`event: ${next.value.event}\ndata: ${JSON.stringify(next.value.data)}\n\n`));
        } catch (error) {
          if (!signal.aborted) {
            const safe = cloudError(error);
            controller.enqueue(encoder.encode(`event: error\ndata: ${JSON.stringify({ error: { code: safe.code, message: safe.message } })}\n\n`));
          }
          controller.close();
        }
      },
      async cancel() { cancelled.abort(); await iterator.return(); },
    });
    return new Response(stream, { headers: { 'Content-Type': 'text/event-stream; charset=utf-8',
      'Cache-Control': 'no-cache, no-transform', 'X-Accel-Buffering': 'no' } });
  } catch (error) {
    await iterator?.return();
    if (request.signal.aborted) return new Response(null, { status: 499 });
    return failure(error);
  }
}
