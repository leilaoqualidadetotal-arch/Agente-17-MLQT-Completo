# Agente 17 MLQT - PRD

## Original Problem Statement
Transformar o Agente 17 em ferramenta de inteligencia de mercado e marketing de elite para o 17o Mega Leilao Qualidade Total da RC Agropecuaria. Sistema de dossies automaticos, cumulativos e multi-edicao.

## Architecture
- **Frontend**: React 18 on port 3000
- **Backend**: FastAPI (Python) on port 8001
- **Database**: Supabase PostgreSQL with pgvector
- **AI**: OpenAI GPT-4o with function calling (streaming SSE)
- **Web Search**: Tavily API
- **Auth**: JWT + bcrypt

## Current State (Mar 2026)
- **42 compradores** com dossies validados
- **2 edicoes** com dados completos: 14a e 16a
- Dados do 14o leilao: Fechamento oficial (lot-by-lot com peso em @)
- Dados do 16o leilao: MAPA GERAL DO LEILAO (lot-by-lot com peso em kg)
- 44 memorias RAG limpas e validadas
- Sistema pronto para uso em producao

## Data Validation Summary (Mar 2026)
### Bugs corrigidos:
- Paulo de Tarso: R$2,918,400 -> R$2,646,400 (16a edicao)
- Dr. Sebastiao: 565 animais -> 495 animais (16a edicao)
- Hugo Andreani: R$644,000 -> R$324,000 (16a edicao)
- Gabriel Claudio: R$422,800 -> R$244,800 (16a edicao)
- Paulo Cesar Rabelo: R$488,000 -> R$120,000 (16a edicao)
### Limpeza realizada:
- 9 perfis incorretos deletados (fazendas RC, duplicatas, dados de teste)
- 14 memorias RAG incorretas deletadas
- 17a edicao vazia removida do Paulo de Tarso
- 9 novos perfis criados do MAPA GERAL
- Bug critico corrigido: generateBuyerDossier destruia dados existentes

## Features Implementadas
- [x] Chat streaming com GPT-4o + 6 tools
- [x] RAG com pgvector (44 memorias validadas)
- [x] Dossie multi-edicao com lotes detalhados
- [x] Classificacao buyer_type: pessoa/fazenda/empresa
- [x] Upload de arquivos (PDF, XLSX, DOCX, TXT, CSV)
- [x] Export PDF (modelo multi-edicao)
- [x] Enriquecimento web (Tavily) com busca de proprietarios
- [x] Autenticacao JWT
- [x] Conversas persistentes
- [x] Avatares visuais por tipo de comprador

## Backlog
- [ ] (P1) Refatorar App.js em componentes menores
- [ ] (P1) Enriquecimento web proativo para fazendas/empresas
- [ ] (P2) Analise comparativa visual entre edicoes
- [ ] (P2) Score de propensao de compra
- [ ] (P3) Integracao WhatsApp

## Test Credentials
- rodrigo@rcagropecuaria.com / qualidade2025
- test@test.com / test

## Testing History
- Iteration 8: 14/14 backend 100%, frontend 100% (14a edicao cleanup)
- Iteration 9: 18/18 backend 100%, frontend 100% (16a edicao rebuild + bug fixes)
