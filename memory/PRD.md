# Agente 17 - PRD (Product Requirements Document)

## Problema Original
Ferramenta de inteligencia de mercado e marketing para empresa de leiloes de gado (RC Agropecuaria). Sistema inteligente para analise de compradores, gestao de dossies e marketing via WhatsApp.

## Stack Tecnica
- **Backend**: FastAPI (Python), Supabase (PostgreSQL + pgvector)
- **Frontend**: React, CSS customizado
- **IA**: OpenAI GPT-4o com tool-calling + RAG (10 ferramentas)
- **WhatsApp**: Baileys (@whiskeysockets/baileys) - servico Node.js porta 8085
- **SMS Fallback**: Twilio SMS (+13185798625)
- **Busca**: Tavily Search API
- **Auth**: JWT com passlib

## Funcionalidades Implementadas

### Core
- Autenticacao JWT, Chat IA com streaming, RAG, Upload de documentos
- Dossies multi-edicao (14o e 16o leiloes), Enriquecimento web Tavily

### WhatsApp via Baileys
- QR Code para parear (como WhatsApp Web)
- Envio direto pelo WhatsApp do usuario
- Webhook incoming para respostas automaticas
- Conversas IA automaticas com coleta de dados
- Analise automatica de dossie a cada 2 respostas
- Interface QR Code no frontend
- Indicador status (verde/vermelho) na sidebar
- Reconexao automatica com backoff exponencial
- SMS fallback via Twilio quando WhatsApp indisponivel

### Marketing via Chat - 10 Tools IA
- addMarketingGuest, listMarketingGuests, getGuestDetails, sendGuestMessage
- searchWeb, getMarketTrends, generateBuyerDossier, saveMemory, recallMemory, updateBuyerDossier

### Arquitetura
```
Frontend (3000) <-> Backend (8001) <-> WhatsApp Service (8085/Baileys)
                        |                        |
                     Supabase              WhatsApp Web Protocol
```

## Backlog
- P2: Enriquecimento web proativo
- P2: Analise comparativa entre edicoes
- P3: Dashboard marketing com metricas
- P3: Score de propensao de compra
