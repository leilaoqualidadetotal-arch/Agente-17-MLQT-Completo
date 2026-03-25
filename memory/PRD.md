# Agente 17 MLQT - PRD

## Original Problem Statement
Transformar o Agente 17 em ferramenta de inteligencia de mercado e marketing de elite para o 17o Mega Leilao Qualidade Total da RC Agropecuaria.

## Architecture
- **Frontend**: React 18 on port 3000
- **Backend**: FastAPI (Python) on port 8001
- **Database**: Supabase PostgreSQL with pgvector
- **AI**: OpenAI GPT-4o with function calling (streaming SSE)
- **Web Search**: Tavily API
- **WhatsApp**: Twilio WhatsApp API (Trial account)
- **Auth**: JWT + bcrypt

## Current State (Mar 2026)
- 42 compradores com dossies validados (14a e 16a edicoes)
- Marketing tab com sistema de convidados WhatsApp
- 44 memorias RAG limpas e validadas

## Features Implementadas
- [x] Chat streaming com GPT-4o + 6 tools
- [x] RAG com pgvector
- [x] Dossie multi-edicao com lotes detalhados
- [x] Classificacao buyer_type: pessoa/fazenda/empresa
- [x] Upload de arquivos (PDF, XLSX, DOCX, TXT, CSV)
- [x] Export PDF (modelo multi-edicao)
- [x] Enriquecimento web (Tavily)
- [x] Autenticacao JWT
- [x] Conversas persistentes
- [x] **Aba Marketing com sistema de convidados**
- [x] **Integracao WhatsApp via Twilio**
- [x] **Conversa inteligente por IA (GPT-4o) com convidados**
- [x] **Dossie automatico de convidados (preenchido pelas respostas)**
- [x] **Webhook WhatsApp para receber respostas**
- [x] **Enriquecimento web de convidados**

## Marketing / WhatsApp System
### Fluxo:
1. Usuario cria convidado (nome + telefone)
2. Agente IA gera mensagem personalizada de convite
3. Mensagem enviada via Twilio WhatsApp
4. Convidado responde -> webhook recebe -> AI analisa e responde
5. A cada 2 respostas, sistema analisa conversa e atualiza dossie
6. Status evolui: novo -> convidado -> em_conversa -> engajado -> qualificado

### Endpoints:
- GET /api/marketing/guests - Lista convidados
- POST /api/marketing/guests - Cria convidado e envia convite
- GET /api/marketing/guests/{id} - Perfil completo
- DELETE /api/marketing/guests/{id} - Remove convidado
- POST /api/marketing/guests/{id}/send - Envia mensagem (IA ou manual)
- POST /api/marketing/guests/{id}/enrich - Pesquisa web
- POST /api/webhook/whatsapp - Webhook Twilio (recebe respostas)

### Configuracao Twilio:
- Account: Trial (precisa upgrade para producao)
- Webhook URL: {APP_URL}/api/webhook/whatsapp
- Sandbox: Destinatarios devem enviar "join [codigo]" para +14155238886

## Backlog
- [ ] (P1) Refatorar App.js em componentes menores
- [ ] (P1) Configurar Twilio Sandbox/Production para envio real
- [ ] (P2) Analise comparativa visual entre edicoes
- [ ] (P2) Score de propensao de compra
- [ ] (P3) Dashboard de metricas do marketing

## Test Credentials
- rodrigo@rcagropecuaria.com / qualidade2025
- test@test.com / test

## Testing History
- Iteration 8: 14/14 backend 100%, frontend 100%
- Iteration 9: 18/18 backend 100%, frontend 100%
- Iteration 10: 15/15 backend 100%, frontend 100% (Marketing/WhatsApp)
