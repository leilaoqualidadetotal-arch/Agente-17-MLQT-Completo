# Agente 17 MLQT - PRD (Product Requirements Document)

## Original Problem Statement
Transformar o Agente 17 em ferramenta de inteligencia de mercado e marketing de elite para o 17o Mega Leilao Qualidade Total da RC Agropecuaria. Capacidades: pesquisar perfis de compradores, monitorar mercado pecuario, lembrar interacoes passadas, gerar dossies completos.

## Architecture
- **Frontend**: React 18 on port 3000
- **Backend**: FastAPI (Python) on port 8001
- **Database**: Supabase PostgreSQL with pgvector
- **AI**: OpenAI GPT-4o with function calling (streaming)
- **Web Search**: Tavily API
- **Memory**: Supabase pgvector (text-embedding-3-small)

## What's Been Implemented

### P0 - Core (ALL DONE)
- [x] Chat streaming com OpenAI GPT-4o
- [x] 5 Tools: searchWeb, getMarketTrends, generateBuyerDossier, saveMemory, recallMemory
- [x] Supabase pgvector memory (24 memorias do 16o leilao)
- [x] Premium UI (verde escuro + dourado)
- [x] RAG system functional

### P1 - Conversation & Sidebar (ALL DONE)
- [x] Historico de conversas persistente (auto-save Supabase)
- [x] Sidebar com abas Conversas + Compradores
- [x] CRUD completo de conversas

### P1 - Sistema de Dossies (ALL DONE - Feb 2026)
- [x] 20 compradores pre-populados do 16o leilao (seed_buyers.py)
- [x] Dossie completo por comprador com secoes:
  - Identificacao (empresas, fazendas, localizacao)
  - Historico de Compras (stats + tabela detalhada de lotes)
  - Analise de Potencial (tipo, tendencia, capacidade, notas)
  - Envolvimento com Evento (edicoes, premiacoes, fidelidade)
  - Presenca Digital (enriquecimento web sob demanda via Tavily)
  - Observacoes
- [x] Enriquecimento web sob demanda (Tavily search + memoria interna)
- [x] Sidebar ordenada por valor investido
- [x] Navegacao dossie <-> chat

### API Endpoints
- GET /api/health
- POST /api/chat (SSE streaming)
- GET /api/memories
- GET /api/profiles (20 buyers, sorted by total_invested)
- GET /api/profiles/{id} (full dossier)
- POST /api/profiles/{id}/enrich (web enrichment)
- GET /api/conversations
- GET /api/conversations/{id}
- POST /api/conversations
- DELETE /api/conversations/{id}

### Testing
- Iteration 4: Backend 24/24 (100%), Frontend 100%

## Remaining Backlog

### P1
- [ ] Export de dossies em PDF
- [ ] Autenticacao de usuarios

### P2
- [ ] Graficos de tendencias de mercado (Recharts)
- [ ] Notificacoes push para mudancas de preco
- [ ] Integracao com WhatsApp
- [ ] Multi-idioma (ES, EN)
