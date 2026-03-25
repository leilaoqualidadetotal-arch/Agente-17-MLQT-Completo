# Agente 17 - PRD

## Stack
- Backend: FastAPI, Supabase PostgreSQL
- Frontend: React
- IA: OpenAI GPT-4o (tool-calling + RAG)
- WhatsApp: Baileys (@whiskeysockets/baileys 7.0.0-rc.9) - porta 8085
- SMS Fallback: Twilio SMS (+13185798625)

## Funcionalidades Completas
- Auth JWT, Chat IA streaming, RAG, Upload docs, Dossies multi-edicao
- 10 tools IA (incl. marketing: addGuest, listGuests, getDetails, sendMessage)
- WhatsApp via Baileys com QR Code, webhook incoming, resposta IA automatica
- Analise automatica de dossie a cada 2 respostas do convidado
- Frontend: AuthScreen, Sidebar, DossierView, GuestView, ChatComponents, WhatsAppSetup

## Bug Corrigido (25/03/2026)
- Baileys error 440 causava loop infinito de reconexao
- Fix: delay 30s antes de reconectar, fetchLatestWaWebVersion, startLock
- Webhook incoming testado e confirmado funcionando (IA gera respostas)

## Backlog
- P2: Enriquecimento web proativo
- P2: Analise comparativa entre edicoes
- P3: Dashboard marketing com metricas
- P3: Score de propensao de compra
