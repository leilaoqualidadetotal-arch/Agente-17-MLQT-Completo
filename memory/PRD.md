# Agente 17 - PRD

## Stack
- Backend: FastAPI, Supabase PostgreSQL, OpenAI GPT-4o
- Frontend: React
- WhatsApp: whatsapp-web.js + Chromium (porta 8085)

## Bug Critico Corrigido (25/03/2026): Loop Infinito
- Causa: handler `message_create` com `fromMe: true` encaminhava mensagens
  enviadas pelo PROPRIO sistema ao webhook. Backend gerava resposta e enviava
  de volta, disparando novamente o handler -> LOOP INFINITO.
- Fix: REMOVIDO completamente o processamento de `fromMe` no `message_create`.
  Agora APENAS o evento `message` (incoming de outras pessoas) encaminha ao webhook.
  O `message_create` serve apenas para log.

## Todos os Bugs Corrigidos
1. GuestView CSS faltante
2. Baileys incompativel -> migrado para whatsapp-web.js
3. Numero BR 9o digito normalizacao
4. "No LID for user" -> envio direto sem getNumberId
5. Loop infinito -> handler unico (message only)
6. Limpeza de dados de spam do Wando (45->4 msgs)

## Convidados Ativos
- Roberth (em_conversa, 3 msgs)
- Jaqueline (engajado, 9 msgs)
- Wando (em_conversa, 4 msgs)

## Backlog
- P2: Enriquecimento web proativo
- P3: Dashboard marketing
- P3: Score de propensao
