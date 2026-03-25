# Agente 17 - PRD

## Stack
- Backend: FastAPI, Supabase PostgreSQL
- Frontend: React
- IA: OpenAI GPT-4o (tool-calling + RAG)
- WhatsApp: whatsapp-web.js + Chromium (porta 8085)

## Bugs Corrigidos (25/03/2026)
1. GuestView CSS faltante
2. Baileys v7/v6 incompativeis com ambiente Kubernetes
3. Numero BR 9o digito: banco salva +5531999394759, WhatsApp envia 553199394759
4. Auto-teste: mensagens proprias ignoradas por falta de normalizacao
5. "No LID for user": getNumberId falha para proprio numero - fix: skip verificacao
6. Envio para numeros sem WhatsApp: agora verifica antes e retorna erro claro
7. Deduplicacao de mensagens processadas

## Funcionalidades
- 10 tools IA (marketing via chat)
- WhatsApp: QR Code, envio, recebimento, resposta IA automatica
- Normalizacao de numero BR, verificacao WhatsApp, auto-teste
- Frontend: AuthScreen, Sidebar, DossierView, GuestView, ChatComponents, WhatsAppSetup

## Backlog
- P2: Enriquecimento web proativo
- P3: Dashboard marketing
- P3: Score de propensao
