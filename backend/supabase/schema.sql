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

-- Indexes for performance and RLS
create index if not exists idx_conversations_user_id on public.conversations (user_id);
create index if not exists idx_messages_conversation_id on public.messages (conversation_id);
create index if not exists idx_messages_user_id on public.messages (user_id);

-- Row Level Security: users can only access their own rows
alter table public.conversations enable row level security;
alter table public.messages enable row level security;

-- RLS policies: user can only see/modify their own data
create policy if not exists "Users can insert own conversations"
    on public.conversations for insert with check (auth.uid() = user_id);

create policy if not exists "Users can select own conversations"
    on public.conversations for select using (auth.uid() = user_id);

create policy if not exists "Users can update own conversations"
    on public.conversations for update using (auth.uid() = user_id);

create policy if not exists "Users can delete own conversations"
    on public.conversations for delete using (auth.uid() = user_id);

create policy if not exists "Users can insert own messages"
    on public.messages for insert with check (auth.uid() = user_id);

create policy if not exists "Users can select own messages"
    on public.messages for select using (auth.uid() = user_id);

create policy if not exists "Users can delete own messages"
    on public.messages for delete using (auth.uid() = user_id);