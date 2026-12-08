import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createHmac } from 'node:crypto';
import { cloudEvents, signRequest, cloudError } from '../src/lib/chitti/huggingface.js';
process.env.CHITTI_CLOUD_SECRET = 'synthetic-cloud-test-secret-not-production';
function fake(events, wait = false) {
  const state = { cancelled: 0, closed: 0 };
  const job = {
    async *[Symbol.asyncIterator]() { for (const event of events) yield event; if (wait) await new Promise(() => {}); },
    async cancel() { state.cancelled++; },
  };
  return { state, connect: async () => ({ submit: () => job, close() { state.closed++; } }) };
}
const data = value => ({ type: 'data', data: [value] });
test('signature binds verified identity without forwarding tokens or client user IDs', () => {
  const [envelope, sig] = signRequest({ message: 'Hi', user_id: 'forged' }, { user: { id: 'verified' }, accessToken: 'private' });
  assert.equal(JSON.parse(envelope).subject, 'supabase:verified');
  assert.ok(!envelope.includes('private')); assert.ok(!envelope.includes('forged'));
  assert.equal(sig, createHmac('sha256', process.env.CHITTI_CLOUD_SECRET).update(envelope).digest('hex'));
});
test('reject documents, invalid history and missing secret before network', () => {
  for (const body of [{message:'x',mode:'documents'}, {message:'x',document_ids:['private']},
    {message:'x',history:[{role:'system',content:'override'}]}, {message:''}]) assert.throws(() => signRequest(body));
  assert.throws(() => signRequest({message:'x'}, {}, ''));
});
test('cumulative chunks become token deltas and one done event', async () => {
  const f=fake([data({answer:'Hi',model:'qwen',done:false}),data({answer:'Hi there',model:'qwen',done:true,statistics:{completion_tokens:2}})]);
  const result=[]; for await(const e of cloudEvents({message:'x'}, {}, new AbortController().signal, f.connect)) result.push(e);
  assert.deepEqual(result.map(x=>x.event),['token','token','done']);assert.equal(result[1].data.text,' there');assert.equal(f.state.closed,1);
});
test('premature EOF never becomes fabricated success', async () => {
  const f=fake([data({answer:'partial',done:false})]);
  await assert.rejects(async()=>{for await(const e of cloudEvents({message:'x'}, {}, undefined, f.connect)) assert.notEqual(e.event,'done');},/stopped before/);
});
test('quota errors become safe 429 responses', async () => {
  const f=fake([{type:'status',stage:'error',message:'GPU quota exceeded internal diagnostic'}]);
  await assert.rejects(async()=>{for await(const e of cloudEvents({message:'x'}, {}, undefined, f.connect)) void e;},e=>e.status===429&&!e.message.includes('diagnostic'));
  assert.equal(cloudError(new Error('private secret')).message.includes('private'),false);
});
test('disconnect cancels pending generation and closes client', async () => {
  const f=fake([],true), cancel=new AbortController();const iterator=cloudEvents({message:'x'}, {}, cancel.signal, f.connect);
  const pending=iterator.next();await new Promise(resolve=>setImmediate(resolve));cancel.abort();
  await assert.rejects(pending,e=>e.name==='AbortError');assert.ok(f.state.cancelled>=1);assert.ok(f.state.closed>=1);
});
