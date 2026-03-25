# Agente 17 MLQT - PRD (Product Requirements Document)

## Original Problem Statement
Transformar o Agente 17 (assistente de chat para o 17o Mega Leilao Qualidade Total da RC Agropecuaria) em uma ferramenta de inteligencia de mercado e marketing de elite, capaz de pesquisar perfis de compradores, monitorar precos do mercado pecuario em tempo real, e lembrar interacoes passadas.

## Architecture
- **Frontend**: React 18 (create-react-app) on port 3000
- **Backend**: FastAPI (Python) on port 8001
- **Database**: Supabase PostgreSQL with pgvector extension
- **AI**: OpenAI GPT-4o with function calling (streaming)
- **Web Search**: Tavily API
- **Memory**: Supabase pgvector for semantic search (text-embedding-3-small)

## User Personas
1. **Equipe Comercial RC Agropecuaria** - Usa o agente para gerar dossies de compradores e entender o mercado
2. **Compradores/Pecuaristas** - Interagem com o agente para informacoes sobre o leilao e mercado
3. **Rodrigo Canabrava (Organizador)** - Supervisiona a inteligencia de mercado e marketing

## Core Requirements
- Chat com streaming em tempo real
- 5 Tools do agente: searchWeb, getMarketTrends, generateBuyerDossier, saveMemory, recallMemory
- Memoria de longo prazo com busca semantica (pgvector)
- Interface premium (verde escuro + dourado) representando a marca RC Agropecuaria
- Indicadores visuais de execucao de ferramentas
- Markdown rendering para tabelas, listas e formatacao rica

## What's Been Implemented

### Backend (server.py)
- FastAPI app com chat endpoint (SSE streaming)
- OpenAI GPT-4o com function calling (5 tools)
- Tavily API integration para pesquisa web
- Supabase pgvector para memoria semantica
- Endpoints: /api/health, /api/chat, /api/memories, /api/profiles
- Conversation CRUD: /api/conversations (GET, POST), /api/conversations/{id} (GET, DELETE)
- Auto-setup do banco de dados no startup (3 tables: auction_memories, buyer_profiles, conversations)

### Frontend (App.js + index.css)
- Chat interface premium com tema verde escuro/dourado
- Custom useStreamChat hook para streaming SSE
- ReactMarkdown com remark-gfm para tabelas e formatacao rica
- Indicadores animados de tool execution
- Suggestion chips para inicio rapido
- **Sidebar com duas abas: Conversas e Compradores**
- **Historico de conversas persistente (auto-save apos resposta)**
- **Dashboard de compradores pesquisados com avatares**
- Botao Nova Conversa no header e sidebar
- Toggle button para abrir/fechar sidebar
- Responsivo para mobile e desktop

### Data Ingestion (seed_memory.py) - DONE Feb 2026
- 24 memorias do 16o Leilao carregadas no Supabase pgvector
- Similaridade threshold otimizado para 0.15 com limit 10 resultados

### Testing
- Iteration 2: Backend 100% (11/11), Frontend 100%
- Iteration 3: Backend 100% (18/18), Frontend 100% (sidebar, conversations, buyers all passing)

## Prioritized Backlog

### P0 (Critical) - ALL DONE
- [x] Chat streaming com OpenAI
- [x] Tool calling (search, market, dossier, memory)
- [x] Supabase pgvector memory
- [x] Premium UI
- [x] Data ingestion do 16o leilao (24 memorias)
- [x] RAG system functional and tested

### P1 (Important) - ALL DONE
- [x] Historico de conversas persistente (sidebar + Supabase)
- [x] Dashboard de perfis de compradores salvos (sidebar tab)
- [x] Melhor exibicao com sidebar UI premium

### P1 (Remaining)
- [ ] Export de dossies em PDF
- [ ] Autenticacao de usuarios

### P2 (Nice to Have)
- [ ] Graficos de tendencias de mercado (Recharts)
- [ ] Notificacoes push para mudancas de preco
- [ ] Integracao com WhatsApp
- [ ] Multi-idioma (ES, EN)

## Next Tasks
1. Export de dossies em PDF
2. Autenticacao de usuarios
3. Graficos de tendencias de mercado (Recharts)
