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

## What's Been Implemented (Jan 2026)
### Backend (server.py)
- FastAPI app com chat endpoint (SSE streaming)
- OpenAI GPT-4o com function calling (5 tools)
- Tavily API integration para pesquisa web
- Supabase pgvector para memoria semantica
- Endpoints: /api/health, /api/chat, /api/memories, /api/profiles
- Auto-setup do banco de dados no startup

### Frontend (App.js)
- Chat interface premium com tema verde escuro/dourado
- Custom useStreamChat hook para streaming SSE
- ReactMarkdown com remark-gfm para tabelas e formatacao rica
- Indicadores animados de tool execution (searchWeb, getMarketTrends, etc.)
- Suggestion chips para inicio rapido
- Botao Nova Conversa
- Responsivo para mobile

### Testing
- All backend tests passed (100%)
- All frontend tests passed (100%)
- Live integrations working: OpenAI, Tavily, Supabase pgvector

## Prioritized Backlog
### P0 (Critical) - DONE
- [x] Chat streaming com OpenAI
- [x] Tool calling (search, market, dossier, memory)
- [x] Supabase pgvector memory
- [x] Premium UI

### P1 (Important)
- [ ] Historico de conversas persistente
- [ ] Dashboard de perfis de compradores salvos
- [ ] Export de dossies em PDF
- [ ] Autenticacao de usuarios

### P2 (Nice to Have)
- [ ] Graficos de tendencias de mercado (Recharts)
- [ ] Notificacoes push para mudancas de preco
- [ ] Integracao com WhatsApp
- [ ] Multi-idioma (ES, EN)

## Next Tasks
1. Adicionar persistencia de historico de conversas
2. Dashboard lateral com perfis de compradores salvos
3. Melhorar formatacao de dossies com cards estilizados
4. Adicionar graficos de mercado com Recharts
