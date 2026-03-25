# Agente 17 - PRD

## Stack
- Backend: FastAPI, Supabase PostgreSQL
- Frontend: React
- IA: OpenAI GPT-4o (tool-calling + RAG)
- WhatsApp: whatsapp-web.js + Chromium (porta 8085) - ESTAVEL
- SMS Fallback: Twilio SMS (+13185798625)

## Funcionalidades Completas
- Auth JWT, Chat IA streaming, RAG, Upload docs, Dossies multi-edicao
- 10 tools IA (incl. marketing: addGuest, listGuests, getDetails, sendMessage)
- WhatsApp via whatsapp-web.js com QR Code, webhook incoming, resposta IA automatica
- Frontend: AuthScreen, Sidebar, DossierView, GuestView, ChatComponents, WhatsAppSetup

## Historico de WhatsApp
1. Twilio WhatsApp Sandbox -> Exigia Facebook Business (rejeitado pelo usuario)
2. Twilio SMS -> Funcionou mas mensagens iam como SMS, nao WhatsApp
3. Baileys v7.0.0-rc.9 -> Bug: messages.upsert nao disparava (erro 440 loop)
4. Baileys v6.7.9 -> Erro 405 no WebSocket (bloqueio de rede Kubernetes)
5. whatsapp-web.js + Chromium -> FUNCIONANDO (usa browser completo, bypassa restricoes)

## Backlog
- P2: Enriquecimento web proativo
- P2: Analise comparativa entre edicoes
- P3: Dashboard marketing com metricas
- P3: Score de propensao de compra
