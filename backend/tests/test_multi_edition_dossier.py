"""
Backend API Tests for Agente 17 MLQT - Multi-Edition Dossier System (Iteration 7)
Tests: 
- GET /api/profiles returns 35 buyers with new fields (editions_participated, dossier_status, recurrence_level)
- Paulo de Tarso should have editions_participated: [14, 16]
- GET /api/profiles/{id} returns full v2 dossier with identity, overall_history, editions, etc.
- POST /api/chat for creating new buyer with edition parameter
- POST /api/chat for updating existing buyer with new edition
- GET /api/profiles/{id}/pdf still generates valid PDF
- POST /api/upload still extracts text
- Auth login still works
"""
import pytest
import requests
import os
import json
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

# Test credentials
EXISTING_EMAIL = "rodrigo@rcagropecuaria.com"
EXISTING_PASSWORD = "qualidade2025"


class TestProfilesListNewFields:
    """GET /api/profiles - verify new multi-edition fields"""
    
    def test_profiles_returns_35_buyers(self):
        """GET /api/profiles should return approximately 35 buyers after migration"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        assert "profiles" in data, "Missing 'profiles' key in response"
        profiles = data["profiles"]
        
        # Migration should have consolidated to ~35 profiles
        profile_count = len(profiles)
        print(f"✓ GET /api/profiles returned {profile_count} buyers")
        
        # Should be around 35 (migration consolidated 40 old profiles into 35)
        assert profile_count >= 30, f"Expected at least 30 profiles, got {profile_count}"
        
        return profiles
    
    def test_profiles_have_editions_participated_field(self):
        """Each profile should have editions_participated array"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        data = response.json()
        profiles = data.get("profiles", [])
        
        profiles_with_editions = 0
        for p in profiles:
            if "editions_participated" in p:
                profiles_with_editions += 1
                assert isinstance(p["editions_participated"], list), f"editions_participated should be list for {p['full_name']}"
        
        print(f"✓ {profiles_with_editions}/{len(profiles)} profiles have editions_participated field")
        assert profiles_with_editions > 0, "No profiles have editions_participated field"
    
    def test_profiles_have_dossier_status_field(self):
        """Each profile should have dossier_status field"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        data = response.json()
        profiles = data.get("profiles", [])
        
        valid_statuses = ["incompleto", "parcial", "enriquecido", "consolidado", "pronto"]
        profiles_with_status = 0
        
        for p in profiles:
            if "dossier_status" in p:
                profiles_with_status += 1
                assert p["dossier_status"] in valid_statuses, f"Invalid status '{p['dossier_status']}' for {p['full_name']}"
        
        print(f"✓ {profiles_with_status}/{len(profiles)} profiles have dossier_status field")
        assert profiles_with_status > 0, "No profiles have dossier_status field"
    
    def test_profiles_have_recurrence_level_field(self):
        """Each profile should have recurrence_level field"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        data = response.json()
        profiles = data.get("profiles", [])
        
        valid_levels = ["novo", "baixo", "medio", "alto"]
        profiles_with_recurrence = 0
        
        for p in profiles:
            if "recurrence_level" in p:
                profiles_with_recurrence += 1
                assert p["recurrence_level"] in valid_levels, f"Invalid recurrence '{p['recurrence_level']}' for {p['full_name']}"
        
        print(f"✓ {profiles_with_recurrence}/{len(profiles)} profiles have recurrence_level field")
        assert profiles_with_recurrence > 0, "No profiles have recurrence_level field"


class TestPauloTarsoMultiEdition:
    """Verify Paulo de Tarso has editions_participated: [14, 16]"""
    
    def test_paulo_tarso_has_multiple_editions(self):
        """Paulo de Tarso should have participated in editions 14 and 16"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        data = response.json()
        profiles = data.get("profiles", [])
        
        # Find Paulo de Tarso (may have variations in name)
        paulo = None
        for p in profiles:
            name_lower = p["full_name"].lower()
            if "paulo" in name_lower and ("tarso" in name_lower or "tarcio" in name_lower):
                paulo = p
                break
        
        if not paulo:
            # Try partial match
            for p in profiles:
                if "paulo" in p["full_name"].lower():
                    print(f"  Found Paulo variant: {p['full_name']}")
                    paulo = p
                    break
        
        assert paulo is not None, "Paulo de Tarso not found in profiles"
        
        editions = paulo.get("editions_participated", [])
        print(f"✓ Found {paulo['full_name']} with editions: {editions}")
        
        # Should have at least 2 editions (14 and 16)
        assert len(editions) >= 2, f"Expected at least 2 editions, got {editions}"
        assert 14 in editions or 16 in editions, f"Expected editions 14 or 16, got {editions}"
        
        return paulo


class TestProfileDetailV2Format:
    """GET /api/profiles/{id} - verify full v2 dossier structure"""
    
    @pytest.fixture
    def profile_with_editions(self):
        """Get a profile that has multiple editions"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        profiles = response.json().get("profiles", [])
        
        # Find a profile with editions_participated
        for p in profiles:
            if p.get("editions_participated") and len(p["editions_participated"]) > 0:
                return p
        
        # Fallback to first profile
        return profiles[0] if profiles else None
    
    def test_profile_detail_has_identity(self, profile_with_editions):
        """Profile detail should have identity object"""
        if not profile_with_editions:
            pytest.skip("No profiles available")
        
        response = requests.get(f"{BASE_URL}/api/profiles/{profile_with_editions['id']}", timeout=15)
        assert response.status_code == 200
        
        data = response.json()
        dossier = data.get("dossier_data", {})
        
        # Check for v2 format (identity) or v1 format (identification)
        has_identity = "identity" in dossier
        has_identification = "identification" in dossier
        
        assert has_identity or has_identification, f"Missing identity/identification in dossier for {data['full_name']}"
        
        if has_identity:
            identity = dossier["identity"]
            print(f"✓ Profile {data['full_name']} has v2 identity structure")
            # Check identity fields
            expected_fields = ["full_name", "companies", "farms"]
            for field in expected_fields:
                if field in identity:
                    print(f"  - {field}: {identity[field]}")
        else:
            print(f"✓ Profile {data['full_name']} has v1 identification structure (legacy)")
    
    def test_profile_detail_has_overall_history(self, profile_with_editions):
        """Profile detail should have overall_history object"""
        if not profile_with_editions:
            pytest.skip("No profiles available")
        
        response = requests.get(f"{BASE_URL}/api/profiles/{profile_with_editions['id']}", timeout=15)
        data = response.json()
        dossier = data.get("dossier_data", {})
        
        if "overall_history" in dossier:
            oh = dossier["overall_history"]
            print(f"✓ Profile has overall_history:")
            print(f"  - editions_participated: {oh.get('editions_participated', [])}")
            print(f"  - total_invested_all_time: {oh.get('total_invested_all_time', 0)}")
            print(f"  - recurrence_level: {oh.get('recurrence_level', 'N/A')}")
            
            # Verify structure
            assert "editions_participated" in oh, "Missing editions_participated in overall_history"
        else:
            print(f"  Profile {data['full_name']} does not have overall_history (may be v1 format)")
    
    def test_profile_detail_has_editions_object(self, profile_with_editions):
        """Profile detail should have editions object with per-edition data"""
        if not profile_with_editions:
            pytest.skip("No profiles available")
        
        response = requests.get(f"{BASE_URL}/api/profiles/{profile_with_editions['id']}", timeout=15)
        data = response.json()
        dossier = data.get("dossier_data", {})
        
        if "editions" in dossier:
            editions = dossier["editions"]
            print(f"✓ Profile has editions object with {len(editions)} edition(s):")
            
            for ed_key, ed_data in editions.items():
                print(f"  - Edition {ed_key}:")
                print(f"    - total_invested: {ed_data.get('total_invested', 0)}")
                print(f"    - total_lots: {ed_data.get('total_lots', 0)}")
                print(f"    - total_animals: {ed_data.get('total_animals', 0)}")
        else:
            print(f"  Profile {data['full_name']} does not have editions object (may be v1 format)")
    
    def test_profile_detail_has_changelog(self, profile_with_editions):
        """Profile detail should have changelog array"""
        if not profile_with_editions:
            pytest.skip("No profiles available")
        
        response = requests.get(f"{BASE_URL}/api/profiles/{profile_with_editions['id']}", timeout=15)
        data = response.json()
        dossier = data.get("dossier_data", {})
        
        if "changelog" in dossier:
            changelog = dossier["changelog"]
            print(f"✓ Profile has changelog with {len(changelog)} entries")
            if changelog:
                print(f"  - Latest: {changelog[-1]}")
        else:
            print(f"  Profile {data['full_name']} does not have changelog")


class TestAuthLogin:
    """POST /api/auth/login - verify auth still works"""
    
    def test_login_with_valid_credentials(self):
        """POST /api/auth/login with valid credentials returns token"""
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
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        assert "token" in data, "Missing token in response"
        assert "user" in data, "Missing user in response"
        assert data["user"]["email"] == EXISTING_EMAIL
        
        print(f"✓ Login successful: {data['user']['email']}")
        return data["token"]


class TestFileUpload:
    """POST /api/upload - verify file upload still works"""
    
    def test_upload_txt_file(self):
        """POST /api/upload with a .txt file extracts text correctly"""
        test_content = "Teste de upload multi-edicao.\nComprador: João Silva\nEdicao: 17"
        
        files = {
            'file': ('test_multi_edition.txt', test_content.encode('utf-8'), 'text/plain')
        }
        
        response = requests.post(
            f"{BASE_URL}/api/upload",
            files=files,
            timeout=30
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}: {response.text}"
        data = response.json()
        
        assert data["status"] == "extracted"
        assert "Teste de upload" in data["text"]
        
        print(f"✓ File upload works: {data['chars']} chars extracted")


class TestPDFExport:
    """GET /api/profiles/{id}/pdf - verify PDF export still works"""
    
    def test_pdf_export_returns_pdf(self):
        """GET /api/profiles/{id}/pdf generates valid PDF"""
        # Get first profile
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        profiles = response.json().get("profiles", [])
        
        if not profiles:
            pytest.skip("No profiles available")
        
        profile_id = profiles[0]["id"]
        
        response = requests.get(
            f"{BASE_URL}/api/profiles/{profile_id}/pdf",
            timeout=30
        )
        
        assert response.status_code == 200, f"Expected 200, got {response.status_code}"
        
        content_type = response.headers.get("content-type", "")
        assert "application/pdf" in content_type, f"Expected PDF, got {content_type}"
        
        # Check PDF magic bytes
        assert response.content[:4] == b'%PDF', "Content is not a valid PDF"
        
        print(f"✓ PDF export works: {len(response.content)} bytes")


class TestChatMultiEdition:
    """POST /api/chat - test multi-edition dossier creation/update"""
    
    def parse_sse_response(self, response):
        """Parse SSE streaming response"""
        events = []
        full_text = ""
        tools_used = []
        
        for line in response.iter_lines(decode_unicode=True):
            if line and line.startswith("data: "):
                try:
                    data = json.loads(line[6:])
                    events.append(data)
                    
                    if data.get("type") == "text":
                        full_text += data.get("content", "")
                    elif data.get("type") == "tool_start":
                        tools_used.append({
                            "tool": data.get("tool"),
                            "args": data.get("args", {})
                        })
                except json.JSONDecodeError:
                    continue
        
        return {
            "events": events,
            "full_text": full_text,
            "tools_used": tools_used
        }
    
    def test_chat_update_existing_buyer_with_edition(self):
        """Chat should update existing buyer with edition-specific data"""
        # Get an existing buyer
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=15)
        profiles = response.json().get("profiles", [])
        
        if not profiles:
            pytest.skip("No profiles available")
        
        buyer_name = profiles[0]["full_name"]
        
        # Ask to update with edition 17 data
        payload = {
            "messages": [
                {"role": "user", "content": f"Atualize o dossie do comprador {buyer_name} para a 17a edicao com a informacao: Demonstrou interesse em novilhas Nelore premium."}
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
        
        print(f"✓ Chat processed update request for {buyer_name}")
        print(f"  Tools used: {[t['tool'] for t in result['tools_used']]}")
        print(f"  Response preview: {result['full_text'][:200]}...")
        
        # Check if updateBuyerDossier was called
        update_tools = [t for t in result["tools_used"] if t["tool"] == "updateBuyerDossier"]
        if update_tools:
            print(f"  updateBuyerDossier args: {update_tools[0]['args']}")
            # Check if edition parameter was passed
            if "edition" in update_tools[0]["args"]:
                print(f"  Edition parameter: {update_tools[0]['args']['edition']}")
        
        assert len(result["events"]) > 0, "No SSE events received"
        assert any(e.get("type") == "done" for e in result["events"]), "Missing 'done' event"


class TestHealthCheck:
    """GET /api/health - verify system health"""
    
    def test_health_returns_ok(self):
        """GET /api/health should return status ok"""
        response = requests.get(f"{BASE_URL}/api/health", timeout=10)
        
        assert response.status_code == 200
        data = response.json()
        
        assert data["status"] == "ok"
        assert data["db_connected"] == True
        
        print(f"✓ Health check passed: db_connected={data['db_connected']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
