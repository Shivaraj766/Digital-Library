import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { test } from 'node:test';
import { createContext, SourceTextModule, SyntheticModule } from 'node:vm';

const secret = 'synthetic-service-secret-for-tests-only-123456';
const session = { access_token: 'synthetic-signed-user-token', user: { id: 'untrusted-cookie-user' } };

// Run the actual server/route source with only Supabase and fetch replaced.
// No real credentials, cookies, remote services, or Next runtime are used here.
async function harness(options = {}) {
  const calls = [];
  const context = createContext({
    process: { env: options.env || { CHITTI_BACKEND_SHARED_SECRET: secret } },
    URL, Response, Request, Headers, FormData,
    fetch: async (url, init) => {
      calls.push({ url, ...init });
      return options.upstream || Response.json({ ok: true });
    },
  });
  const supabase = new SyntheticModule(['createClient', 'isSupabaseConfigured'], function () {
    this.setExport('isSupabaseConfigured', () => options.configured !== false);
    this.setExport('createClient', async () => ({ auth: {
      getSession: async () => ({ data: { session: 'session' in options ? options.session : session }, error: options.sessionError }),
      getUser: async (token) => {
        assert.equal(token, options.expectedToken || session.access_token);
        if (options.throwUser) throw new Error('Synthetic network failure');
        return { data: { user: options.user || { id: 'verified-user' } }, error: options.userError };
      },
    } }));
  }, { context });
  const serverOnly = new SyntheticModule([], () => {}, { context });
  const server = new SourceTextModule(await readFile(new URL('../src/lib/chitti/server.js', import.meta.url), 'utf8'), { context });
  await server.link((name) => {
    if (name === 'server-only') return serverOnly;
    if (name === '@/lib/supabase/server') return supabase;
    throw new Error(`Unexpected import: ${name}`);
  });
  await server.evaluate();
  return {
    calls,
    server: server.namespace,
    async route(path) {
      const route = new SourceTextModule(await readFile(new URL(`../src/app/api/chitti/${path}/route.js`, import.meta.url), 'utf8'), { context });
      await route.link((name) => {
        assert.equal(name, '@/lib/chitti/server');
        return server;
      });
      await route.evaluate();
      return route.namespace;
    },
  };
}

test('only the verified Supabase identity and exact verified token are forwarded', async () => {
  const { server } = await harness();
  const auth = await server.requireAuth();
  assert.equal(auth.user.id, 'verified-user');
  const headers = server.buildBackendAuthHeaders(auth);
  assert.equal(headers.Authorization, `Bearer ${session.access_token}`);
  assert.equal(headers['X-Chitti-User-Id'], 'verified-user');
  assert.equal(headers['X-Chitti-Internal-Secret'], secret);
});

test('bearer-only configuration retains authentication', async () => {
  const { server } = await harness({ env: {} });
  const headers = server.buildBackendAuthHeaders(await server.requireAuth());
  assert.equal(headers.Authorization, `Bearer ${session.access_token}`);
  assert.equal(headers['X-Chitti-User-Id'], undefined);
  assert.equal(headers['X-Chitti-Internal-Secret'], undefined);
});

for (const [name, options, status] of [
  ['missing session', { session: null }, 401],
  ['session error', { sessionError: new Error('Synthetic invalid cookie') }, 401],
  ['invalid token', { userError: { status: 401 } }, 401],
  ['Auth unavailable', { userError: { status: 503 } }, 503],
  ['network failure', { throwUser: true }, 503],
  ['missing configuration', { configured: false }, 503],
]) {
  test(`protected requests reject ${name}`, async () => {
    const { server } = await harness(options);
    assert.equal((await server.requireAuth()).errorResponse.status, status);
  });
}

test('shared secret validation never silently trims or forwards weak credentials', async () => {
  for (const value of ['short', `${secret} `, ' '.repeat(40)]) {
    const { server } = await harness({ env: { CHITTI_BACKEND_SHARED_SECRET: value } });
    assert.throws(() => server.buildBackendAuthHeaders({ user: { id: 'verified-user' }, accessToken: session.access_token }));
  }
});

test('a bare token or arbitrary user object cannot establish authenticated headers', async () => {
  const { server } = await harness();
  assert.throws(() => server.buildBackendAuthHeaders({ accessToken: session.access_token }));
  assert.throws(() => server.buildBackendAuthHeaders({ user: { id: 'verified-user' } }));
});

for (const path of ['chat', 'chat/stream']) {
  test(`${path} ignores browser-supplied identity and service headers`, async () => {
    const { route, calls } = await harness();
    const handler = await route(path);
    const request = new Request('http://localhost/api/chitti/chat', {
      method: 'POST', headers: { 'Content-Type': 'application/json', 'X-Chitti-User-Id': 'victim', 'X-Chitti-Internal-Secret': 'attacker' },
      body: JSON.stringify({ message: 'SYNTHETIC TEST', user_id: 'victim' }),
    });
    assert.equal((await handler.POST(request)).status, 200);
    assert.equal(calls.length, 1);
    assert.equal(calls[0].headers['X-Chitti-User-Id'], 'verified-user');
    assert.equal(calls[0].headers['X-Chitti-Internal-Secret'], secret);
    assert.equal(JSON.parse(calls[0].body).user_id, undefined);
  });

  test(`${path} does not downgrade an invalid session to public chat`, async () => {
    const { route, calls } = await harness({ userError: { status: 401 } });
    const handler = await route(path);
    const response = await handler.POST(new Request('http://localhost/api/chitti/chat', { method: 'POST', body: JSON.stringify({ message: 'SYNTHETIC TEST' }) }));
    assert.equal(response.status, 401);
    assert.equal(calls.length, 0);
  });
}

for (const [path, method] of [
  ['documents', 'GET'], ['documents/[id]', 'GET'], ['documents/[id]', 'DELETE'],
  ['documents/upload', 'POST'], ['documents/search', 'POST'],
]) {
  test(`${method} ${path} verifies the session before forwarding`, async () => {
    const { route, calls } = await harness({ session: null });
    const handler = await route(path);
    const response = await handler[method](new Request('http://localhost/api/chitti/documents'), { params: Promise.resolve({ id: 'test-document' }) });
    assert.equal(response.status, 401);
    assert.equal(calls.length, 0);
  });
}

test('JSON relay preserves overload retry information', async () => {
  const { server } = await harness();
  const response = await server.relayJsonResponse(Response.json({ error: { code: 'inference_busy' } }, { status: 429, headers: { 'Retry-After': '1' } }));
  assert.equal(response.status, 429);
  assert.equal(response.headers.get('retry-after'), '1');
});

for (const path of ['chat', 'chat/stream']) {
  test(`${path} validates the supplied mobile token even without cookies`, async () => {
    const { route, calls } = await harness({ session: null, expectedToken: 'mobile-test-token' });
    const handler = await route(path);
    const response = await handler.POST(new Request('http://localhost/api/chitti/chat', {
      method: 'POST', headers: { Authorization: 'Bearer mobile-test-token' },
      body: JSON.stringify({ message: 'SYNTHETIC TEST', user_id: 'victim' }),
    }));
    assert.equal(response.status, 200);
    assert.equal(calls[0].headers.Authorization, 'Bearer mobile-test-token');
    assert.equal(calls[0].headers['X-Chitti-User-Id'], 'verified-user');
  });
}
for (const value of ['Basic invalid', 'Bearer', 'Bearer two tokens', 'Bearer ' + 'x'.repeat(8193)]) {
  test('malformed bearer does not fall back to a valid cookie: ' + value.slice(0, 24), async () => {
    const { server } = await harness();
    const result = await server.getOptionalAuth(new Request('http://localhost', { headers: { Authorization: value } }));
    assert.equal(result.errorResponse.status, 401);
  });
}
test('expired mobile bearer does not fall back to cookie session', async () => {
  const { server } = await harness({ expectedToken: 'expired-token', userError: { status: 401 } });
  const result = await server.requireAuth(new Request('http://localhost', { headers: { Authorization: 'Bearer expired-token' } }));
  assert.equal(result.errorResponse.status, 401);
});


test('explicit credentials fail closed when verification is not configured', async () => {
  const { server } = await harness({ configured: false });
  const result = await server.getOptionalAuth(new Request('http://localhost', { headers: { Authorization: 'Bearer unverifiable-token' } }));
  assert.equal(result.errorResponse.status, 503);
});

for (const [path, method] of [['documents', 'GET'], ['documents/[id]', 'GET'], ['documents/[id]', 'DELETE'], ['documents/search', 'POST'], ['documents/upload', 'POST']]) {
  test(`${method} ${path} accepts verified mobile credentials without cookies`, async () => {
    const { route, calls } = await harness({ session: null, expectedToken: 'mobile-doc-token' });
    const handler = await route(path);
    let body;
    if (path === 'documents/search') body = JSON.stringify({ query: 'Synthetic fixture', document_ids: ['fixture-doc'] });
    if (path === 'documents/upload') {
      body = new FormData();
      body.set('file', new Blob(['Synthetic document test fixture'], { type: 'text/plain' }), 'fixture.txt');
    }
    const request = new Request('http://localhost/api/chitti/documents', { method, headers: { Authorization: 'Bearer mobile-doc-token' }, ...(body ? { body } : {}) });
    request.nextUrl = new URL(request.url);
    const response = await handler[method](request, { params: Promise.resolve({ id: 'fixture-doc' }) });
    assert.equal(response.status, 200);
    assert.equal(calls[0].headers.Authorization, 'Bearer mobile-doc-token');
    assert.equal(calls[0].headers['X-Chitti-User-Id'], 'verified-user');
  });
}
