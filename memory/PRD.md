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

## Bugs Corrigidos
1. GuestView CSS faltante
2. Baileys incompativel -> migrado para whatsapp-web.js
3. Numero BR 9o digito normalizacao
4. "No LID for user" -> envio direto sem getNumberId
5. Loop infinito -> handler unico (message only)
6. Limpeza de dados de spam do Wando (45->4 msgs)
7. **[25/03/2026] Analise de dossie falhando para alguns convidados (P0)** - Prompt de IA melhorado com instrucoes detalhadas, system message e parsing JSON robusto
8. **[25/03/2026] Trigger de analise inconsistente (P1)** - Mudado de `len(guest_msgs) % 2 == 0` para rodar em TODA mensagem recebida do convidado (3 pontos no codigo)

## Convidados Ativos
- Roberth Naninne de Souza (em_conversa, 1 msg guest, dossie basico)
- Jaqueline (engajado, 5 msgs guest, dossie completo: pecuarista, 3000 cabecas, Nelore/Guzanel/Angus)
- Wando (qualificado, 4 msgs guest, nivel_interesse alto, bezerras Guzonel)

## Backlog
- P2: Melhorar fluidez da conversa IA WhatsApp
- P2: Enriquecimento web proativo
- P3: Dashboard marketing com metricas
- P3: Score de propensao a compra
- P3: Refatoracao server.py (2590 linhas -> modulos separados)
