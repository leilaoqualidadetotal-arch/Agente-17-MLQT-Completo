"""
Clean up RAG memories: remove incorrect buyer entries, farm-as-buyer entries, test data.
Also removes empty 17th edition from Paulo de Tarso.
"""
import asyncio
import json
import os
import asyncpg
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv('/app/backend/.env')
DATABASE_URL = os.environ.get("DATABASE_URL")

# Memory IDs to delete (bad data)
DELETE_MEMORY_PATTERNS = [
    # Farm names incorrectly stored as buyers
    "Novo comprador: Villa Canabrava",
    "Novo comprador: Terra Nova",
    "Novo comprador: Olhos D",
    "Novo comprador: Jequitaí",
    "Novo comprador: Fazenda Agropecuária Mariana",
    # Duplicates/old entries
    "Novo comprador: Pecuaria Retiro Velho",
    "Novo comprador cadastrado: Pecuaria Retiro Velho",
    "Novo comprador: Hugo Andreany Rocha",
    "Novo comprador cadastrado: Hugo Andreany Rocha",
    "Novo comprador cadastrado: José Otávio dos Santos",  # Duplicate accent
    "Novo comprador: Paulo de Tarso Pereira David",  # Old format
    "Novo comprador cadastrado: Paulo de Tarso Pereira David",  # Old format
    # Test data
    "TEST_Joao Mendes",
    "Carlos Eduardo Silva",
]

async def run():
    pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=1, max_size=3)
    today = datetime.now(timezone.utc).strftime('%d/%m/%Y %H:%M')

    async with pool.acquire() as conn:
        # STEP 1: Clean memories
        print("=" * 60)
        print("STEP 1: Limpando memorias incorretas...")
        print("=" * 60)
        
        mems = await conn.fetch("SELECT id, content, category FROM auction_memories")
        deleted = 0
        for m in mems:
            content = m["content"]
            for pattern in DELETE_MEMORY_PATTERNS:
                if pattern.lower() in content.lower():
                    await conn.execute("DELETE FROM auction_memories WHERE id = $1", m["id"])
                    print(f"  DELETADO: [{m['category']}] {content[:80]}...")
                    deleted += 1
                    break
        
        print(f"\n  >> {deleted} memorias deletadas")
        
        # STEP 2: Remove empty 17th edition from Paulo de Tarso
        print(f"\n{'='*60}")
        print("STEP 2: Removendo 17a edicao vazia...")
        print("=" * 60)
        
        rows = await conn.fetch("SELECT id, full_name, dossier_data FROM buyer_profiles")
        for r in rows:
            dd = json.loads(r["dossier_data"]) if r["dossier_data"] else {}
            eds = dd.get("editions", {})
            changed = False
            
            # Remove empty editions
            for ek in list(eds.keys()):
                ev = eds[ek]
                if ev.get("total_invested", 0) == 0 and ev.get("total_lots", 0) == 0:
                    print(f"  Removendo {ek}a vazia de: {r['full_name']}")
                    del eds[ek]
                    changed = True
            
            if changed:
                dd["editions"] = eds
                # Recalculate
                oh = dd.get("overall_history", {})
                all_ed_keys = sorted([int(k) for k in eds.keys()])
                oh["editions_participated"] = all_ed_keys
                oh["first_participation"] = all_ed_keys[0] if all_ed_keys else None
                oh["last_participation"] = all_ed_keys[-1] if all_ed_keys else None
                oh["total_invested_all_time"] = sum(e.get("total_invested", 0) for e in eds.values())
                oh["total_lots_all_time"] = sum(e.get("total_lots", 0) for e in eds.values())
                oh["total_animals_all_time"] = sum(e.get("total_animals", 0) for e in eds.values())
                n_eds = len(all_ed_keys)
                oh["recurrence_level"] = "alto" if n_eds >= 3 else "medio" if n_eds == 2 else "baixo"
                dd["overall_history"] = oh
                
                cl = dd.get("changelog", [])
                cl.append({"date": today, "action": "cleaned", "details": "Edicoes vazias removidas"})
                dd["changelog"] = cl
                
                await conn.execute(
                    "UPDATE buyer_profiles SET dossier_data = $1::jsonb WHERE id = $2",
                    json.dumps(dd, ensure_ascii=False), str(r["id"])
                )
        
        # STEP 3: Count remaining memories
        print(f"\n{'='*60}")
        print("STEP 3: Estado final das memorias")
        print("=" * 60)
        mems = await conn.fetch("SELECT category, COUNT(*) as cnt FROM auction_memories GROUP BY category ORDER BY category")
        total = sum(m["cnt"] for m in mems)
        print(f"Total memorias restantes: {total}")
        for m in mems:
            print(f"  {m['category']}: {m['cnt']}")
        
        # STEP 4: Final profile count
        profiles = await conn.fetch("SELECT COUNT(*) as cnt FROM buyer_profiles")
        print(f"\nTotal perfis: {profiles[0]['cnt']}")
    
    await pool.close()
    print("\nLimpeza de memorias completa!")

if __name__ == "__main__":
    asyncio.run(run())
