# Agente 17 - PRD

## Stack
- Backend: FastAPI, Supabase PostgreSQL
- Frontend: React
- IA: OpenAI GPT-4o (tool-calling + RAG)
- WhatsApp: whatsapp-web.js + Chromium (porta 8085)

## Bugs Corrigidos (25/03/2026)
1. GuestView CSS faltante
2. Baileys incompativel com Kubernetes
3. Numero BR 9o digito: normalizacao fuzzy no webhook
4. "No LID for user": removido getNumberId, envio direto com fallback de formato
5. Auto-teste: msg.to era LID interno, fix: usar chat.id.user para resolver numero real
6. Envio tenta ambos formatos BR (com/sem 9o digito) automaticamente
7. Deduplicacao de mensagens

## Status Producao
- WhatsApp conectado (Roberth, +553199394759)
- 3 convidados ativos: Roberth (em_conversa), Jaqueline (engajado), Wando (engajado)
- Conversas IA automaticas funcionando

## Backlog
- P2: Enriquecimento web proativo
- P3: Dashboard marketing
- P3: Score de propensao
