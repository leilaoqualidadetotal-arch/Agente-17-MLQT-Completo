# Agente 17 - PRD

## Stack
- Backend: FastAPI, Supabase PostgreSQL, OpenAI GPT-4o
- Frontend: React
- WhatsApp: whatsapp-web.js + Chromium (porta 8085)

## Funcionalidades Implementadas
- Autenticacao (login/logout)
- Chat principal com IA (GPT-4o) e tool-calling
- Sidebar com tabs: Conversas, Compradores, Marketing
- Marketing module: convidar guests via WhatsApp, conversa automatica com IA
- Dossie automatico: analise de conversa WhatsApp para construir perfil do convidado
- WhatsApp QR code scanning para conectar telefone
- Ferramentas de chat: addMarketingGuest, listMarketingGuests, getGuestDetails, sendGuestMessage
- Endpoint de re-analise: POST /api/marketing/guests/reanalyze
- Resolucao de LID (Linked ID) do WhatsApp para identificar remetentes

## Bugs Corrigidos
1. GuestView CSS faltante
2. Baileys incompativel -> migrado para whatsapp-web.js
3. Numero BR 9o digito normalizacao
4. "No LID for user" -> envio direto sem getNumberId
5. Loop infinito -> handler unico (message only)
6. Limpeza de dados de spam do Wando (45->4 msgs)
7. [25/03/2026] Analise de dossie falhando para alguns convidados (P0) - Prompt melhorado
8. [25/03/2026] Trigger de analise inconsistente (P1) - Roda em toda msg recebida
9. [25/03/2026] WhatsApp LID nao reconhecido (P0) - Joanes nao recebia resposta porque WhatsApp enviava ID interno (LID) em vez de numero de telefone. Fix: resolucao de LID via getContact(), mapeamento local LID->phone, e busca por pushName como fallback no backend

## Convidados Ativos
- Joanes Jorge do Passos Dias (em_conversa, 2 msgs guest, Bocaiuva, 600 cabecas, Nelore/Guzera)
- Roberth Naninne de Souza (em_conversa, 2 msgs guest, dossie basico)
- Wando (qualificado, 4 msgs guest, nivel_interesse alto, bezerras Guzonel)
- Jaqueline (engajado, 5 msgs guest, 3000 cabecas, Nelore/Guzanel/Angus)

## Backlog
- P2: Melhorar fluidez da conversa IA WhatsApp
- P2: Enriquecimento web proativo
- P3: Dashboard marketing com metricas
- P3: Score de propensao a compra
- P3: Refatoracao server.py (2647 linhas -> modulos separados)
