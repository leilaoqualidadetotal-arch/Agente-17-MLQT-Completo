# Agente 17 MLQT - PRD

## Original Problem Statement
Transformar o Agente 17 em ferramenta de inteligencia de mercado e marketing de elite para o 17o Mega Leilao Qualidade Total da RC Agropecuaria.

## Architecture
- **Frontend**: React 18 on port 3000
- **Backend**: FastAPI (Python) on port 8001
- **Database**: Supabase PostgreSQL with pgvector
- **AI**: OpenAI GPT-4o with function calling (streaming)
- **Web Search**: Tavily API
- **Memory**: Supabase pgvector (text-embedding-3-small)
- **Auth**: JWT with bcrypt password hashing

## What's Been Implemented

### P0 - Core (ALL DONE)
- [x] Chat streaming com OpenAI GPT-4o
- [x] 6 Tools: searchWeb, getMarketTrends, generateBuyerDossier, saveMemory, recallMemory, updateBuyerDossier
- [x] Supabase pgvector memory (24 memorias do 16o leilao)
- [x] Premium UI (verde escuro + dourado)
- [x] RAG system functional

### P1 - Sidebar & Dossies (ALL DONE)
- [x] Historico de conversas persistente
- [x] Sidebar com abas Conversas + Compradores (20 perfis)
- [x] Dossie completo (identificacao, compras, potencial, evento, web, notas)
- [x] Enriquecimento web (Tavily)

### P1 - Novas Features (ALL DONE - Feb 2026)
- [x] **Upload de arquivos** no chat (PDF, XLSX, DOCX, TXT, CSV, MD) - extrai texto e envia ao agente
- [x] **Export de dossies em PDF** - ReportLab com layout profissional
- [x] **Auto-atualizacao de dossies** - tool updateBuyerDossier atualiza notas/secoes do comprador
- [x] **Autenticacao JWT** - Register/Login/Logout com bcrypt + JWT tokens

### API Endpoints
- GET /api/health
- POST /api/auth/register, POST /api/auth/login, GET /api/auth/me
- POST /api/chat (SSE streaming)
- POST /api/upload (multipart/form-data)
- GET /api/memories
- GET /api/profiles, GET /api/profiles/{id}, POST /api/profiles/{id}/enrich
- GET /api/profiles/{id}/pdf
- GET/POST/DELETE /api/conversations

### DB Tables
- auction_memories (pgvector), buyer_profiles, conversations, users

### Testing
- Iteration 5: Backend 17/17 (100%), Frontend 100%
- All previous iterations also 100%

## Remaining Backlog

### P2
- [ ] Integracao com WhatsApp
- [ ] Score de propensao de compra automatico
- [ ] Multi-idioma (ES, EN)

## Test Credentials
- rodrigo@rcagropecuaria.com / qualidade2025
