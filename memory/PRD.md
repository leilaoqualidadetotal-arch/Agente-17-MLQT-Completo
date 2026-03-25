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
6. updateBuyerDossier - CRIA ou atualiza dossie multi-edicao (suporta buyerType, destinationFarm)

### Features
- [x] Sidebar: Conversas persistentes + Compradores (34 perfis limpos)
- [x] Dossie multi-edicao: identidade consolidada, historico geral, tabs por edicao, lotes detalhados
- [x] Enriquecimento web (Tavily) com busca especial para fazendas/empresas
- [x] Upload de arquivos (PDF, XLSX, DOCX, TXT, CSV, MD)
- [x] Export de dossies em PDF (atualizado para modelo multi-edicao)
- [x] Auto-criacao de perfis para novos compradores
- [x] Auto-atualizacao de dossies com novas informacoes
- [x] Autenticacao JWT (register/login/logout)
- [x] Classificacao de compradores por tipo (pessoa/fazenda/empresa)
- [x] Avatares visuais diferenciados: circulo (pessoa), verde arredondado (fazenda), azul quadrado (empresa)
- [x] Tabela de lotes detalhada: Lote, Qtd, Raca, Sexo, Peso @, R$/@, Total, Origem

### Limpeza de Dados (Mar 2026)
- [x] Deletados 9 perfis incorretos (fazendas do RC, duplicatas)
- [x] 18 perfis reconstruidos com dados detalhados do 14o leilao
- [x] Fusao de duplicatas: Paulo de Tarso, Jose Otavio, Hugo Andreani
- [x] Pecuaria Retiro Velho fundido com Jaques Rodrigues
- [x] buyer_type definido para todos 34 perfis
- [x] PDF generation atualizado para modelo multi-edicao
- [x] Enrich endpoint atualizado para buscar proprietarios de fazendas/empresas

## Data Model - Buyer Profiles
```json
{
  "identity": {
    "full_name": "str",
    "aliases": ["str"],
    "companies": ["str"],
    "farms": ["str"],
    "destination_farms": ["str"],
    "buyer_type": "pessoa|fazenda|empresa",
    "city": "str",
    "state": "str",
    "segment": "str",
    "owner_name": "str (for fazenda/empresa type)"
  },
  "overall_history": {
    "editions_participated": [14, 16],
    "total_invested_all_time": 0,
    "total_lots_all_time": 0,
    "total_animals_all_time": 0,
    "recurrence_level": "baixo|medio|alto"
  },
  "editions": {
    "14": {
      "event_name": "str",
      "total_invested": 0,
      "total_lots": 0,
      "total_animals": 0,
      "preferred_breeds": ["str"],
      "lots": [
        {
          "lot_number": 1,
          "quantity": 70,
          "breed": "GUZONEL",
          "sex": "Macho",
          "weight_at": 6.44,
          "price_per_at": 480,
          "total_value": 33600,
          "origin_farm": "JEQUITAI"
        }
      ]
    }
  },
  "web_profile": {},
  "dossier_status": "incompleto|parcial|enriquecido|consolidado"
}
```

## Remaining Backlog
- [ ] (P1) Refatorar App.js em componentes menores (AuthScreen, DossierView, Sidebar)
- [ ] (P1) Enriquecimento web para fazendas/empresas (buscar proprietarios)
- [ ] (P2) Analise comparativa visual entre edicoes
- [ ] (P2) Score de propensao de compra automatico
- [ ] (P3) Integracao com WhatsApp
- [ ] (P3) Multi-idioma (ES, EN)

## Test Credentials
- rodrigo@rcagropecuaria.com / qualidade2025
- test@test.com / test

## Testing History
- Iteration 2: 11/11 backend, frontend 100%
- Iteration 3: 18/18 backend, frontend 100%
- Iteration 4: 24/24 backend, frontend 100%
- Iteration 5: 17/17 backend, frontend 100%
- Iteration 6: 22/22 (bug fix verified), frontend 100%
- Iteration 7: previous session tests
- Iteration 8: 14/14 backend + frontend 100% (cleanup verification)
