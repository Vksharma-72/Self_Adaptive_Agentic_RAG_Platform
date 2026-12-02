-- Supabase schema for Self+Web RAG chat history
-- Conversations table: one per user session/conversation
create table if not exists public.conversations (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users on delete cascade,
    title text not null,
    created_at timestamptz default now()
);

-- Messages table: chat messages within a conversation
create table if not exists public.messages (
    id uuid primary key default gen_random_uuid(),
    conversation_id uuid not null references conversations on delete cascade,
    user_id uuid not null references auth.users on delete cascade,
    role text not null check (role in ('user', 'assistant')),
    content text not null,
    sources jsonb default '[]'::jsonb,
    created_at timestamptz default now()
);

-- Documents table: tracks user-uploaded documents for RAG
create table if not exists public.documents (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users on delete cascade,
    filename text not null,
    original_filename text not null,
    status text not null default 'processing', -- processing, ready, failed
    page_count integer default 0,
    chunk_count integer default 0,
    doc_id text not null, -- Qdrant doc_id
    scope text not null default 'user',
    created_at timestamptz default now()
);

-- Profiles table: extended user details collected at signup
create table if not exists public.profiles (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users on delete cascade unique,
    user_name text,
    user_age integer,
    user_profession text,
    purpose text,
    created_at timestamptz default now(),
    updated_at timestamptz default now()
);

-- Indexes for performance and RLS
create index if not exists idx_conversations_user_id on public.conversations (user_id);
create index if not exists idx_messages_conversation_id on public.messages (conversation_id);
create index if not exists idx_messages_user_id on public.messages (user_id);
create index if not exists idx_documents_user_id on public.documents (user_id);
create index if not exists idx_documents_doc_id on public.documents (doc_id);
create index if not exists idx_profiles_user_id on public.profiles (user_id);

-- Row Level Security: users can only access their own rows
alter table public.conversations enable row level security;
alter table public.messages enable row level security;
alter table public.documents enable row level security;

-- RLS policies: user can only see/modify their own data
-- Using DO blocks because CREATE POLICY IF NOT EXISTS is not supported
-- in all PostgreSQL versions.

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'conversations'
          and policyname = 'Users can insert own conversations'
    ) then
        create policy "Users can insert own conversations"
            on public.conversations for insert with check (auth.uid() = user_id);
    end if;
end
$$;

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'conversations'
          and policyname = 'Users can select own conversations'
    ) then
        create policy "Users can select own conversations"
            on public.conversations for select using (auth.uid() = user_id);
    end if;
end
$$;

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'conversations'
          and policyname = 'Users can update own conversations'
    ) then
        create policy "Users can update own conversations"
            on public.conversations for update using (auth.uid() = user_id);
    end if;
end
$$;

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'conversations'
          and policyname = 'Users can delete own conversations'
    ) then
        create policy "Users can delete own conversations"
            on public.conversations for delete using (auth.uid() = user_id);
    end if;
end
$$;

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'messages'
          and policyname = 'Users can insert own messages'
    ) then
        create policy "Users can insert own messages"
            on public.messages for insert with check (auth.uid() = user_id);
    end if;
end
$$;

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'messages'
          and policyname = 'Users can select own messages'
    ) then
        create policy "Users can select own messages"
            on public.messages for select using (auth.uid() = user_id);
    end if;
end
$$;

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'messages'
          and policyname = 'Users can delete own messages'
    ) then
        create policy "Users can delete own messages"
            on public.messages for delete using (auth.uid() = user_id);
    end if;
end
$$;

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'documents'
          and policyname = 'Users can insert own documents'
    ) then
        create policy "Users can insert own documents"
            on public.documents for insert with check (auth.uid() = user_id);
    end if;
end
$$;

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'documents'
          and policyname = 'Users can select own documents'
    ) then
        create policy "Users can select own documents"
            on public.documents for select using (auth.uid() = user_id);
    end if;
end
$$;

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'documents'
          and policyname = 'Users can update own documents'
    ) then
        create policy "Users can update own documents"
            on public.documents for update using (auth.uid() = user_id);
    end if;
end
$$;

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'documents'
          and policyname = 'Users can delete own documents'
    ) then
        create policy "Users can delete own documents"
            on public.documents for delete using (auth.uid() = user_id);
    end if;
end
$$;

-- Profiles RLS policies
do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'profiles'
          and policyname = 'Users can insert own profile'
    ) then
        create policy "Users can insert own profile"
            on public.profiles for insert with check (auth.uid() = user_id);
    end if;
end
$$;

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'profiles'
          and policyname = 'Users can select own profile'
    ) then
        create policy "Users can select own profile"
            on public.profiles for select using (auth.uid() = user_id);
    end if;
end
$$;

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'profiles'
          and policyname = 'Users can update own profile'
    ) then
        create policy "Users can update own profile"
            on public.profiles for update using (auth.uid() = user_id);
    end if;
end
$$;

do $$
begin
    if not exists (
        select 1 from pg_policies
        where schemaname = 'public'
          and tablename = 'profiles'
          and policyname = 'Users can delete own profile'
    ) then
        create policy "Users can delete own profile"
            on public.profiles for delete using (auth.uid() = user_id);
    end if;
end
$$;
