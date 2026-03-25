# Agente 17 MLQT - PRD

## Original Problem Statement
Transformar o Agente 17 em ferramenta de inteligencia de mercado e marketing de elite para o 17o Mega Leilao Qualidade Total da RC Agropecuaria.

## Architecture
- **Frontend**: React 18 (7 component files) on port 3000
- **Backend**: FastAPI (Python) on port 8001
- **Database**: Supabase PostgreSQL with pgvector
- **AI**: OpenAI GPT-4o with function calling (streaming SSE)
- **Web Search**: Tavily API
- **WhatsApp**: Twilio WhatsApp API
- **Auth**: JWT + bcrypt

## Frontend Architecture (Refactored Mar 2026)
```
src/
  App.js (200 lines - main orchestrator)
  hooks/useStreamChat.js (133 lines - chat logic)
  components/
    DossierView.js (237 lines - buyer dossier)
    GuestView.js (170 lines - marketing guest + modal)
    Sidebar.js (127 lines - 3-tab sidebar)
    AuthScreen.js (58 lines - login/register)
    ChatComponents.js (54 lines - message bubbles)
```

## Current State (Mar 2026)
- 42 compradores com dossies validados (14a e 16a edicoes)
- Marketing tab com sistema de convidados WhatsApp
- WhatsApp testado e funcionando (mensagem enviada e lida)
- 44 memorias RAG limpas

## Features Implementadas
- [x] Chat streaming com GPT-4o + 6 tools
- [x] RAG com pgvector (44 memorias)
- [x] Dossie multi-edicao com lotes detalhados
- [x] Classificacao buyer_type: pessoa/fazenda/empresa
- [x] Upload de arquivos (PDF, XLSX, DOCX, TXT, CSV)
- [x] Export PDF (modelo multi-edicao)
- [x] Enriquecimento web (Tavily)
- [x] Autenticacao JWT
- [x] Conversas persistentes
- [x] Aba Marketing com sistema de convidados
- [x] Integracao WhatsApp via Twilio (testada com sucesso)
- [x] Conversa inteligente por IA com convidados
- [x] Dossie automatico de convidados
- [x] Webhook WhatsApp para receber respostas
- [x] Refatoracao App.js (1041 -> 200 linhas, 7 componentes)

## Backlog
- [ ] (P1) Configurar webhook Twilio no Console para receber respostas
- [ ] (P2) Analise comparativa visual entre edicoes
- [ ] (P2) Score de propensao de compra
- [ ] (P3) Dashboard de metricas do marketing

## Test Credentials
- rodrigo@rcagropecuaria.com / qualidade2025
- test@test.com / test

## Testing History
- Iteration 8: 14/14 backend 100%
- Iteration 9: 18/18 backend 100%
- Iteration 10: 15/15 backend 100% (Marketing/WhatsApp)
- Iteration 11: 15/15 backend 100% (Refactoring verification)
