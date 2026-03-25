# Agente 17 MLQT - PRD

## Original Problem Statement
Transformar o Agente 17 em ferramenta de inteligencia de mercado e marketing de elite para o 17o Mega Leilao Qualidade Total da RC Agropecuaria.

## Architecture
- **Frontend**: React 18 on port 3000
- **Backend**: FastAPI (Python) on port 8001
- **Database**: Supabase PostgreSQL with pgvector (tables: auction_memories, buyer_profiles, conversations, users)
- **AI**: OpenAI GPT-4o with function calling (streaming SSE)
- **Web Search**: Tavily API
- **Memory**: Supabase pgvector (text-embedding-3-small)
- **Auth**: JWT + bcrypt

## What's Been Implemented (ALL DONE)

### Core
- [x] Chat streaming com OpenAI GPT-4o + 6 tools
- [x] RAG com pgvector (28+ memorias do 14o e 16o leilao)
- [x] Premium UI (verde escuro + dourado)

### Tools do Agente
1. searchWeb - Pesquisa Tavily
2. getMarketTrends - Cotacoes do mercado pecuario
3. generateBuyerDossier - Dossie web + memoria
4. saveMemory - Salvar na memoria vetorial
5. recallMemory - Busca semantica na memoria
6. updateBuyerDossier - **CRIA ou atualiza** dossie de comprador automaticamente

### Features
- [x] Sidebar: Conversas persistentes + Compradores (22+ perfis)
- [x] Dossie completo: identificacao, compras, potencial, evento, web, notas
- [x] Enriquecimento web (Tavily)
- [x] Upload de arquivos (PDF, XLSX, DOCX, TXT, CSV, MD)
- [x] Export de dossies em PDF (ReportLab)
- [x] Auto-criacao de perfis para novos compradores
- [x] Auto-atualizacao de dossies com novas informacoes
- [x] Autenticacao JWT (register/login/logout)

### Bug Fix (Feb 2026)
- [x] updateBuyerDossier agora CRIA novos perfis automaticamente quando comprador nao existe
- [x] System prompt com REGRAS CRITICAS para processamento de todos compradores de arquivos
- [x] Novos compradores tambem salvos na memoria (auction_memories) para RAG

## Remaining Backlog (P2)
- [ ] Score de propensao de compra automatico
- [ ] Integracao com WhatsApp
- [ ] Multi-idioma (ES, EN)

## Test Credentials
- rodrigo@rcagropecuaria.com / qualidade2025

## Testing History
- Iteration 2: 11/11 backend, frontend 100%
- Iteration 3: 18/18 backend, frontend 100%
- Iteration 4: 24/24 backend, frontend 100%
- Iteration 5: 17/17 backend, frontend 100%
- Iteration 6: 22/22 (bug fix verified), frontend 100%
