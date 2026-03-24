-- ============================================================
-- SCRIPT DE CONFIGURAÇÃO DE MEMÓRIA — AGENTE 17 MLQT
-- ============================================================

-- 1. Habilitar a extensão de vetores
create extension if not exists vector;

-- 2. Criar tabela de memórias do leilão
create table if not exists auction_memories (
  id uuid primary key default gen_random_uuid(),
  content text not null,
  embedding vector(1536), -- Para modelos OpenAI (text-embedding-3-small)
  metadata jsonb,
  created_at timestamp with time zone default now()
);

-- 3. Criar tabela de perfis de compradores (Dossiês salvos)
create table if not exists buyer_profiles (
  id uuid primary key default gen_random_uuid(),
  full_name text not null unique,
  dossier_data jsonb,
  last_search timestamp with time zone default now(),
  social_handles jsonb
);

-- 4. Habilitar RLS (Row Level Security) para segurança
alter table auction_memories enable row level security;
alter table buyer_profiles enable row level security;

-- Nota: Para uso em produção, configure as políticas de acesso no Dashboard do Supabase.
