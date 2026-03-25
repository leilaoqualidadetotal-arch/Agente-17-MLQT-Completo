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
- Autenticacao, chat com IA + 10 ferramentas automaticas
- Upload de documentos (PDF, Excel, Word, TXT, CSV) com processamento automatico
- Memoria semantica de longo prazo (saveMemory/recallMemory com pgvector)

### Inteligencia Semantica
- Classificacao automatica de documentos
- Resolucao de identidade com Jaccard + Levenshtein fuzzy (score >= 0.7)
  - "Hugo Andreany" = "Hugo Andreani" (fuzzy match)
  - "Faz. Agropecuaria" = "Fazenda Agropecuária" (normalizacao + expansao)
- Aliases salvos automaticamente quando nomes diferentes sao usados
- Diferenciacao: compradores vs vendedor vs fazendas de origem vs destino

### Dossies de Compradores (Multi-Edicao)
- **Lotes detalhados**: Cada lote com numero, raca, sexo, categoria, quantidade, valor, valor/cab, fazenda origem
- **Perfil de compra automatico**: Racas preferidas, preferencia de sexo (macho/femea/misto), distribuicao por raca e sexo
- **Historico cross-edition**: Total investido, animais, lotes, recorrencia, tendencia (crescente/decrescente/estavel)
- **Calculo automatico**: Se lotes detalhados sao fornecidos, totais sao calculados dos lotes

### Marketing WhatsApp
- Convite automatico, conversa IA, dossie de marketing, resolucao LID

## Modelo de Dados - Dossie do Comprador
```json
{
  "identity": { "full_name", "aliases", "companies", "farms", "destination_farms", "buyer_type", "city", "state" },
  "editions": {
    "14": {
      "lots": [
        { "lot_number": "05", "breed": "Nelore", "sex": "femea", "category": "bezerra", "quantity": 50, "total_value": 165000, "unit_value": 3300, "origin_farm": "Villa Canabrava" }
      ],
      "total_invested", "total_lots", "total_animals", "avg_price_per_animal",
      "preferred_breeds", "preferred_type", "breed_distribution", "sex_distribution"
    }
  },
  "buying_profile": { "preferred_breeds", "sex_preference", "breed_distribution", "sex_distribution", "investment_trend", "avg_price_per_animal_all_time" },
  "overall_history": { "editions_participated", "total_invested_all_time", "total_animals_all_time", "recurrence_level" }
}
```

## Estado Atual: PRONTO PARA INICIALIZACAO
- Banco 100% limpo
- 3 usuarios
- Todas funcionalidades validadas end-to-end

## Backlog
- P2: Enriquecimento web proativo
- P3: Dashboard marketing
- P3: Score de propensao a compra
- P3: Refatoracao server.py
