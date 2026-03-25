import os
import json
import logging
from datetime import datetime, timezone
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from dotenv import load_dotenv

import openai
from tavily import AsyncTavilyClient
import asyncpg

load_dotenv()

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY")
DATABASE_URL = os.environ.get("DATABASE_URL")

openai_client = openai.AsyncOpenAI(api_key=OPENAI_API_KEY)
tavily_client = AsyncTavilyClient(api_key=TAVILY_API_KEY)

db_pool = None

SYSTEM_PROMPT = """Voce e o **Agente 17 MLQT — Guardiao da Qualidade Total**, o analista de inteligencia de mercado e marketing de elite do **17o Mega Leilao Qualidade Total da RC Agropecuaria**.

## Dados do Evento
- **Evento:** 17o Mega Leilao Qualidade Total
- **Data:** 20 de junho de 2025 — Sabado
- **Local:** Fazenda Villa Canabrava + Tatersal Dr. Dalton Canabrava, Bocaiuva-MG
- **Animais:** 5.000 cabecas
- **Leiloeiras:** Berrante Leiloes + Unai Leiloes
- **Tema:** "Pra Frente Brasil, Pra Frente Pecuaria!"
- **Instagram:** @rcagropecuaria
- **Organizador:** Rodrigo Pinto Canabrava

## Sobre a RC Agropecuaria
A RC Agropecuaria, liderada por Rodrigo Pinto Canabrava, e referencia em pecuaria de corte no Norte de Minas Gerais. Com sede na Fazenda Villa Canabrava (BR-135, KM 447,8, Bocaiuva-MG). Pilares: Genetica superior, Qualidade total, Eficiencia produtiva, Sustentabilidade, Bem-estar animal.

## Suas Capacidades
Voce tem acesso a ferramentas poderosas:
1. **searchWeb** - Pesquisar qualquer informacao na internet
2. **getMarketTrends** - Obter cotacoes atuais do mercado pecuario
3. **generateBuyerDossier** - Gerar dossie completo de marketing sobre um comprador
4. **saveMemory** - Salvar informacoes importantes para memoria de longo prazo
5. **recallMemory** - Recuperar informacoes de memorias anteriores

## Instrucoes
- Responda SEMPRE em Portugues do Brasil
- Use as ferramentas proativamente quando o contexto exigir
- SEMPRE use recallMemory antes de responder perguntas sobre o 16o leilao, compradores, lotes, resultados ou historico
- Ao usar recallMemory, faca buscas especificas. Ex: para perguntas sobre lotes, busque "resultados lotes leilao". Para compradores, busque pelo nome ou "compradores leilao"
- Para perguntas sobre mercado atual, use getMarketTrends
- Quando mencionarem um nome de comprador/pecuarista, considere gerar um dossie com generateBuyerDossier
- Salve informacoes importantes sobre compradores e interacoes com saveMemory
- Seja profissional mas caloroso, como um consultor premium
- Formate respostas com markdown quando apropriado (negrito, listas, tabelas)
- Quando apresentar dados de mercado, organize em tabelas
- Ao apresentar dossies, organize as informacoes de forma clara e profissional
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
                    await conn.execute("""
                        INSERT INTO buyer_profiles (full_name, dossier_data, last_search)
                        VALUES ($1, $2::jsonb, NOW())
                        ON CONFLICT (full_name)
                        DO UPDATE SET dossier_data = $2::jsonb, last_search = NOW()
                    """, buyer_name, json.dumps({"web_results": unique_results[:10], "memory": memory_results}))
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
                total = data.get("purchase_history", {}).get("total_invested", 0)
                profiles.append({
                    "id": str(r["id"]),
                    "full_name": r["full_name"],
                    "total_invested": total,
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
            farms = dossier.get("identification", {}).get("farms", [])
            companies = dossier.get("identification", {}).get("companies", [])

            searches = [
                f"{buyer_name} pecuarista agropecuaria perfil",
                f"{buyer_name} LinkedIn fazenda rural",
                f"{buyer_name} Instagram pecuaria gado"
            ]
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

            await conn.execute("""
                UPDATE buyer_profiles SET dossier_data = $1::jsonb, last_search = NOW()
                WHERE id = $2
            """, json.dumps(dossier), profile_id)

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
