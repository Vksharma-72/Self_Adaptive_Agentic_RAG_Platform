-- Migration: documents table for user-uploaded files
create table if not exists public.documents (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users on delete cascade,
    filename text not null,
    file_type text not null,
    size_bytes int not null,
    page_count int not null default 0,
    chunk_count int not null default 0,
    status text not null check (status in ('processing','ready','failed')),
    error text,
    created_at timestamptz not null default now()
);

-- Row Level Security: users can only access their own rows
alter table public.documents enable row level security;

-- Policy: users can only select their own documents
create policy if not exists "Users can select own documents"
    on public.documents for select
    using (auth.uid() = user_id);

-- Policy: users can insert their own documents
create policy if not exists "Users can insert own documents"
    on public.documents for insert
    with check (auth.uid() = user_id);

-- Policy: users can update their own documents
create policy if not exists "Users can update own documents"
    on public.documents for update
    using (auth.uid() = user_id);

-- Policy: users can delete their own documents
create policy if not exists "Users can delete own documents"
    on public.documents for delete
    using (auth.uid() = user_id);