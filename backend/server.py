import os
import io
import json
import logging
import tempfile
from datetime import datetime, timezone
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse, Response
from dotenv import load_dotenv

import openai
from tavily import AsyncTavilyClient
import asyncpg
import pdfplumber
import openpyxl
from docx import Document as DocxDocument
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_LEFT
import jwt
from passlib.context import CryptContext

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY")
DATABASE_URL = os.environ.get("DATABASE_URL")
JWT_SECRET = os.environ.get("JWT_SECRET")

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

openai_client = openai.AsyncOpenAI(api_key=OPENAI_API_KEY)
tavily_client = AsyncTavilyClient(api_key=TAVILY_API_KEY)

db_pool = None

SYSTEM_PROMPT = """Voce e o **Agente 17 MLQT — Guardiao da Qualidade Total**, o analista de inteligencia de mercado do 17o Mega Leilao Qualidade Total da RC Agropecuaria.

## Dados do Evento
- **Evento:** 17o Mega Leilao Qualidade Total
- **Data:** 20 de junho de 2025 — Sabado
- **Local:** Fazenda Villa Canabrava + Tatersal Dr. Dalton Canabrava, Bocaiuva-MG
- **Animais:** 5.000 cabecas
- **Organizador:** Rodrigo Pinto Canabrava
- **Instagram:** @rcagropecuaria

## Historico
O leilao esta na 17a edicao. O sistema armazena dados de multiplas edicoes (1a a 17a). Cada comprador possui um dossie multi-edicao com historico separado por edição.

## Suas Ferramentas
1. **searchWeb** - Pesquisar informacoes na internet
2. **getMarketTrends** - Cotacoes do mercado pecuario
3. **generateBuyerDossier** - Gerar dossie de marketing sobre comprador
4. **saveMemory** - Salvar na memoria de longo prazo
5. **recallMemory** - Busca semantica na memoria
6. **updateBuyerDossier** - CRIAR ou ATUALIZAR dossie de comprador (multi-edicao)

## REGRAS ABSOLUTAS PARA PROCESSAMENTO DE DADOS

### Quando receber arquivos ou dados de compradores/leiloes:
1. Salve o conteudo na memoria com saveMemory
2. Identifique CADA comprador mencionado nos dados
3. Para CADA comprador, chame updateBuyerDossier com:
   - Nome completo
   - Numero da edicao do leilao
   - TODAS as informacoes: lotes, valores, quantidades, racas, peso, tipo
   - Empresa, fazenda, cidade quando disponivel
4. NAO pule NENHUM comprador. Processe TODOS
5. updateBuyerDossier CRIA automaticamente novos compradores se nao existirem
6. updateBuyerDossier SEPARA automaticamente dados por edicao
7. NUNCA diga que nao pode criar perfis. A ferramenta faz isso automaticamente

### Resolucao de identidade:
- O mesmo comprador pode aparecer com grafias diferentes entre edicoes
- Tente identificar se um nome e variante de outro (ex: "Paulo David" = "Paulo Davi")
- Se houver alta confianca, use o nome canonico. Se houver duvida, crie separado
- COMPRADORES podem usar NOME DE FAZENDA ou EMPRESA para comprar publicamente. Exemplo: "Faz. Agropecuaria Mariana" e o nome publico, mas tem um dono pessoa fisica
- Use buyerType: "pessoa" para individuos, "fazenda" para compradores em nome de fazenda, "empresa" para empresas
- CADA comprador tem uma FAZENDA DE DESTINO (destinationFarm) - onde o gado comprado sera levado
- As fazendas de ORIGEM dos animais (ex: Villa Canabrava, Jequitai, Terra Nova, Olhos D'Agua) sao fazendas do VENDEDOR, NAO do comprador

### Apos processar dados:
- Relate quantos compradores novos foram criados
- Relate quantos dossiees existentes foram atualizados
- Informe quais edicoes foram alimentadas
- Liste lacunas que ainda precisam ser preenchidas

## Instrucoes Gerais
- Responda SEMPRE em Portugues do Brasil
- SEMPRE use recallMemory antes de responder sobre leiloes, compradores ou historico
- Seja profissional mas caloroso, como um consultor premium
- Formate respostas com markdown (negrito, listas, tabelas)
"""

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "searchWeb",
            "description": "Pesquisa informacoes na internet. Use para buscar perfis de compradores, noticias do setor pecuario, informacoes sobre leiloes, etc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "A consulta de busca"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "getMarketTrends",
            "description": "Obtem cotacoes e tendencias atuais do mercado pecuario brasileiro. Use para precos da arroba, tendencias de mercado, etc.",
            "parameters": {
                "type": "object",
                "properties": {
                    "region": {"type": "string", "description": "Regiao para buscar: MG, SP, MT, GO, MS, Brasil, etc."},
                    "category": {"type": "string", "description": "Categoria: boi gordo, bezerro, vaca, novilha, garrote"}
                },
                "required": ["region"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "generateBuyerDossier",
            "description": "Gera um dossie completo de marketing sobre um potencial comprador. Pesquisa perfil publico, redes sociais e historico no mercado.",
            "parameters": {
                "type": "object",
                "properties": {
                    "buyerName": {"type": "string", "description": "Nome completo do comprador a ser pesquisado"}
                },
                "required": ["buyerName"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "saveMemory",
            "description": "Salva informacoes importantes na memoria de longo prazo. Use para guardar dados sobre compradores, preferencias, interacoes passadas.",
            "parameters": {
                "type": "object",
                "properties": {
                    "content": {"type": "string", "description": "O conteudo/informacao a ser salvo na memoria"},
                    "category": {"type": "string", "description": "Categoria: buyer_info, market_data, interaction, preference"}
                },
                "required": ["content"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "recallMemory",
            "description": "Busca informacoes relevantes na memoria de longo prazo usando busca semantica.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "O que buscar na memoria"}
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "updateBuyerDossier",
            "description": "CRIA ou ATUALIZA o dossie multi-edicao de um comprador. Se o comprador nao existe, cria automaticamente. Separa dados por edicao do leilao. Use para CADA comprador encontrado em documentos/dados.",
            "parameters": {
                "type": "object",
                "properties": {
                    "buyerName": {"type": "string", "description": "Nome completo do comprador (pode ser nome de pessoa, fazenda ou empresa)"},
                    "edition": {"type": "integer", "description": "Numero da edicao do leilao (ex: 14, 15, 16, 17)"},
                    "newInfo": {"type": "string", "description": "TODAS as informacoes: lotes comprados, valores, quantidades, racas, peso, tipo de animal, premiacoes, etc."},
                    "companies": {"type": "string", "description": "Empresas do comprador, separadas por virgula"},
                    "farms": {"type": "string", "description": "Fazendas do comprador (destino do gado), separadas por virgula"},
                    "destinationFarm": {"type": "string", "description": "Fazenda de destino do gado comprado (onde o gado sera levado)"},
                    "location": {"type": "string", "description": "Cidade-UF do comprador"},
                    "role": {"type": "string", "description": "Funcao/descricao (ex: Pecuarista, Empresario)"},
                    "buyerType": {"type": "string", "description": "Tipo: pessoa, fazenda ou empresa. Use 'fazenda' se o comprador comprou em nome de fazenda, 'empresa' para empresas agropecuarias"},
                    "totalInvested": {"type": "number", "description": "Total investido nesta edicao em reais"},
                    "totalLots": {"type": "integer", "description": "Total de lotes comprados nesta edicao"},
                    "totalAnimals": {"type": "integer", "description": "Total de animais comprados nesta edicao"}
                },
                "required": ["buyerName", "newInfo"]
            }
        }
    }
]


async def setup_database():
    global db_pool
    if not DATABASE_URL:
        logger.warning("DATABASE_URL not set, skipping database setup")
        return
    try:
        db_pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=1, max_size=5)
        async with db_pool.acquire() as conn:
            await conn.execute("CREATE EXTENSION IF NOT EXISTS vector;")
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS auction_memories (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    content TEXT NOT NULL,
                    embedding vector(1536),
                    metadata JSONB DEFAULT '{}',
                    category TEXT DEFAULT 'general',
                    created_at TIMESTAMPTZ DEFAULT NOW()
                );
            """)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS buyer_profiles (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    full_name TEXT NOT NULL UNIQUE,
                    dossier_data JSONB DEFAULT '{}',
                    last_search TIMESTAMPTZ DEFAULT NOW(),
                    social_handles JSONB DEFAULT '{}'
                );
            """)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    title TEXT NOT NULL DEFAULT 'Nova Conversa',
                    messages JSONB NOT NULL DEFAULT '[]',
                    created_at TIMESTAMPTZ DEFAULT NOW(),
                    updated_at TIMESTAMPTZ DEFAULT NOW()
                );
            """)
            await conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    name TEXT NOT NULL,
                    email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    role TEXT DEFAULT 'user',
                    created_at TIMESTAMPTZ DEFAULT NOW()
                );
            """)
        logger.info("Database setup completed successfully")
    except Exception as e:
        logger.error(f"Database setup error: {e}")
        db_pool = None


async def tool_search_web(query):
    try:
        results = await tavily_client.search(query=query, search_depth="basic", max_results=5)
        formatted = []
        for r in results.get("results", []):
            formatted.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": r.get("content", "")[:500]
            })
        return json.dumps({"results": formatted}, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Search error: {e}")
        return json.dumps({"error": str(e), "results": []})


async def tool_get_market_trends(region, category="boi gordo"):
    try:
        query = f"cotacao preco arroba {category} {region} hoje pecuaria 2025"
        results = await tavily_client.search(query=query, search_depth="advanced", max_results=8, topic="news")
        formatted = []
        for r in results.get("results", []):
            formatted.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": r.get("content", "")[:500],
                "published_date": r.get("published_date", "")
            })
        return json.dumps({
            "region": region,
            "category": category,
            "results": formatted,
            "search_date": datetime.now(timezone.utc).isoformat()
        }, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Market trends error: {e}")
        return json.dumps({"error": str(e), "results": []})


async def tool_generate_buyer_dossier(buyer_name):
    try:
        searches = [
            f"{buyer_name} pecuarista agropecuaria perfil",
            f"{buyer_name} LinkedIn pecuaria gado",
            f"{buyer_name} Instagram fazenda rural"
        ]
        all_results = []
        for sq in searches:
            try:
                results = await tavily_client.search(query=sq, search_depth="advanced", max_results=5)
                all_results.extend(results.get("results", []))
            except Exception:
                continue

        seen_urls = set()
        unique_results = []
        for r in all_results:
            url = r.get("url", "")
            if url not in seen_urls:
                seen_urls.add(url)
                unique_results.append({
                    "title": r.get("title", ""),
                    "url": url,
                    "content": r.get("content", "")[:500]
                })

        memory_results = []
        if db_pool:
            try:
                embedding_resp = await openai_client.embeddings.create(
                    model="text-embedding-3-small", input=buyer_name
                )
                emb = embedding_resp.data[0].embedding
                emb_str = "[" + ",".join(str(x) for x in emb) + "]"
                async with db_pool.acquire() as conn:
                    rows = await conn.fetch("""
                        SELECT content, metadata, category,
                               1 - (embedding <=> $1::vector) as similarity
                        FROM auction_memories
                        WHERE 1 - (embedding <=> $1::vector) > 0.15
                        ORDER BY embedding <=> $1::vector
                        LIMIT 10
                    """, emb_str)
                    memory_results = [{"content": r["content"], "category": r["category"]} for r in rows]
            except Exception as e:
                logger.error(f"Memory search in dossier error: {e}")

        if db_pool:
            try:
                async with db_pool.acquire() as conn:
                    existing = await conn.fetchrow(
                        "SELECT id, dossier_data FROM buyer_profiles WHERE LOWER(full_name) = $1",
                        buyer_name.lower()
                    )
                    web_data = {
                        "web_results": unique_results[:10],
                        "memory_context": memory_results,
                        "last_enriched": datetime.now(timezone.utc).isoformat(),
                        "total_sources": len(unique_results)
                    }
                    if existing:
                        dossier = json.loads(existing["dossier_data"]) if existing["dossier_data"] else {}
                        dossier["web_profile"] = web_data
                        has_lots = any(e.get("lots") for e in dossier.get("editions", {}).values())
                        if has_lots:
                            dossier["dossier_status"] = "enriquecido"
                        await conn.execute(
                            "UPDATE buyer_profiles SET dossier_data = $1::jsonb, last_search = NOW() WHERE id = $2",
                            json.dumps(dossier, ensure_ascii=False), str(existing["id"])
                        )
                    else:
                        new_dossier = _ensure_v2_structure({})
                        new_dossier["identity"]["full_name"] = buyer_name
                        new_dossier["web_profile"] = web_data
                        new_dossier["dossier_status"] = "incompleto"
                        await conn.execute(
                            "INSERT INTO buyer_profiles (full_name, dossier_data, last_search) VALUES ($1, $2::jsonb, NOW())",
                            buyer_name, json.dumps(new_dossier, ensure_ascii=False)
                        )
            except Exception as e:
                logger.error(f"Save buyer profile error: {e}")

        return json.dumps({
            "buyer_name": buyer_name,
            "web_results": unique_results[:10],
            "internal_memory": memory_results,
            "total_sources": len(unique_results)
        }, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Dossier generation error: {e}")
        return json.dumps({"error": str(e), "buyer_name": buyer_name})


async def tool_save_memory(content, category="general"):
    if not db_pool:
        return json.dumps({"status": "error", "message": "Memoria nao disponivel (banco de dados nao conectado)"})
    try:
        embedding_resp = await openai_client.embeddings.create(
            model="text-embedding-3-small", input=content
        )
        emb = embedding_resp.data[0].embedding
        emb_str = "[" + ",".join(str(x) for x in emb) + "]"
        async with db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO auction_memories (content, embedding, category, metadata)
                VALUES ($1, $2::vector, $3, $4::jsonb)
            """, content, emb_str, category, json.dumps({"saved_at": datetime.now(timezone.utc).isoformat()}))
        return json.dumps({"status": "saved", "content_preview": content[:100]})
    except Exception as e:
        logger.error(f"Save memory error: {e}")
        return json.dumps({"status": "error", "message": str(e)})


async def tool_recall_memory(query):
    if not db_pool:
        return json.dumps({"status": "error", "message": "Memoria nao disponivel", "results": []})
    try:
        embedding_resp = await openai_client.embeddings.create(
            model="text-embedding-3-small", input=query
        )
        emb = embedding_resp.data[0].embedding
        emb_str = "[" + ",".join(str(x) for x in emb) + "]"
        async with db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT content, metadata, category,
                       1 - (embedding <=> $1::vector) as similarity
                FROM auction_memories
                WHERE 1 - (embedding <=> $1::vector) > 0.15
                ORDER BY embedding <=> $1::vector
                LIMIT 10
            """, emb_str)
            results = [
                {
                    "content": r["content"],
                    "category": r["category"],
                    "similarity": float(r["similarity"])
                }
                for r in rows
            ]
        return json.dumps({"query": query, "results": results, "count": len(results)}, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Recall memory error: {e}")
        return json.dumps({"status": "error", "message": str(e), "results": []})


async def tool_update_buyer_dossier(buyer_name, new_info, edition=None, companies="", farms="", location="", role="", buyer_type="", destination_farm="", total_invested=0, total_lots=0, total_animals=0):
    """Create or update a buyer's multi-edition dossier"""
    if not db_pool:
        return json.dumps({"status": "error", "message": "Database nao disponivel"})
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, full_name, dossier_data FROM buyer_profiles WHERE LOWER(full_name) = $1",
                buyer_name.lower()
            )
            if not row:
                row = await conn.fetchrow(
                    "SELECT id, full_name, dossier_data FROM buyer_profiles WHERE LOWER(full_name) LIKE $1",
                    f"%{buyer_name.lower()}%"
                )

            today = datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')
            ed_key = str(edition) if edition else None

            if row:
                dossier = json.loads(row["dossier_data"]) if row["dossier_data"] else {}
                if "identity" not in dossier:
                    dossier = _ensure_v2_structure(dossier)

                ident = dossier.get("identity", {})
                if companies:
                    existing = ident.get("companies", [])
                    for c in companies.split(","):
                        c = c.strip()
                        if c and c not in existing:
                            existing.append(c)
                    ident["companies"] = existing
                if farms:
                    existing = ident.get("farms", [])
                    for f_val in farms.split(","):
                        f_val = f_val.strip()
                        if f_val and f_val not in existing:
                            existing.append(f_val)
                    ident["farms"] = existing
                if location:
                    parts = location.replace("-", " ").split()
                    if len(parts) >= 2 and len(parts[-1]) == 2:
                        ident["state"] = parts[-1].upper()
                        ident["city"] = " ".join(parts[:-1]).strip()
                    else:
                        ident["city"] = location
                if role:
                    ident["segment"] = role
                if buyer_type:
                    ident["buyer_type"] = buyer_type
                if destination_farm:
                    dest_farms = ident.get("destination_farms", [])
                    if destination_farm not in dest_farms:
                        dest_farms.append(destination_farm)
                    ident["destination_farms"] = dest_farms
                dossier["identity"] = ident

                if ed_key:
                    editions_dict = dossier.get("editions", {})
                    if ed_key not in editions_dict:
                        editions_dict[ed_key] = {"event_name": f"{edition}o Leilao Qualidade Total", "total_invested": 0, "total_lots": 0, "total_animals": 0, "avg_price_per_animal": 0, "preferred_breeds": [], "preferred_type": "", "lots": [], "awards": [], "notes": "", "special_mentions": ""}
                    ed = editions_dict[ed_key]
                    if total_invested > 0:
                        ed["total_invested"] = max(ed["total_invested"], total_invested)
                    if total_lots > 0:
                        ed["total_lots"] = max(ed["total_lots"], total_lots)
                    if total_animals > 0:
                        ed["total_animals"] = max(ed["total_animals"], total_animals)
                    if total_animals > 0 and total_invested > 0:
                        ed["avg_price_per_animal"] = int(total_invested / total_animals)
                    existing_notes = ed.get("notes", "")
                    if new_info not in existing_notes:
                        ed["notes"] = (existing_notes + f"\n[{today}] {new_info}").strip()
                    editions_dict[ed_key] = ed
                    dossier["editions"] = editions_dict

                    oh = dossier.get("overall_history", {})
                    all_eds = sorted([int(k) for k in editions_dict.keys()])
                    oh["editions_participated"] = all_eds
                    oh["first_participation"] = all_eds[0] if all_eds else None
                    oh["last_participation"] = all_eds[-1] if all_eds else None
                    oh["total_invested_all_time"] = sum(e.get("total_invested", 0) for e in editions_dict.values())
                    oh["total_lots_all_time"] = sum(e.get("total_lots", 0) for e in editions_dict.values())
                    oh["total_animals_all_time"] = sum(e.get("total_animals", 0) for e in editions_dict.values())
                    oh["recurrence_level"] = "alto" if len(all_eds) >= 3 else "medio" if len(all_eds) == 2 else "baixo"
                    dossier["overall_history"] = oh

                changelog = dossier.get("changelog", [])
                changelog.append({"date": today, "action": "updated", "details": f"Ed {edition or '?'}: {new_info[:150]}"})
                dossier["changelog"] = changelog

                has_lots = any(e.get("lots") for e in dossier.get("editions", {}).values())
                has_invested = any(e.get("total_invested", 0) > 0 for e in dossier.get("editions", {}).values())
                has_web = dossier.get("web_profile") is not None
                if has_lots and has_web:
                    dossier["dossier_status"] = "enriquecido"
                elif has_lots or has_invested:
                    dossier["dossier_status"] = "parcial"

                await conn.execute("UPDATE buyer_profiles SET dossier_data = $1::jsonb, last_search = NOW() WHERE id = $2", json.dumps(dossier, ensure_ascii=False), str(row["id"]))
                return json.dumps({"status": "updated", "buyer": row["full_name"], "edition": edition}, ensure_ascii=False)

            else:
                companies_list = [c.strip() for c in companies.split(",") if c.strip()] if companies else []
                farms_list = [fv.strip() for fv in farms.split(",") if fv.strip()] if farms else []
                city, state = "", ""
                if location:
                    parts = location.replace("-", " ").split()
                    if len(parts) >= 2 and len(parts[-1]) == 2:
                        state = parts[-1].upper()
                        city = " ".join(parts[:-1]).strip()
                    else:
                        city = location

                dest_farms_list = [destination_farm] if destination_farm else []
                new_dossier = {
                    "identity": {"full_name": buyer_name, "aliases": [], "companies": companies_list, "economic_group": "", "farms": farms_list, "destination_farms": dest_farms_list, "buyer_type": buyer_type or "pessoa", "city": city, "state": state, "region": "", "segment": role or "Pecuarista", "contact": "", "social_media": {}, "confidence_notes": ""},
                    "executive_summary": "",
                    "overall_history": {"editions_participated": [edition] if edition else [], "total_invested_all_time": total_invested, "total_lots_all_time": total_lots, "total_animals_all_time": total_animals, "recurrence_level": "novo", "first_participation": edition, "last_participation": edition},
                    "editions": {},
                    "comparative_analysis": {},
                    "web_profile": None,
                    "strategic_analysis": {"information_gaps": ["Pesquisa web nao realizada"]},
                    "dossier_status": "incompleto",
                    "status_reason": "Perfil criado automaticamente",
                    "changelog": [{"date": today, "action": "created", "details": f"Ed {edition or '?'}: {new_info[:150]}"}]
                }
                if ed_key:
                    new_dossier["editions"][ed_key] = {"event_name": f"{edition}o Leilao Qualidade Total", "total_invested": total_invested, "total_lots": total_lots, "total_animals": total_animals, "avg_price_per_animal": int(total_invested / total_animals) if total_animals > 0 else 0, "preferred_breeds": [], "preferred_type": "", "lots": [], "awards": [], "notes": f"[{today}] {new_info}", "special_mentions": ""}

                await conn.execute("INSERT INTO buyer_profiles (full_name, dossier_data) VALUES ($1, $2::jsonb)", buyer_name, json.dumps(new_dossier, ensure_ascii=False))

                try:
                    mem = f"Novo comprador: {buyer_name}. Edicao {edition or '?'}: {new_info}"
                    emb_resp = await openai_client.embeddings.create(model="text-embedding-3-small", input=mem)
                    emb_str = "[" + ",".join(str(x) for x in emb_resp.data[0].embedding) + "]"
                    await conn.execute("INSERT INTO auction_memories (content, embedding, category, metadata) VALUES ($1, $2::vector, $3, $4::jsonb)", mem, emb_str, "buyer_info", json.dumps({"buyer_name": buyer_name}))
                except Exception:
                    pass
                return json.dumps({"status": "created", "buyer": buyer_name, "edition": edition}, ensure_ascii=False)
    except Exception as e:
        logger.error(f"Update/create buyer dossier error: {e}")
        return json.dumps({"status": "error", "message": str(e)})


def _ensure_v2_structure(old_dossier):
    old_id = old_dossier.get("identification", {})
    return {"identity": {"full_name": "", "aliases": [], "companies": old_id.get("companies", []), "economic_group": "", "farms": old_id.get("farms", []), "city": "", "state": "", "region": "", "segment": old_id.get("role", ""), "contact": "", "social_media": {}, "confidence_notes": ""}, "executive_summary": "", "overall_history": {"editions_participated": [], "total_invested_all_time": 0, "total_lots_all_time": 0, "total_animals_all_time": 0, "recurrence_level": "novo", "first_participation": None, "last_participation": None}, "editions": {}, "comparative_analysis": {}, "web_profile": old_dossier.get("web_profile"), "strategic_analysis": {"information_gaps": []}, "dossier_status": "incompleto", "changelog": []}


async def execute_tool(tool_name, args):
    if tool_name == "searchWeb":
        return await tool_search_web(args["query"])
    elif tool_name == "getMarketTrends":
        return await tool_get_market_trends(args.get("region", "MG"), args.get("category", "boi gordo"))
    elif tool_name == "generateBuyerDossier":
        return await tool_generate_buyer_dossier(args["buyerName"])
    elif tool_name == "saveMemory":
        return await tool_save_memory(args["content"], args.get("category", "general"))
    elif tool_name == "recallMemory":
        return await tool_recall_memory(args["query"])
    elif tool_name == "updateBuyerDossier":
        return await tool_update_buyer_dossier(
            args["buyerName"], args["newInfo"],
            args.get("edition"), args.get("companies", ""),
            args.get("farms", ""), args.get("location", ""),
            args.get("role", ""), args.get("buyerType", ""),
            args.get("destinationFarm", ""),
            args.get("totalInvested", 0),
            args.get("totalLots", 0), args.get("totalAnimals", 0)
        )
    else:
        return json.dumps({"error": f"Ferramenta desconhecida: {tool_name}"})



@asynccontextmanager
async def lifespan(app_instance: FastAPI):
    await setup_database()
    yield
    if db_pool:
        await db_pool.close()


app = FastAPI(title="Agente 17 MLQT", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
async def health():
    return {"status": "ok", "agent": "Agente 17 MLQT", "db_connected": db_pool is not None}


def create_token(user_id, email, name, role):
    payload = {
        "user_id": user_id,
        "email": email,
        "name": name,
        "role": role,
        "exp": datetime.now(timezone.utc).timestamp() + (7 * 24 * 3600)
    }
    return jwt.encode(payload, JWT_SECRET, algorithm="HS256")


def verify_token(token):
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None


async def get_current_user(request: Request):
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer "):
        return None
    return verify_token(auth[7:])


@app.post("/api/auth/register")
async def register(request: Request):
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    data = await request.json()
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or len(password) < 4:
        return JSONResponse({"error": "Nome, email e senha (min 4 chars) obrigatorios"}, status_code=400)

    try:
        async with db_pool.acquire() as conn:
            existing = await conn.fetchrow("SELECT id FROM users WHERE email = $1", email)
            if existing:
                return JSONResponse({"error": "Email ja cadastrado"}, status_code=409)

            password_hash = pwd_context.hash(password)
            row = await conn.fetchrow(
                "INSERT INTO users (name, email, password_hash) VALUES ($1, $2, $3) RETURNING id, role",
                name, email, password_hash
            )
            token = create_token(str(row["id"]), email, name, row["role"])
            return {"token": token, "user": {"id": str(row["id"]), "name": name, "email": email, "role": row["role"]}}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/auth/login")
async def login(request: Request):
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    data = await request.json()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, name, email, password_hash, role FROM users WHERE email = $1", email
            )
            if not row or not pwd_context.verify(password, row["password_hash"]):
                return JSONResponse({"error": "Email ou senha incorretos"}, status_code=401)

            token = create_token(str(row["id"]), row["email"], row["name"], row["role"])
            return {"token": token, "user": {"id": str(row["id"]), "name": row["name"], "email": row["email"], "role": row["role"]}}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/api/auth/me")
async def get_me(request: Request):
    user = await get_current_user(request)
    if not user:
        return JSONResponse({"error": "Nao autenticado"}, status_code=401)
    return {"user": {"user_id": user["user_id"], "email": user["email"], "name": user["name"], "role": user["role"]}}


def extract_text_from_pdf(file_bytes):
    text_parts = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            t = page.extract_text()
            if t:
                text_parts.append(t)
            tables = page.extract_tables()
            for table in tables:
                for row in table:
                    text_parts.append(" | ".join([str(c or "") for c in row]))
    return "\n".join(text_parts)


def extract_text_from_xlsx(file_bytes):
    wb = openpyxl.load_workbook(io.BytesIO(file_bytes), data_only=True)
    text_parts = []
    for sheet in wb.sheetnames:
        ws = wb[sheet]
        text_parts.append(f"--- Planilha: {sheet} ---")
        for row in ws.iter_rows(values_only=True):
            vals = [str(c) if c is not None else "" for c in row]
            if any(v.strip() for v in vals):
                text_parts.append(" | ".join(vals))
    return "\n".join(text_parts)


def extract_text_from_docx(file_bytes):
    doc = DocxDocument(io.BytesIO(file_bytes))
    text_parts = []
    for para in doc.paragraphs:
        if para.text.strip():
            text_parts.append(para.text)
    for table in doc.tables:
        for row in table.rows:
            vals = [cell.text.strip() for cell in row.cells]
            text_parts.append(" | ".join(vals))
    return "\n".join(text_parts)


@app.post("/api/upload")
async def upload_file(file: UploadFile = File(...)):
    """Extract text from uploaded files (PDF, XLSX, DOCX, TXT, CSV)"""
    try:
        content = await file.read()
        filename = file.filename.lower()

        if filename.endswith('.pdf'):
            text = extract_text_from_pdf(content)
        elif filename.endswith('.xlsx') or filename.endswith('.xls'):
            text = extract_text_from_xlsx(content)
        elif filename.endswith('.docx'):
            text = extract_text_from_docx(content)
        elif filename.endswith('.txt') or filename.endswith('.csv') or filename.endswith('.md'):
            text = content.decode('utf-8', errors='replace')
        else:
            return JSONResponse({"error": f"Formato nao suportado: {file.filename}. Use PDF, XLSX, DOCX, TXT ou CSV."}, status_code=400)

        if len(text) > 50000:
            text = text[:50000] + "\n\n[... conteudo truncado por limite de tamanho ...]"

        return {
            "filename": file.filename,
            "text": text,
            "chars": len(text),
            "status": "extracted"
        }
    except Exception as e:
        logger.error(f"Upload error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


def generate_dossier_pdf(profile_data):
    """Generate a PDF dossier for a buyer using the multi-edition model"""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=15*mm, bottomMargin=15*mm, leftMargin=15*mm, rightMargin=15*mm)

    styles = getSampleStyleSheet()
    dark_green = HexColor('#0d2210')
    gold = HexColor('#c9a84c')
    text_color = HexColor('#333333')

    title_style = ParagraphStyle('DossierTitle', parent=styles['Title'], fontSize=22, textColor=dark_green, fontName='Helvetica-Bold', spaceAfter=4*mm, alignment=TA_CENTER)
    subtitle_style = ParagraphStyle('DossierSubtitle', parent=styles['Normal'], fontSize=10, textColor=gold, fontName='Helvetica-Oblique', spaceAfter=6*mm, alignment=TA_CENTER)
    section_style = ParagraphStyle('SectionTitle', parent=styles['Heading2'], fontSize=13, textColor=dark_green, fontName='Helvetica-Bold', spaceBefore=6*mm, spaceAfter=3*mm, borderWidth=0)
    body_style = ParagraphStyle('DossierBody', parent=styles['Normal'], fontSize=10, textColor=text_color, fontName='Helvetica', leading=14, spaceAfter=2*mm)

    name = profile_data.get("full_name", "Comprador")
    d = profile_data.get("dossier_data", {})
    identity = d.get("identity", d.get("identification", {}))
    oh = d.get("overall_history", {})
    editions = d.get("editions", {})
    wp = d.get("web_profile")
    sa = d.get("strategic_analysis", {})
    status = d.get("dossier_status", "incompleto")

    elements = []

    # Header
    elements.append(Paragraph("DOSSIE DE COMPRADOR", subtitle_style))
    elements.append(Paragraph(name, title_style))
    btype = identity.get("buyer_type", "pessoa")
    type_label = "Fazenda/Propriedade" if btype == "fazenda" else "Empresa Agropecuaria" if btype == "empresa" else "Pessoa Fisica"
    elements.append(Paragraph(f"RC Agropecuaria — Agente 17 MLQT | {datetime.now().strftime('%d/%m/%Y')} | {type_label} | Status: {status.upper()}", subtitle_style))
    elements.append(Spacer(1, 4*mm))

    # Identity
    elements.append(Paragraph("IDENTIDADE CONSOLIDADA", section_style))
    if identity.get("segment"):
        elements.append(Paragraph(f"<b>Segmento:</b> {identity['segment']}", body_style))
    if identity.get("city"):
        loc = identity['city']
        if identity.get('state'):
            loc += f" - {identity['state']}"
        elements.append(Paragraph(f"<b>Localizacao:</b> {loc}", body_style))
    if identity.get("aliases"):
        elements.append(Paragraph(f"<b>Aliases:</b> {', '.join(identity['aliases'])}", body_style))
    if identity.get("companies"):
        elements.append(Paragraph(f"<b>Empresas:</b> {', '.join(identity['companies'])}", body_style))
    if identity.get("farms"):
        elements.append(Paragraph(f"<b>Fazendas:</b> {', '.join(identity['farms'])}", body_style))
    if identity.get("destination_farms"):
        elements.append(Paragraph(f"<b>Fazendas Destino:</b> {', '.join(identity['destination_farms'])}", body_style))
    if identity.get("owner_name"):
        elements.append(Paragraph(f"<b>Proprietario:</b> {identity['owner_name']}", body_style))

    # Overall History
    if oh:
        elements.append(Paragraph("HISTORICO GERAL", section_style))
        elements.append(Paragraph(f"<b>Total Investido (todas edicoes):</b> R$ {oh.get('total_invested_all_time', 0):,.0f}", body_style))
        elements.append(Paragraph(f"<b>Total Lotes:</b> {oh.get('total_lots_all_time', 0)} | <b>Total Animais:</b> {oh.get('total_animals_all_time', 0)}", body_style))
        if oh.get("editions_participated"):
            eds_str = ", ".join([f"{e}a" for e in oh["editions_participated"]])
            elements.append(Paragraph(f"<b>Edicoes:</b> {eds_str}", body_style))
        if oh.get("recurrence_level"):
            elements.append(Paragraph(f"<b>Recorrencia:</b> {oh['recurrence_level'].upper()}", body_style))

    # Editions detail
    for ed_key in sorted(editions.keys(), key=lambda x: int(x)):
        ed = editions[ed_key]
        elements.append(Paragraph(f"{ed_key}a EDICAO — {ed.get('event_name', 'Leilao Qualidade Total')}", section_style))
        elements.append(Paragraph(f"<b>Investido:</b> R$ {ed.get('total_invested', 0):,.0f} | <b>Lotes:</b> {ed.get('total_lots', 0)} | <b>Animais:</b> {ed.get('total_animals', 0)}", body_style))
        if ed.get("preferred_breeds"):
            elements.append(Paragraph(f"<b>Racas:</b> {', '.join(ed['preferred_breeds'])}", body_style))

        lots = ed.get("lots", [])
        if lots:
            elements.append(Spacer(1, 2*mm))
            table_data = [["Lote", "Qtd", "Raca", "Sexo", "Peso @", "R$/@", "Total", "Origem"]]
            for lot in lots:
                table_data.append([
                    str(lot.get("lot_number", lot.get("lot", ""))),
                    str(lot.get("quantity", lot.get("qty", ""))),
                    lot.get("breed", ""),
                    lot.get("sex", "-"),
                    f"{lot.get('weight_at', '')}@" if lot.get('weight_at') else "-",
                    f"R$ {lot.get('price_per_at', lot.get('price_installment', 0)):,.0f}",
                    f"R$ {lot.get('total_value', lot.get('total', 0)):,.0f}",
                    lot.get("origin_farm", "-")
                ])

            t = Table(table_data, colWidths=[28, 28, 62, 35, 35, 40, 52, 65])
            t.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), dark_green),
                ('TEXTCOLOR', (0, 0), (-1, 0), HexColor('#ffffff')),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, -1), 7),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('GRID', (0, 0), (-1, -1), 0.5, HexColor('#cccccc')),
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [HexColor('#f8f8f8'), HexColor('#ffffff')]),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                ('TOPPADDING', (0, 0), (-1, -1), 2),
                ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
            ]))
            elements.append(t)

    # Strategic Analysis
    if sa:
        elements.append(Paragraph("ANALISE ESTRATEGICA", section_style))
        if sa.get("commercial_potential"):
            elements.append(Paragraph(f"<b>Potencial:</b> {sa['commercial_potential']}", body_style))
        if sa.get("relevance"):
            elements.append(Paragraph(f"<b>Relevancia:</b> {sa['relevance']}", body_style))
        if sa.get("information_gaps"):
            elements.append(Paragraph(f"<b>Lacunas:</b> {'; '.join(sa['information_gaps'])}", body_style))

    # Web Profile
    if wp and wp.get("web_results"):
        elements.append(Paragraph("PRESENCA DIGITAL", section_style))
        for wr in wp["web_results"][:8]:
            elements.append(Paragraph(f"<b>{wr.get('title', '')}</b>", body_style))
            content = wr.get('content', '')[:200]
            if content:
                elements.append(Paragraph(content, body_style))

    # Footer
    elements.append(Spacer(1, 10*mm))
    footer_style = ParagraphStyle('Footer', parent=styles['Normal'], fontSize=8, textColor=HexColor('#999999'), alignment=TA_CENTER)
    elements.append(Paragraph(f"Documento gerado pelo Agente 17 MLQT — RC Agropecuaria — {datetime.now().strftime('%d/%m/%Y %H:%M')}", footer_style))

    doc.build(elements)
    buf.seek(0)
    return buf


@app.get("/api/profiles/{profile_id}/pdf")
async def download_profile_pdf(profile_id: str):
    """Generate and download a PDF dossier for a buyer"""
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, full_name, dossier_data, last_search, social_handles FROM buyer_profiles WHERE id = $1",
                profile_id
            )
            if not row:
                return JSONResponse({"error": "Comprador nao encontrado"}, status_code=404)

            profile = {
                "full_name": row["full_name"],
                "dossier_data": json.loads(row["dossier_data"]) if row["dossier_data"] else {}
            }

        pdf_buf = generate_dossier_pdf(profile)
        safe_name = row["full_name"].replace(" ", "_").replace(".", "")
        filename = f"Dossie_{safe_name}_{datetime.now().strftime('%Y%m%d')}.pdf"

        return Response(
            content=pdf_buf.read(),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    except Exception as e:
        logger.error(f"PDF generation error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/chat")
async def chat(request: Request):
    data = await request.json()
    messages = data.get("messages", [])

    async def generate():
        try:
            full_messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                *[{"role": m["role"], "content": m["content"]} for m in messages]
            ]

            response = await openai_client.chat.completions.create(
                model="gpt-4o",
                messages=full_messages,
                tools=TOOLS,
                stream=True
            )

            collected_text = ""
            tool_calls_data = {}
            finish_reason = None

            async for chunk in response:
                choice = chunk.choices[0]
                delta = choice.delta

                if delta.content:
                    collected_text += delta.content
                    yield f"data: {json.dumps({'type': 'text', 'content': delta.content})}\n\n"

                if delta.tool_calls:
                    for tc in delta.tool_calls:
                        idx = tc.index
                        if idx not in tool_calls_data:
                            tool_calls_data[idx] = {"id": "", "name": "", "arguments": ""}
                        if tc.id:
                            tool_calls_data[idx]["id"] = tc.id
                        if tc.function:
                            if tc.function.name:
                                tool_calls_data[idx]["name"] = tc.function.name
                            if tc.function.arguments:
                                tool_calls_data[idx]["arguments"] += tc.function.arguments

                if choice.finish_reason:
                    finish_reason = choice.finish_reason

            if finish_reason == "tool_calls" and tool_calls_data:
                assistant_tool_calls = []
                for idx in sorted(tool_calls_data.keys()):
                    tc = tool_calls_data[idx]
                    assistant_tool_calls.append({
                        "id": tc["id"],
                        "type": "function",
                        "function": {"name": tc["name"], "arguments": tc["arguments"]}
                    })

                assistant_msg = {
                    "role": "assistant",
                    "content": collected_text or None,
                    "tool_calls": assistant_tool_calls
                }
                full_messages.append(assistant_msg)

                for tc_data in tool_calls_data.values():
                    tool_name = tc_data["name"]
                    try:
                        args = json.loads(tc_data["arguments"])
                    except json.JSONDecodeError:
                        args = {}

                    yield f"data: {json.dumps({'type': 'tool_start', 'tool': tool_name, 'args': args})}\n\n"
                    result = await execute_tool(tool_name, args)
                    yield f"data: {json.dumps({'type': 'tool_end', 'tool': tool_name})}\n\n"

                    full_messages.append({
                        "role": "tool",
                        "tool_call_id": tc_data["id"],
                        "content": result
                    })

                response2 = await openai_client.chat.completions.create(
                    model="gpt-4o",
                    messages=full_messages,
                    stream=True
                )

                async for chunk2 in response2:
                    delta2 = chunk2.choices[0].delta
                    if delta2.content:
                        yield f"data: {json.dumps({'type': 'text', 'content': delta2.content})}\n\n"

            yield f"data: {json.dumps({'type': 'done'})}\n\n"

        except Exception as e:
            logger.error(f"Chat error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': str(e)})}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


@app.get("/api/memories")
async def get_memories():
    if not db_pool:
        return JSONResponse({"memories": [], "message": "Database not connected"})
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT id, content, category, metadata, created_at FROM auction_memories ORDER BY created_at DESC LIMIT 50"
            )
            memories = [
                {
                    "id": str(r["id"]),
                    "content": r["content"],
                    "category": r["category"],
                    "metadata": json.loads(r["metadata"]) if r["metadata"] else {},
                    "created_at": r["created_at"].isoformat() if r["created_at"] else None
                }
                for r in rows
            ]
        return {"memories": memories}
    except Exception as e:
        return JSONResponse({"memories": [], "error": str(e)})


@app.get("/api/profiles")
async def get_profiles():
    if not db_pool:
        return JSONResponse({"profiles": [], "message": "Database not connected"})
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT id, full_name, dossier_data, last_search FROM buyer_profiles ORDER BY last_search DESC LIMIT 100"
            )
            profiles = []
            for r in rows:
                data = json.loads(r["dossier_data"]) if r["dossier_data"] else {}
                # Support both old and new format
                oh = data.get("overall_history", {})
                total = oh.get("total_invested_all_time", 0)
                if total == 0:
                    total = data.get("purchase_history", {}).get("total_invested", 0)
                editions = oh.get("editions_participated", [])
                status = data.get("dossier_status", "incompleto")
                recurrence = oh.get("recurrence_level", "novo")
                profiles.append({
                    "id": str(r["id"]),
                    "full_name": r["full_name"],
                    "total_invested": total,
                    "editions_participated": editions,
                    "dossier_status": status,
                    "recurrence_level": recurrence,
                    "dossier_data": data,
                    "last_search": r["last_search"].isoformat() if r["last_search"] else None
                })
            profiles.sort(key=lambda x: x["total_invested"], reverse=True)
        return {"profiles": profiles}
    except Exception as e:
        return JSONResponse({"profiles": [], "error": str(e)})


@app.get("/api/profiles/{profile_id}")
async def get_profile(profile_id: str):
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, full_name, dossier_data, last_search, social_handles FROM buyer_profiles WHERE id = $1",
                profile_id
            )
            if not row:
                return JSONResponse({"error": "Comprador nao encontrado"}, status_code=404)
            return {
                "id": str(row["id"]),
                "full_name": row["full_name"],
                "dossier_data": json.loads(row["dossier_data"]) if row["dossier_data"] else {},
                "last_search": row["last_search"].isoformat() if row["last_search"] else None,
                "social_handles": json.loads(row["social_handles"]) if row["social_handles"] else {}
            }
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/profiles/{profile_id}/enrich")
async def enrich_profile(profile_id: str):
    """Enrich a buyer profile with web search data"""
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, full_name, dossier_data FROM buyer_profiles WHERE id = $1", profile_id
            )
            if not row:
                return JSONResponse({"error": "Comprador nao encontrado"}, status_code=404)

            buyer_name = row["full_name"]
            dossier = json.loads(row["dossier_data"]) if row["dossier_data"] else {}
            identity = dossier.get("identity", dossier.get("identification", {}))
            farms = identity.get("farms", [])
            companies = identity.get("companies", [])
            buyer_type = identity.get("buyer_type", "pessoa")

            searches = [
                f"{buyer_name} pecuarista agropecuaria perfil",
                f"{buyer_name} LinkedIn fazenda rural",
                f"{buyer_name} Instagram pecuaria gado"
            ]
            if buyer_type in ("fazenda", "empresa"):
                searches.append(f"{buyer_name} proprietario dono agropecuaria MG")
                searches.append(f"{buyer_name} CNPJ socio")
            if farms:
                searches.append(f"{farms[0]} {buyer_name}")
            if companies:
                searches.append(f"{companies[0]} agropecuaria")

            all_results = []
            for sq in searches:
                try:
                    results = await tavily_client.search(query=sq, search_depth="advanced", max_results=5)
                    all_results.extend(results.get("results", []))
                except Exception:
                    continue

            seen_urls = set()
            unique_results = []
            for r in all_results:
                url = r.get("url", "")
                if url not in seen_urls:
                    seen_urls.add(url)
                    unique_results.append({
                        "title": r.get("title", ""),
                        "url": url,
                        "content": r.get("content", "")[:500]
                    })

            # Also search internal memory
            memory_results = []
            try:
                emb_resp = await openai_client.embeddings.create(
                    model="text-embedding-3-small", input=buyer_name
                )
                emb = emb_resp.data[0].embedding
                emb_str = "[" + ",".join(str(x) for x in emb) + "]"
                mem_rows = await conn.fetch("""
                    SELECT content, category FROM auction_memories
                    WHERE 1 - (embedding <=> $1::vector) > 0.2
                    ORDER BY embedding <=> $1::vector LIMIT 5
                """, emb_str)
                memory_results = [{"content": r["content"][:300], "category": r["category"]} for r in mem_rows]
            except Exception:
                pass

            dossier["web_profile"] = {
                "web_results": unique_results[:15],
                "memory_context": memory_results,
                "last_enriched": datetime.now(timezone.utc).isoformat(),
                "total_sources": len(unique_results)
            }

            # Update status to enriquecido
            has_lots = any(e.get("lots") for e in dossier.get("editions", {}).values())
            has_invested = any(e.get("total_invested", 0) > 0 for e in dossier.get("editions", {}).values())
            if has_lots or has_invested:
                dossier["dossier_status"] = "enriquecido"

            await conn.execute("""
                UPDATE buyer_profiles SET dossier_data = $1::jsonb, last_search = NOW()
                WHERE id = $2
            """, json.dumps(dossier, ensure_ascii=False), profile_id)

        return {"status": "enriched", "web_results_count": len(unique_results)}
    except Exception as e:
        logger.error(f"Enrich profile error: {e}")
        return JSONResponse({"error": str(e)}, status_code=500)


@app.get("/api/conversations")
async def list_conversations():
    if not db_pool:
        return JSONResponse({"conversations": []})
    try:
        async with db_pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT id, title, created_at, updated_at FROM conversations ORDER BY updated_at DESC LIMIT 50"
            )
            return {"conversations": [
                {
                    "id": str(r["id"]),
                    "title": r["title"],
                    "created_at": r["created_at"].isoformat(),
                    "updated_at": r["updated_at"].isoformat()
                }
                for r in rows
            ]}
    except Exception as e:
        return JSONResponse({"conversations": [], "error": str(e)})


@app.get("/api/conversations/{conv_id}")
async def get_conversation(conv_id: str):
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        async with db_pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT id, title, messages, created_at, updated_at FROM conversations WHERE id = $1", conv_id
            )
            if not row:
                return JSONResponse({"error": "Conversa nao encontrada"}, status_code=404)
            return {
                "id": str(row["id"]),
                "title": row["title"],
                "messages": json.loads(row["messages"]),
                "created_at": row["created_at"].isoformat(),
                "updated_at": row["updated_at"].isoformat()
            }
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/conversations")
async def save_conversation(request: Request):
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        data = await request.json()
        conv_id = data.get("id")
        messages = data.get("messages", [])
        title = data.get("title", "")

        if not title and messages:
            for m in messages:
                if m.get("role") == "user":
                    title = m["content"][:60]
                    break
            if not title:
                title = "Nova Conversa"

        async with db_pool.acquire() as conn:
            if conv_id:
                await conn.execute("""
                    UPDATE conversations SET messages = $1::jsonb, title = $2, updated_at = NOW()
                    WHERE id = $3
                """, json.dumps(messages), title, conv_id)
                return {"id": conv_id, "title": title, "status": "updated"}
            else:
                row = await conn.fetchrow("""
                    INSERT INTO conversations (title, messages) VALUES ($1, $2::jsonb)
                    RETURNING id
                """, title, json.dumps(messages))
                return {"id": str(row["id"]), "title": title, "status": "created"}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.delete("/api/conversations/{conv_id}")
async def delete_conversation(conv_id: str):
    if not db_pool:
        return JSONResponse({"error": "Database not connected"}, status_code=500)
    try:
        async with db_pool.acquire() as conn:
            await conn.execute("DELETE FROM conversations WHERE id = $1", conv_id)
        return {"status": "deleted"}
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)
