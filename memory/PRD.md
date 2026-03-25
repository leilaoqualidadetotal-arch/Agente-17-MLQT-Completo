# Agente 17 - PRD (Producao)

## Stack
- Backend: FastAPI, Supabase PostgreSQL (pgvector), OpenAI GPT-4o
- Frontend: React
- WhatsApp: whatsapp-web.js + Chromium (porta 8085)

## Credenciais
- Roberth: roberth@rcagropecuaria.com.br / Villa667
- Rodrigo: rodrigo@rcagropecuaria.com / rc2025
- Dev: test@test.com / test

## Funcionalidades Implementadas

### Core
- Autenticacao (login/registro/logout)
- Chat principal com IA (GPT-4o) e 10 ferramentas automaticas
- Upload de documentos (PDF, Excel, Word, TXT, CSV) com extracao e processamento automatico
- Memoria semantica de longo prazo (saveMemory/recallMemory com pgvector)

### Inteligencia Semantica
- Classificacao automatica de documentos (fechamento, catalogo, planilha, lista de contatos)
- Resolucao de identidade de compradores (variacoes de nome, abreviacoes, aliases)
- Busca semantica por nome exato, parcial, reverso e aliases
- Processamento automatico: upload -> identifica tipo -> salva na memoria -> cria dossies
- Diferenciacao: compradores vs vendedor vs fazendas de origem vs fazendas de destino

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
1. Usuario envia PDF/Excel com dados de leilao via chat (icone de clip)
2. Sistema extrai texto automaticamente
3. IA identifica tipo do documento e salva na memoria
4. IA processa CADA comprador via updateBuyerDossier (cria ou atualiza)
5. IA gera relatorio detalhado e sugere proximos passos
6. Dossies ficam disponiveis na aba Compradores
7. Usuario pode convidar compradores via WhatsApp pela aba Marketing

## Estado Atual: PRONTO PARA INICIALIZACAO
- Banco de dados 100% limpo
- 3 usuarios: Roberth, Rodrigo, Dev
- Todas as funcionalidades validadas end-to-end
- WhatsApp conectado
- Processamento automatico de documentos validado

## Backlog
- P2: Enriquecimento web proativo de convidados
- P3: Dashboard marketing com metricas
- P3: Score de propensao a compra automatico
- P3: Refatoracao server.py em modulos separados
