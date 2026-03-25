# Agente 17 - PRD

## Stack
- Backend: FastAPI, Supabase PostgreSQL
- Frontend: React
- IA: OpenAI GPT-4o (tool-calling + RAG)
- WhatsApp: whatsapp-web.js + Chromium (porta 8085)
- SMS Fallback: Twilio SMS (+13185798625)

## Funcionalidades Completas
- Auth JWT, Chat IA streaming, RAG, Upload docs, Dossies multi-edicao
- 10 tools IA (incl. marketing: addGuest, listGuests, getDetails, sendMessage)
- WhatsApp via whatsapp-web.js com QR Code, webhook incoming, resposta IA automatica
- Normalizacao de numero BR (9o digito) para match de convidados
- Frontend: AuthScreen, Sidebar, DossierView, GuestView, ChatComponents, WhatsAppSetup

## Bugs Corrigidos (25/03/2026)
1. GuestView nao renderizava (CSS faltante)
2. Baileys v7 messages.upsert nao disparava
3. Baileys v6 erro 405 WebSocket (bloqueio Kubernetes)
4. WhatsApp nao recebia respostas: DOIS bugs
   a. Numero BR com 9o digito diferente no banco vs WhatsApp
   b. Auto-teste (usuario testando com proprio numero) nao processado
5. Fix: normalizacao fuzzy de numero + message_create handler para auto-teste

## Backlog
- P2: Enriquecimento web proativo
- P2: Analise comparativa entre edicoes
- P3: Dashboard marketing
- P3: Score de propensao
