# Agente 17 - PRD (Producao)

## Stack
- Backend: FastAPI, Supabase PostgreSQL (pgvector), OpenAI GPT-4o
- Frontend: React
- WhatsApp: whatsapp-web.js + Chromium (porta 8085)

## Credenciais de Producao
- Rodrigo Canabrava: rodrigo@rcagropecuaria.com / rc2025
- Dev: test@test.com / test

## Funcionalidades Implementadas

### Core
- Autenticacao (login/registro/logout)
- Chat principal com IA (GPT-4o) e 10 ferramentas automaticas
- Upload de documentos (PDF, Excel, Word, TXT, CSV) com extracao automatica
- Memoria semantica de longo prazo (saveMemory/recallMemory com pgvector)

### Compradores (Dossies)
- updateBuyerDossier: Cria/atualiza perfis multi-edicao automaticamente
- generateBuyerDossier: Gera dossie completo de marketing
- Exportacao PDF de dossies
- Modelo multi-edicao: identidade, edicoes, historico, analise web

### Marketing WhatsApp
- addMarketingGuest: Convida convidado e envia mensagem automatica via WhatsApp
- listMarketingGuests, getGuestDetails, sendGuestMessage
- Conversa automatica com IA (respostas inteligentes)
- Dossie automatico de convidados (analise em toda msg recebida)
- Resolucao de LID (Linked ID) do WhatsApp
- QR Code scanning para conectar telefone

### Ferramentas de Pesquisa
- searchWeb: Pesquisa na internet via Tavily
- getMarketTrends: Cotacoes do mercado pecuario

## Fluxo de Uso Principal
1. Usuario envia PDF/Excel com dados de leilao via chat
2. Sistema extrai texto automaticamente
3. IA analisa, identifica compradores e chama updateBuyerDossier para CADA um
4. IA salva informacoes na memoria com saveMemory
5. Dossies ficam disponiveis na aba Compradores
6. Usuario pode convidar compradores via WhatsApp pela aba Marketing
7. Sistema conduz conversa automatica e constroi dossie de marketing

## Estado Atual: PRONTO PARA INICIALIZACAO
- Banco de dados limpo (0 registros em todas as tabelas de dados)
- 2 usuarios cadastrados (Rodrigo + dev)
- Todas as funcionalidades validadas e testadas
- WhatsApp conectado

## Backlog Futuro
- P2: Enriquecimento web proativo de convidados
- P3: Dashboard marketing com metricas
- P3: Score de propensao a compra automatico
- P3: Refatoracao server.py em modulos separados
