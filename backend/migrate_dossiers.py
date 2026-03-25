"""
MIGRATION SCRIPT - Reestrutura todos os dossies para o novo formato multi-edicao
"""
import os
import json
import asyncio
import asyncpg
from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.environ.get("DATABASE_URL")

# Identity consolidation - merge known duplicates
IDENTITY_MERGES = {
    "Paulo de Tarso Pereira David": "Paulo de Tarso Pereira Davi",
    "Hugo Andreany Rocha": "Hugo Andreani",
    "Pecuaria Retiro Velho": "Jaques Rodrigues",
    "José Otávio dos Santos": "Jose Otavio dos Santos",
    "Jose Otávio dos Santos": "Jose Otavio dos Santos",
}

# Known test entries to remove
TEST_ENTRIES = ["TEST_Joao Mendes", "Carlos Eduardo Silva"]


def build_new_dossier(old_data, full_name, merged_from=None):
    """Convert old format dossier to new multi-edition format"""
    old_id = old_data.get("identification", {})
    old_ph = old_data.get("purchase_history", {})
    old_pa = old_data.get("potential_analysis", {})
    old_ee = old_data.get("event_engagement", {})
    old_wp = old_data.get("web_profile")
    old_notes = old_data.get("notes", [])

    # Detect edition from old data
    event = old_ph.get("event", "")
    edition_num = None
    if "14" in event:
        edition_num = 14
    elif "15" in event:
        edition_num = 15
    elif "16" in event:
        edition_num = 16

    # Also check notes for edition references
    for note in old_notes:
        if "14" in str(note) and not edition_num:
            edition_num = 14

    new_dossier = {
        "identity": {
            "full_name": full_name,
            "aliases": list(set(filter(None, [merged_from]))) if merged_from else [],
            "companies": old_id.get("companies", []),
            "economic_group": "",
            "farms": old_id.get("farms", []),
            "city": "",
            "state": "",
            "region": "",
            "segment": "Pecuaria",
            "contact": "",
            "social_media": {},
            "confidence_notes": ""
        },
        "executive_summary": "",
        "overall_history": {
            "editions_participated": [],
            "total_invested_all_time": 0,
            "total_lots_all_time": 0,
            "total_animals_all_time": 0,
            "recurrence_level": "novo",
            "first_participation": None,
            "last_participation": None
        },
        "editions": {},
        "comparative_analysis": {
            "investment_trend": "",
            "volume_trend": "",
            "breed_preference_changes": "",
            "behavior_changes": "",
            "growth_rate": ""
        },
        "web_profile": old_wp if old_wp else None,
        "strategic_analysis": {
            "relevance": "",
            "commercial_potential": old_pa.get("buyer_type", ""),
            "recurrence_grade": "",
            "historical_importance": "",
            "relationship_indicators": "",
            "approach_opportunities": "",
            "attention_points": "",
            "information_gaps": []
        },
        "dossier_status": "incompleto",
        "status_reason": "Migrado do formato antigo. Pendente enriquecimento web e consolidacao.",
        "changelog": [
            {
                "date": datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M"),
                "action": "migrated",
                "details": "Dossie migrado para formato multi-edicao v2"
            }
        ]
    }

    # Parse location from old data
    loc = old_id.get("location", "")
    if loc:
        parts = loc.replace("-", " ").split()
        if len(parts) >= 2 and len(parts[-1]) == 2:
            new_dossier["identity"]["state"] = parts[-1].upper()
            new_dossier["identity"]["city"] = " ".join(parts[:-1]).strip()
        else:
            new_dossier["identity"]["city"] = loc

    if old_id.get("role"):
        new_dossier["identity"]["segment"] = old_id["role"]

    # Build edition data
    if edition_num and old_ph.get("lots"):
        ed_data = {
            "event_name": old_ph.get("event", f"{edition_num}o Leilao Qualidade Total"),
            "total_invested": old_ph.get("total_invested", 0),
            "total_lots": old_ph.get("total_lots", 0),
            "total_animals": old_ph.get("total_animals", 0),
            "avg_price_per_animal": old_pa.get("avg_price_per_animal", 0),
            "preferred_breeds": old_ph.get("preferred_breeds", []),
            "preferred_type": old_ph.get("preferred_type", ""),
            "lots": old_ph.get("lots", []),
            "awards": old_ee.get("awards", []),
            "notes": old_pa.get("notes", ""),
            "special_mentions": old_ee.get("memorial", "")
        }
        new_dossier["editions"][str(edition_num)] = ed_data

        new_dossier["overall_history"]["editions_participated"] = [edition_num]
        new_dossier["overall_history"]["total_invested_all_time"] = ed_data["total_invested"]
        new_dossier["overall_history"]["total_lots_all_time"] = ed_data["total_lots"]
        new_dossier["overall_history"]["total_animals_all_time"] = ed_data["total_animals"]
        new_dossier["overall_history"]["first_participation"] = edition_num
        new_dossier["overall_history"]["last_participation"] = edition_num

    elif edition_num:
        # Has edition reference but no structured lot data (14th auction entries)
        info_text = ""
        for note in old_notes:
            if isinstance(note, str):
                info_text += note + "\n"

        ed_data = {
            "event_name": f"{edition_num}o Leilao Qualidade Total",
            "total_invested": 0,
            "total_lots": 0,
            "total_animals": 0,
            "avg_price_per_animal": 0,
            "preferred_breeds": [],
            "preferred_type": "",
            "lots": [],
            "awards": [],
            "notes": info_text.strip(),
            "special_mentions": ""
        }
        new_dossier["editions"][str(edition_num)] = ed_data
        new_dossier["overall_history"]["editions_participated"] = [edition_num]
        new_dossier["overall_history"]["first_participation"] = edition_num
        new_dossier["overall_history"]["last_participation"] = edition_num

    # Legacy notes
    if old_notes:
        filtered = [n for n in old_notes if "PERFIL CRIADO AUTOMATICAMENTE" not in str(n)]
        if filtered:
            new_dossier["changelog"].append({
                "date": datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M"),
                "action": "legacy_notes",
                "details": "; ".join([str(n) for n in filtered])
            })

    # Determine recurrence
    editions = new_dossier["overall_history"]["editions_participated"]
    if len(editions) >= 3:
        new_dossier["overall_history"]["recurrence_level"] = "alto"
    elif len(editions) == 2:
        new_dossier["overall_history"]["recurrence_level"] = "medio"
    elif len(editions) == 1:
        new_dossier["overall_history"]["recurrence_level"] = "baixo"

    # Determine status
    has_lots = any(ed.get("lots") for ed in new_dossier["editions"].values())
    has_web = new_dossier["web_profile"] is not None
    if has_lots and has_web:
        new_dossier["dossier_status"] = "enriquecido"
        new_dossier["status_reason"] = "Possui dados estruturados e pesquisa web"
    elif has_lots:
        new_dossier["dossier_status"] = "parcial"
        new_dossier["status_reason"] = "Possui dados de lotes mas falta enriquecimento web"
    else:
        new_dossier["dossier_status"] = "incompleto"
        new_dossier["status_reason"] = "Falta dados estruturados de lotes e enriquecimento web"

    # Gaps
    gaps = []
    if not new_dossier["identity"]["city"]:
        gaps.append("Cidade/localizacao desconhecida")
    if not new_dossier["identity"]["companies"]:
        gaps.append("Empresa/grupo economico desconhecido")
    if not has_web:
        gaps.append("Pesquisa web nao realizada")
    if not has_lots:
        gaps.append("Dados detalhados de lotes ausentes")
    if len(editions) < 2:
        gaps.append("Participacao em apenas 1 edicao conhecida")
    new_dossier["strategic_analysis"]["information_gaps"] = gaps

    return new_dossier


def merge_dossiers(primary, secondary_old, secondary_name):
    """Merge secondary buyer data into primary dossier"""
    # Add alias
    if secondary_name not in primary["identity"]["aliases"]:
        primary["identity"]["aliases"].append(secondary_name)

    # Merge identity fields
    sec_id = secondary_old.get("identification", {})
    for company in sec_id.get("companies", []):
        if company and company not in primary["identity"]["companies"]:
            primary["identity"]["companies"].append(company)
    for farm in sec_id.get("farms", []):
        if farm and farm not in primary["identity"]["farms"]:
            primary["identity"]["farms"].append(farm)
    if sec_id.get("location") and not primary["identity"]["city"]:
        loc = sec_id["location"]
        parts = loc.replace("-", " ").split()
        if len(parts) >= 2 and len(parts[-1]) == 2:
            primary["identity"]["state"] = parts[-1].upper()
            primary["identity"]["city"] = " ".join(parts[:-1]).strip()

    # Merge edition data
    sec_ph = secondary_old.get("purchase_history", {})
    sec_event = sec_ph.get("event", "")
    sec_edition = None
    if "14" in sec_event:
        sec_edition = 14
    elif "16" in sec_event:
        sec_edition = 16

    sec_notes = secondary_old.get("notes", [])
    for note in sec_notes:
        if "14" in str(note) and not sec_edition:
            sec_edition = 14

    if sec_edition:
        ed_key = str(sec_edition)
        if ed_key not in primary["editions"]:
            info_text = "; ".join([str(n) for n in sec_notes]) if sec_notes else ""
            ed_data = {
                "event_name": sec_ph.get("event", f"{sec_edition}o Leilao Qualidade Total"),
                "total_invested": sec_ph.get("total_invested", 0),
                "total_lots": sec_ph.get("total_lots", 0),
                "total_animals": sec_ph.get("total_animals", 0),
                "avg_price_per_animal": secondary_old.get("potential_analysis", {}).get("avg_price_per_animal", 0),
                "preferred_breeds": sec_ph.get("preferred_breeds", []),
                "preferred_type": sec_ph.get("preferred_type", ""),
                "lots": sec_ph.get("lots", []),
                "awards": secondary_old.get("event_engagement", {}).get("awards", []),
                "notes": info_text,
                "special_mentions": ""
            }
            primary["editions"][ed_key] = ed_data

            # Update overall history
            if sec_edition not in primary["overall_history"]["editions_participated"]:
                primary["overall_history"]["editions_participated"].append(sec_edition)
                primary["overall_history"]["editions_participated"].sort()
            primary["overall_history"]["total_invested_all_time"] += ed_data["total_invested"]
            primary["overall_history"]["total_lots_all_time"] += ed_data["total_lots"]
            primary["overall_history"]["total_animals_all_time"] += ed_data["total_animals"]

            first = primary["overall_history"]["first_participation"]
            last = primary["overall_history"]["last_participation"]
            if first is None or sec_edition < first:
                primary["overall_history"]["first_participation"] = sec_edition
            if last is None or sec_edition > last:
                primary["overall_history"]["last_participation"] = sec_edition
        else:
            # Edition already exists - append notes
            existing_notes = primary["editions"][ed_key].get("notes", "")
            extra = "; ".join([str(n) for n in sec_notes])
            if extra and extra not in existing_notes:
                primary["editions"][ed_key]["notes"] = (existing_notes + "\n" + extra).strip()

    primary["changelog"].append({
        "date": datetime.now(timezone.utc).strftime("%d/%m/%Y %H:%M"),
        "action": "merged",
        "details": f"Dados de '{secondary_name}' consolidados neste perfil"
    })

    # Recalculate recurrence
    editions = primary["overall_history"]["editions_participated"]
    if len(editions) >= 3:
        primary["overall_history"]["recurrence_level"] = "alto"
    elif len(editions) == 2:
        primary["overall_history"]["recurrence_level"] = "medio"

    return primary


async def migrate():
    print("=== MIGRACAO PARA FORMATO MULTI-EDICAO V2 ===\n")
    pool = await asyncpg.create_pool(dsn=DATABASE_URL, min_size=1, max_size=3)

    async with pool.acquire() as conn:
        rows = await conn.fetch("SELECT id, full_name, dossier_data, social_handles FROM buyer_profiles ORDER BY full_name")
        print(f"Total de perfis antes: {len(rows)}\n")

        # Phase 1: Build all dossiers
        profiles = {}
        ids_to_delete = []

        for r in rows:
            name = r["full_name"]
            old_data = json.loads(r["dossier_data"]) if r["dossier_data"] else {}

            # Skip test entries
            if name in TEST_ENTRIES:
                ids_to_delete.append(str(r["id"]))
                print(f"  REMOVER: {name} (teste)")
                continue

            # Check if this should be merged into another
            canonical = IDENTITY_MERGES.get(name)
            if canonical:
                # Will be merged later
                continue

            profiles[name] = {
                "id": str(r["id"]),
                "old_data": old_data,
                "new_dossier": build_new_dossier(old_data, name)
            }

        # Phase 2: Merge duplicates
        for secondary_name, primary_name in IDENTITY_MERGES.items():
            secondary_row = next((r for r in rows if r["full_name"] == secondary_name), None)
            if secondary_row and primary_name in profiles:
                sec_old = json.loads(secondary_row["dossier_data"]) if secondary_row["dossier_data"] else {}
                profiles[primary_name]["new_dossier"] = merge_dossiers(
                    profiles[primary_name]["new_dossier"], sec_old, secondary_name
                )
                ids_to_delete.append(str(secondary_row["id"]))
                print(f"  MERGE: {secondary_name} -> {primary_name}")

        # Phase 3: Generate comparative analysis for multi-edition buyers
        for name, data in profiles.items():
            d = data["new_dossier"]
            editions = d["editions"]
            if len(editions) >= 2:
                sorted_eds = sorted(editions.keys(), key=int)
                first_ed = editions[sorted_eds[0]]
                last_ed = editions[sorted_eds[-1]]

                inv_first = first_ed.get("total_invested", 0)
                inv_last = last_ed.get("total_invested", 0)

                if inv_first > 0 and inv_last > 0:
                    growth = ((inv_last - inv_first) / inv_first * 100) if inv_first > 0 else 0
                    d["comparative_analysis"]["investment_trend"] = f"{'Crescimento' if growth > 0 else 'Reducao'} de {abs(growth):.0f}% entre {sorted_eds[0]}a e {sorted_eds[-1]}a edicao"
                    d["comparative_analysis"]["growth_rate"] = f"{growth:.0f}%"

                animals_first = first_ed.get("total_animals", 0)
                animals_last = last_ed.get("total_animals", 0)
                if animals_first > 0 and animals_last > 0:
                    vol_growth = ((animals_last - animals_first) / animals_first * 100)
                    d["comparative_analysis"]["volume_trend"] = f"{'Aumento' if vol_growth > 0 else 'Reducao'} de {abs(vol_growth):.0f}% no volume entre edicoes"

                breeds_first = set(first_ed.get("preferred_breeds", []))
                breeds_last = set(last_ed.get("preferred_breeds", []))
                if breeds_first != breeds_last:
                    d["comparative_analysis"]["breed_preference_changes"] = f"Mudanca de {breeds_first or 'N/A'} para {breeds_last or 'N/A'}"

                d["dossier_status"] = "parcial" if d["dossier_status"] == "incompleto" else d["dossier_status"]

        # Phase 4: Write to database
        print(f"\n--- Aplicando migracoes ---")

        # Delete test entries and merged duplicates
        for del_id in ids_to_delete:
            await conn.execute("DELETE FROM buyer_profiles WHERE id = $1", del_id)

        # Update remaining profiles
        updated = 0
        for name, data in profiles.items():
            await conn.execute(
                "UPDATE buyer_profiles SET dossier_data = $1::jsonb, last_search = NOW() WHERE id = $2",
                json.dumps(data["new_dossier"], ensure_ascii=False), data["id"]
            )
            updated += 1
            status = data["new_dossier"]["dossier_status"]
            editions = data["new_dossier"]["overall_history"]["editions_participated"]
            total = data["new_dossier"]["overall_history"]["total_invested_all_time"]
            print(f"  OK: {name[:40]:40s} | Ed: {editions} | R$ {total:>12,.0f} | Status: {status}")

        # Final count
        final_rows = await conn.fetch("SELECT COUNT(*) as c FROM buyer_profiles")
        print(f"\nTotal apos migracao: {final_rows[0]['c']}")
        print(f"Removidos: {len(ids_to_delete)}")
        print(f"Atualizados: {updated}")

    await pool.close()
    print("\n=== MIGRACAO CONCLUIDA ===")


if __name__ == "__main__":
    asyncio.run(migrate())
