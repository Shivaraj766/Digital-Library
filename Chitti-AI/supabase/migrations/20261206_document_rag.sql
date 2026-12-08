-- Chitti AI Phase 2: Private User Document Storage & pgvector RAG Schema
-- Run in Supabase SQL Editor or via `supabase db push`.

create extension if not exists vector;
create extension if not exists pgcrypto;

-- 1. Private user document storage bucket (10 MB limit)
insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values (
  'user-documents',
  'user-documents',
  false,
  10485760,
  array[
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'text/plain',
    'application/vnd.openxmlformats-officedocument.presentationml.presentation'
  ]
)
on conflict (id) do update
set public = false,
    file_size_limit = excluded.file_size_limit,
    allowed_mime_types = excluded.allowed_mime_types;

-- Storage RLS policies: users may only access files under `<user_id>/...`
drop policy if exists "Users read own private documents" on storage.objects;
create policy "Users read own private documents"
on storage.objects for select to authenticated
using (
  bucket_id = 'user-documents'
  and auth.uid()::text = (storage.foldername(name))[1]
);

drop policy if exists "Users upload own private documents" on storage.objects;
create policy "Users upload own private documents"
on storage.objects for insert to authenticated
with check (
  bucket_id = 'user-documents'
  and auth.uid()::text = (storage.foldername(name))[1]
);

drop policy if exists "Users delete own private documents" on storage.objects;
create policy "Users delete own private documents"
on storage.objects for delete to authenticated
using (
  bucket_id = 'user-documents'
  and auth.uid()::text = (storage.foldername(name))[1]
);

-- 2. Metadata table
create table if not exists public.ai_user_documents (
  id uuid primary key default gen_random_uuid(),
  user_id uuid not null references auth.users(id) on delete cascade,
  filename text not null,
  storage_path text not null,
  file_type text not null check (file_type in ('pdf', 'docx', 'txt', 'pptx')),
  mime_type text not null,
  file_size_bytes bigint not null check (file_size_bytes > 0),
  document_sha256 text not null,
  duplicate_of uuid references public.ai_user_documents(id) on delete set null,
  status text not null check (
    status in ('uploaded', 'extracting', 'chunking', 'embedding', 'indexing', 'ready', 'failed')
  ),
  progress_percent integer not null default 0 check (progress_percent >= 0 and progress_percent <= 100),
  stage text not null default 'uploaded',
  page_count integer not null default 0,
  chunk_count integer not null default 0,
  embed_model text,
  embed_dimension integer,
  error_code text,
  error_message text,
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),
  indexed_at timestamptz
);

create index if not exists idx_ai_user_documents_user_created
  on public.ai_user_documents (user_id, created_at desc);
create index if not exists idx_ai_user_documents_user_hash
  on public.ai_user_documents (user_id, document_sha256);

alter table public.ai_user_documents enable row level security;

drop policy if exists "Users manage own documents" on public.ai_user_documents;
create policy "Users manage own documents"
on public.ai_user_documents for all to authenticated
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

-- 3. Chunks & embeddings table (all-minilm:22m = 384 dimensions)
create table if not exists public.ai_user_document_chunks (
  id uuid primary key default gen_random_uuid(),
  document_id uuid not null references public.ai_user_documents(id) on delete cascade,
  user_id uuid not null references auth.users(id) on delete cascade,
  chunk_index integer not null,
  locator_type text not null check (locator_type in ('page', 'slide', 'section')),
  page_number integer,
  slide_number integer,
  section_id text,
  locator_label text not null,
  content text not null,
  content_sha256 text not null,
  token_count integer not null,
  embed_model text not null,
  embed_dimension integer not null default 384,
  embedding vector(384) not null,
  tsv tsvector generated always as (to_tsvector('english', content)) stored,
  created_at timestamptz not null default now(),
  unique (document_id, chunk_index)
);

create index if not exists idx_ai_user_document_chunks_user_doc
  on public.ai_user_document_chunks (user_id, document_id, chunk_index);
create index if not exists idx_ai_user_document_chunks_tsv
  on public.ai_user_document_chunks using gin (tsv);
create index if not exists idx_ai_user_document_chunks_embedding
  on public.ai_user_document_chunks using hnsw (embedding vector_cosine_ops);

alter table public.ai_user_document_chunks enable row level security;

drop policy if exists "Users manage own document chunks" on public.ai_user_document_chunks;
create policy "Users manage own document chunks"
on public.ai_user_document_chunks for all to authenticated
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

-- 4. Conversation-to-document selection table
create table if not exists public.ai_conversation_documents (
  conversation_id text not null,
  user_id uuid not null references auth.users(id) on delete cascade,
  document_id uuid not null references public.ai_user_documents(id) on delete cascade,
  created_at timestamptz not null default now(),
  primary key (conversation_id, user_id, document_id)
);

alter table public.ai_conversation_documents enable row level security;

drop policy if exists "Users manage own conversation documents" on public.ai_conversation_documents;
create policy "Users manage own conversation documents"
on public.ai_conversation_documents for all to authenticated
using (auth.uid() = user_id)
with check (auth.uid() = user_id);

-- 5. Hybrid semantic + keyword retrieval RPC with strict per-user isolation
create or replace function public.match_user_document_chunks(
  p_user_id uuid,
  p_document_ids uuid[],
  p_query_embedding vector(384),
  p_query_text text,
  p_match_count integer default 8
)
returns table (
  chunk_id uuid,
  document_id uuid,
  document_name text,
  chunk_index integer,
  locator_type text,
  page_number integer,
  slide_number integer,
  section_id text,
  locator_label text,
  content text,
  token_count integer,
  semantic_score double precision,
  keyword_score double precision,
  score double precision
)
language plpgsql
security invoker
as $$
declare
  v_effective_user uuid;
  v_role text;
begin
  v_effective_user := auth.uid();
  v_role := current_setting('request.jwt.claim.role', true);

  if v_effective_user is null then
    if v_role = 'service_role' and p_user_id is not null then
      v_effective_user := p_user_id;
    else
      return;
    end if;
  end if;

  return query
  with q as (
    select plainto_tsquery('english', coalesce(p_query_text, '')) as tsq
  )
  select
    c.id as chunk_id,
    c.document_id,
    d.filename as document_name,
    c.chunk_index,
    c.locator_type,
    c.page_number,
    c.slide_number,
    c.section_id,
    c.locator_label,
    c.content,
    c.token_count,
    greatest(0.0, 1.0 - (c.embedding <=> p_query_embedding))::double precision as semantic_score,
    least(1.0, coalesce(ts_rank_cd(c.tsv, q.tsq), 0.0))::double precision as keyword_score,
    (
      0.72 * greatest(0.0, 1.0 - (c.embedding <=> p_query_embedding))
      + 0.28 * least(1.0, coalesce(ts_rank_cd(c.tsv, q.tsq), 0.0))
    )::double precision as score
  from public.ai_user_document_chunks c
  inner join public.ai_user_documents d
    on d.id = c.document_id
   and d.user_id = c.user_id
  cross join q
  where c.user_id = v_effective_user
    and d.status = 'ready'
    and c.document_id = any(p_document_ids)
  order by score desc, c.chunk_index asc
  limit greatest(1, least(coalesce(p_match_count, 8), 32));
end;
$$;
