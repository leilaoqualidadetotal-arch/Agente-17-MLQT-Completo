# Agente 17 - PRD (Producao)

## Stack
- Backend: FastAPI, MongoDB (motor), OpenAI GPT-4o
- Frontend: React
- WhatsApp: whatsapp-web.js + Chromium (porta 8085)

## Credenciais
- Roberth: roberth@rcagropecuaria.com.br / Villa667
- Rodrigo: rodrigo@rcagropecuaria.com / rc2025
- Dev: test@test.com / test

## Funcionalidades Implementadas

### Core
- Autenticacao (register/login/me com JWT)
- Chat com IA + 10 ferramentas automaticas (SSE streaming)
- Upload de documentos (PDF, Excel, Word, TXT, CSV) com processamento automatico
- Memoria semantica de longo prazo (saveMemory/recallMemory com numpy cosine similarity)

### Inteligencia Semantica
- Classificacao automatica de documentos
- Resolucao de identidade com Jaccard + Levenshtein fuzzy (score >= 0.7)
- Aliases salvos automaticamente quando nomes diferentes sao usados
- Diferenciacao: compradores vs vendedor vs fazendas de origem vs destino

### Dossies de Compradores (Multi-Edicao)
- Lotes detalhados: cada lote com numero, raca, sexo, categoria, quantidade, valor, valor/cab, fazenda origem
- Perfil de compra automatico: racas preferidas, preferencia de sexo, distribuicao por raca e sexo
- Historico cross-edition: total investido, animais, lotes, recorrencia, tendencia
- Calculo automatico: totais calculados dos lotes detalhados

### Marketing WhatsApp
- Convite automatico, conversa IA, dossie de marketing, resolucao LID
- Webhooks WhatsApp e SMS integrados

## Modelo de Dados - MongoDB
Collections: users, buyer_profiles, auction_memories, marketing_guests, conversations

## Estado Atual: PRONTO PARA DEPLOY
- Migracao PostgreSQL -> MongoDB completa (25/03/2026)
- Fix bcrypt/passlib: substituido passlib por bcrypt direto (25/03/2026)
- Polling WhatsApp reduzido para evitar flood de logs em producao
- 100% dos testes passaram (backend + frontend)
- 3 usuarios criados
- Deployment check: PASS

## Backlog
- P1: Refatorar server.py em modulos menores
- P2: Enriquecimento web proativo
- P3: Dashboard marketing
- P3: Score de propensao a compra
