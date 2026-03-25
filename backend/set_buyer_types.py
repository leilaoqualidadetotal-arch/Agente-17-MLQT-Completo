"""Set buyer_type for 16th edition profiles that don't have it."""
import asyncio
import json
import os
import asyncpg
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.environ.get("DATABASE_URL")

# 16th edition profiles that are empresas/fazendas
EMPRESA_PROFILES = ["Junco Agropastoril"]

async def run():
    pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=1, max_size=3)
    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT id, full_name, dossier_data FROM buyer_profiles")
        updated = 0
        for r in rows:
            dd = json.loads(r["dossier_data"]) if r["dossier_data"] else {}
            identity = dd.get("identity", {})
            if identity.get("buyer_type"):
                continue
            
            name = r["full_name"]
            if name in EMPRESA_PROFILES:
                identity["buyer_type"] = "empresa"
                identity["segment"] = identity.get("segment") or "Empresa Agropecuaria"
                companies = identity.get("companies", [])
                if name not in companies:
                    companies.append(name)
                identity["companies"] = companies
            else:
                identity["buyer_type"] = "pessoa"
                identity["segment"] = identity.get("segment") or "Pecuarista"
            
            dd["identity"] = identity
            await conn.execute(
                "UPDATE buyer_profiles SET dossier_data = $1::jsonb WHERE id = $2",
                json.dumps(dd, ensure_ascii=False), str(r["id"])
            )
            updated += 1
            print(f"  {name}: type={identity['buyer_type']}")
        
        print(f"\nAtualizado {updated} perfis com buyer_type")
    await pool.close()

if __name__ == "__main__":
    asyncio.run(run())
