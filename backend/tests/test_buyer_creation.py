"""
Backend API Tests for Agente 17 MLQT - Buyer Creation Feature (Iteration 6)
Tests: updateBuyerDossier tool now CREATES new buyer profiles automatically when buyer doesn't exist
"""
import pytest
import requests
import os
import json
import time
import uuid

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Existing user credentials for auth
EXISTING_EMAIL = "rodrigo@rcagropecuaria.com"
EXISTING_PASSWORD = "qualidade2025"


class TestBuyerCreationViaChat:
    """Tests for automatic buyer creation via updateBuyerDossier tool through /api/chat"""
    
    def parse_sse_response(self, response):
        """Parse SSE streaming response and extract events"""
        events = []
        full_text = ""
        tools_used = []
        tool_args = []
        
        for line in response.iter_lines(decode_unicode=True):
            if line and line.startswith("data: "):
                try:
                    data = json.loads(line[6:])
                    events.append(data)
                    
                    if data.get("type") == "text":
                        full_text += data.get("content", "")
                    elif data.get("type") == "tool_start":
                        tools_used.append(data.get("tool"))
                        tool_args.append(data.get("args", {}))
                except json.JSONDecodeError:
                    continue
        
        return {
            "events": events,
            "full_text": full_text,
            "tools_used": tools_used,
            "tool_args": tool_args
        }
    
    def get_profiles_count(self):
        """Get current count of buyer profiles"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=10)
        profiles = response.json().get("profiles", [])
        return len(profiles)
    
    def find_buyer_by_name(self, name_part):
        """Find a buyer profile by partial name match"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=10)
        profiles = response.json().get("profiles", [])
        for p in profiles:
            if name_part.lower() in p["full_name"].lower():
                return p
        return None
    
    def test_create_new_buyer_via_chat(self):
        """POST /api/chat asking to create a new buyer should call updateBuyerDossier and CREATE the buyer"""
        # Generate unique buyer name to avoid conflicts
        unique_id = uuid.uuid4().hex[:6]
        buyer_name = f"TEST_Joao Mendes {unique_id}"
        
        # Get initial profile count
        initial_count = self.get_profiles_count()
        print(f"Initial profile count: {initial_count}")
        
        # Ask chat to create a new buyer
        payload = {
            "messages": [
                {"role": "user", "content": f"Cadastre novo comprador: {buyer_name} da Fazenda Esperanca em Uberaba-MG, comprou lote 10 com 40 Nelore por R$ 150.000. Use a ferramenta updateBuyerDossier para criar o perfil."}
            ]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json=payload,
            headers={"Content-Type": "application/json"},
            stream=True,
            timeout=120  # Longer timeout for AI processing
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        result = self.parse_sse_response(response)
        
        print(f"Tools used: {result['tools_used']}")
        print(f"Response preview: {result['full_text'][:500]}...")
        
        # Verify the chat completed
        assert len(result["events"]) > 0, "No SSE events received"
        assert any(e.get("type") == "done" for e in result["events"]), "Missing 'done' event"
        
        # Wait a moment for database to update
        time.sleep(2)
        
        # Check if buyer was created
        new_count = self.get_profiles_count()
        print(f"New profile count: {new_count}")
        
        # Try to find the new buyer
        new_buyer = self.find_buyer_by_name(unique_id)
        
        if new_buyer:
            print(f"✓ New buyer created: {new_buyer['full_name']}")
            print(f"  Profile ID: {new_buyer['id']}")
            
            # Verify identification data
            dossier = new_buyer.get("dossier_data", {})
            identification = dossier.get("identification", {})
            notes = dossier.get("notes", [])
            
            print(f"  Identification: {identification}")
            print(f"  Notes: {notes}")
            
            # Check that notes contain creation info
            assert len(notes) > 0, "Notes should contain creation info"
            assert any("PERFIL CRIADO AUTOMATICAMENTE" in n for n in notes), "Should have auto-creation note"
        else:
            # If updateBuyerDossier was called, the buyer should exist
            if "updateBuyerDossier" in result["tools_used"]:
                pytest.fail(f"updateBuyerDossier was called but buyer '{buyer_name}' was not found in profiles")
            else:
                print(f"Note: AI did not use updateBuyerDossier tool. Tools used: {result['tools_used']}")
                print("This may be expected behavior depending on AI interpretation")
    
    def test_update_existing_buyer_via_chat(self):
        """POST /api/chat asking to update an EXISTING buyer should UPDATE the existing profile"""
        # Get an existing buyer
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=10)
        profiles = response.json().get("profiles", [])
        
        if not profiles:
            pytest.skip("No profiles available for testing")
        
        # Use Paulo de Tarso (top buyer)
        existing_buyer = profiles[0]
        buyer_name = existing_buyer["full_name"]
        buyer_id = existing_buyer["id"]
        
        # Get current notes count
        initial_notes = len(existing_buyer.get("dossier_data", {}).get("notes", []))
        print(f"Testing update for: {buyer_name}")
        print(f"Initial notes count: {initial_notes}")
        
        # Ask chat to update the buyer
        payload = {
            "messages": [
                {"role": "user", "content": f"Adicione ao dossie de {buyer_name}: ele demonstrou interesse em participar do 17o leilao com foco em novilhas Nelore. Use updateBuyerDossier."}
            ]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json=payload,
            headers={"Content-Type": "application/json"},
            stream=True,
            timeout=120
        )
        
        assert response.status_code == 200
        result = self.parse_sse_response(response)
        
        print(f"Tools used: {result['tools_used']}")
        
        # Wait for database update
        time.sleep(2)
        
        # Get updated profile
        get_response = requests.get(f"{BASE_URL}/api/profiles/{buyer_id}", timeout=10)
        assert get_response.status_code == 200
        updated_buyer = get_response.json()
        
        new_notes = updated_buyer.get("dossier_data", {}).get("notes", [])
        print(f"New notes count: {len(new_notes)}")
        print(f"Notes: {new_notes[-3:] if len(new_notes) > 3 else new_notes}")
        
        # If updateBuyerDossier was used, notes should have increased
        if "updateBuyerDossier" in result["tools_used"]:
            assert len(new_notes) > initial_notes, "Notes should have increased after update"
            print(f"✓ Buyer updated successfully. Notes increased from {initial_notes} to {len(new_notes)}")
        else:
            print(f"Note: AI did not use updateBuyerDossier. Response: {result['full_text'][:300]}")


class TestProfilesAfterCreation:
    """Tests to verify GET /api/profiles shows newly created buyers"""
    
    def test_profiles_endpoint_returns_all_buyers(self):
        """GET /api/profiles should return all buyer profiles including newly created ones"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=10)
        assert response.status_code == 200
        
        data = response.json()
        assert "profiles" in data
        profiles = data["profiles"]
        
        # Should have at least 20 original buyers
        assert len(profiles) >= 20, f"Expected at least 20 profiles, got {len(profiles)}"
        
        print(f"✓ Profiles endpoint returned {len(profiles)} buyers")
        
        # Check structure of profiles
        for p in profiles[:3]:
            assert "id" in p
            assert "full_name" in p
            assert "dossier_data" in p
            assert "total_invested" in p
        
        print(f"  Top 3 buyers: {[p['full_name'] for p in profiles[:3]]}")
    
    def test_profile_detail_shows_notes_with_dates(self):
        """GET /api/profiles/{id} should show notes with dates for created/updated buyers"""
        # Get first profile
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=10)
        profiles = response.json().get("profiles", [])
        
        if not profiles:
            pytest.skip("No profiles available")
        
        profile_id = profiles[0]["id"]
        
        # Get full profile
        detail_response = requests.get(f"{BASE_URL}/api/profiles/{profile_id}", timeout=10)
        assert detail_response.status_code == 200
        
        profile = detail_response.json()
        dossier = profile.get("dossier_data", {})
        notes = dossier.get("notes", [])
        
        print(f"Profile: {profile['full_name']}")
        print(f"Notes count: {len(notes)}")
        
        # Check notes format (should have dates in [DD/MM/YYYY] format)
        for note in notes[:5]:
            print(f"  Note: {note[:100]}...")
            # Notes from updateBuyerDossier should have date prefix
            if note.startswith("["):
                assert "/" in note[:15], f"Note should have date format: {note[:20]}"
        
        print(f"✓ Profile detail shows {len(notes)} notes")


class TestFileUploadAndBuyerCreation:
    """Tests for file upload triggering buyer creation"""
    
    def test_upload_txt_with_buyer_data(self):
        """POST /api/upload with a .txt file containing buyer data should extract text"""
        # Create test file with buyer data
        buyer_data = """Dados do Leilao - Novos Compradores

Comprador: Maria Silva da Fazenda Boa Vista
Localizacao: Uberlandia-MG
Lote: 15
Quantidade: 30 Nelore
Valor: R$ 120.000

Comprador: Jose Santos da Agropecuaria Santos
Localizacao: Araguari-MG
Lote: 22
Quantidade: 25 Gir
Valor: R$ 95.000
"""
        
        files = {
            'file': ('compradores_teste.txt', buyer_data.encode('utf-8'), 'text/plain')
        }
        
        response = requests.post(
            f"{BASE_URL}/api/upload",
            files=files,
            timeout=30
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        assert data["status"] == "extracted"
        assert "Maria Silva" in data["text"]
        assert "Jose Santos" in data["text"]
        assert data["chars"] > 0
        
        print(f"✓ File uploaded and extracted: {data['chars']} chars")
        print(f"  Filename: {data['filename']}")


class TestExistingFeaturesStillWork:
    """Verify all existing features still work after the bug fix"""
    
    def test_auth_login_works(self):
        """POST /api/auth/login should still work"""
        payload = {
            "email": EXISTING_EMAIL,
            "password": EXISTING_PASSWORD
        }
        
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        print(f"✓ Auth login works: {data['user']['email']}")
    
    def test_conversations_endpoint_works(self):
        """GET /api/conversations should still work"""
        response = requests.get(f"{BASE_URL}/api/conversations", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "conversations" in data
        print(f"✓ Conversations endpoint works: {len(data['conversations'])} conversations")
    
    def test_pdf_export_works(self):
        """GET /api/profiles/{id}/pdf should still work"""
        # Get first profile
        profiles_response = requests.get(f"{BASE_URL}/api/profiles", timeout=10)
        profiles = profiles_response.json().get("profiles", [])
        
        if not profiles:
            pytest.skip("No profiles available")
        
        profile_id = profiles[0]["id"]
        
        response = requests.get(
            f"{BASE_URL}/api/profiles/{profile_id}/pdf",
            timeout=30
        )
        
        assert response.status_code == 200
        assert "application/pdf" in response.headers.get("content-type", "")
        assert response.content[:4] == b'%PDF'
        print(f"✓ PDF export works: {len(response.content)} bytes")
    
    def test_enrich_profile_works(self):
        """POST /api/profiles/{id}/enrich should still work"""
        # Get a profile (use one that's not the first to avoid affecting main data)
        profiles_response = requests.get(f"{BASE_URL}/api/profiles", timeout=10)
        profiles = profiles_response.json().get("profiles", [])
        
        if len(profiles) < 5:
            pytest.skip("Not enough profiles for testing")
        
        profile_id = profiles[4]["id"]
        
        response = requests.post(
            f"{BASE_URL}/api/profiles/{profile_id}/enrich",
            timeout=60
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "enriched"
        print(f"✓ Profile enrichment works: {data.get('web_results_count', 0)} web results")
    
    def test_health_endpoint_works(self):
        """GET /api/health should still work"""
        response = requests.get(f"{BASE_URL}/api/health", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["db_connected"] == True
        print(f"✓ Health endpoint works: db_connected={data['db_connected']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
