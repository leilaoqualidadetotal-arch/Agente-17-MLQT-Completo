"""
Test suite for Agente 17 - Dossier Analysis Bug Fixes
Tests the two bugs that were fixed:
1. AI analysis failing to extract data for some guests
2. Analysis trigger only running on even message counts instead of every inbound message

Also tests:
- GET /api/marketing/guests - returns list of guests with populated dossier_data
- POST /api/marketing/guests/reanalyze - re-analyzes all existing guest conversations
- Verify specific guests have populated dossier fields
- POST /api/whatsapp/incoming - simulate incoming message and verify analysis runs
"""

import pytest
import requests
import os
import json
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://agent-platform-67.preview.emergentagent.com')

class TestHealthAndBasics:
    """Basic health and connectivity tests"""
    
    def test_health_endpoint(self):
        """Test that the health endpoint returns OK"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["db_connected"] == True
        print(f"Health check passed: {data}")
    
    def test_auth_login(self):
        """Test login with test credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@test.com",
            "password": "test"
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        print(f"Login successful for user: {data['user']['email']}")


class TestMarketingGuestsAPI:
    """Tests for GET /api/marketing/guests endpoint"""
    
    def test_get_guests_returns_list(self):
        """Test that GET /api/marketing/guests returns a list of guests"""
        response = requests.get(f"{BASE_URL}/api/marketing/guests")
        assert response.status_code == 200
        data = response.json()
        assert "guests" in data
        assert isinstance(data["guests"], list)
        print(f"Found {len(data['guests'])} guests")
        return data["guests"]
    
    def test_guests_have_required_fields(self):
        """Test that each guest has required fields"""
        response = requests.get(f"{BASE_URL}/api/marketing/guests")
        assert response.status_code == 200
        data = response.json()
        
        for guest in data["guests"]:
            assert "id" in guest
            assert "name" in guest
            assert "phone" in guest
            assert "status" in guest
            assert "dossier_data" in guest
            assert "conversation_history" in guest
            print(f"Guest {guest['name']}: status={guest['status']}, messages={guest.get('message_count', 0)}")
    
    def test_three_guests_exist(self):
        """Verify that 3 guests exist: Roberth, Wando, Jaqueline"""
        response = requests.get(f"{BASE_URL}/api/marketing/guests")
        assert response.status_code == 200
        data = response.json()
        
        guest_names = [g["name"].lower() for g in data["guests"]]
        
        # Check for the 3 expected guests
        assert any("roberth" in name for name in guest_names), "Roberth not found in guests"
        assert any("wando" in name for name in guest_names), "Wando not found in guests"
        assert any("jaqueline" in name for name in guest_names), "Jaqueline not found in guests"
        
        print(f"All 3 expected guests found: {[g['name'] for g in data['guests']]}")


class TestDossierDataPopulation:
    """Tests to verify dossier_data is properly populated for each guest"""
    
    def get_guest_by_name(self, name_part):
        """Helper to get a guest by partial name match"""
        response = requests.get(f"{BASE_URL}/api/marketing/guests")
        assert response.status_code == 200
        data = response.json()
        
        for guest in data["guests"]:
            if name_part.lower() in guest["name"].lower():
                return guest
        return None
    
    def test_jaqueline_dossier_populated(self):
        """Verify Jaqueline's dossier_data has perfil_resumo, racas_interesse, rebanho_estimado, regiao populated"""
        guest = self.get_guest_by_name("jaqueline")
        assert guest is not None, "Jaqueline not found"
        
        dossier = guest.get("dossier_data", {})
        print(f"Jaqueline's dossier: {json.dumps(dossier, indent=2, ensure_ascii=False)}")
        
        # Check required fields are populated
        assert dossier.get("perfil_resumo") is not None and dossier.get("perfil_resumo") != "", \
            f"perfil_resumo not populated: {dossier.get('perfil_resumo')}"
        
        assert dossier.get("racas_interesse") is not None and len(dossier.get("racas_interesse", [])) > 0, \
            f"racas_interesse not populated: {dossier.get('racas_interesse')}"
        
        assert dossier.get("rebanho_estimado") is not None and dossier.get("rebanho_estimado") != "", \
            f"rebanho_estimado not populated: {dossier.get('rebanho_estimado')}"
        
        assert dossier.get("regiao") is not None and dossier.get("regiao") != "", \
            f"regiao not populated: {dossier.get('regiao')}"
        
        print(f"Jaqueline dossier verification PASSED:")
        print(f"  - perfil_resumo: {dossier.get('perfil_resumo')[:100]}...")
        print(f"  - racas_interesse: {dossier.get('racas_interesse')}")
        print(f"  - rebanho_estimado: {dossier.get('rebanho_estimado')}")
        print(f"  - regiao: {dossier.get('regiao')}")
    
    def test_roberth_dossier_populated(self):
        """Verify Roberth's dossier_data has perfil_resumo populated"""
        guest = self.get_guest_by_name("roberth")
        assert guest is not None, "Roberth not found"
        
        dossier = guest.get("dossier_data", {})
        print(f"Roberth's dossier: {json.dumps(dossier, indent=2, ensure_ascii=False)}")
        
        # Check perfil_resumo is populated
        assert dossier.get("perfil_resumo") is not None and dossier.get("perfil_resumo") != "", \
            f"perfil_resumo not populated: {dossier.get('perfil_resumo')}"
        
        print(f"Roberth dossier verification PASSED:")
        print(f"  - perfil_resumo: {dossier.get('perfil_resumo')}")
    
    def test_wando_dossier_populated(self):
        """Verify Wando's dossier_data has perfil_resumo and nivel_interesse populated"""
        guest = self.get_guest_by_name("wando")
        assert guest is not None, "Wando not found"
        
        dossier = guest.get("dossier_data", {})
        print(f"Wando's dossier: {json.dumps(dossier, indent=2, ensure_ascii=False)}")
        
        # Check required fields are populated
        assert dossier.get("perfil_resumo") is not None and dossier.get("perfil_resumo") != "", \
            f"perfil_resumo not populated: {dossier.get('perfil_resumo')}"
        
        assert dossier.get("nivel_interesse") is not None and dossier.get("nivel_interesse") != "", \
            f"nivel_interesse not populated: {dossier.get('nivel_interesse')}"
        
        print(f"Wando dossier verification PASSED:")
        print(f"  - perfil_resumo: {dossier.get('perfil_resumo')}")
        print(f"  - nivel_interesse: {dossier.get('nivel_interesse')}")


class TestReanalyzeEndpoint:
    """Tests for POST /api/marketing/guests/reanalyze endpoint"""
    
    def test_reanalyze_endpoint_exists(self):
        """Test that the reanalyze endpoint exists and returns 200"""
        response = requests.post(f"{BASE_URL}/api/marketing/guests/reanalyze")
        assert response.status_code == 200
        data = response.json()
        assert "results" in data
        print(f"Reanalyze endpoint returned: {data}")
    
    def test_reanalyze_processes_guests(self):
        """Test that reanalyze processes guests with conversations"""
        response = requests.post(f"{BASE_URL}/api/marketing/guests/reanalyze")
        assert response.status_code == 200
        data = response.json()
        
        results = data.get("results", [])
        print(f"Reanalyze processed {len(results)} guests:")
        
        for result in results:
            print(f"  - {result.get('name')}: {result.get('status')}")
            if result.get("fields"):
                print(f"    Updated fields: {result.get('fields')}")


class TestWhatsAppIncoming:
    """Tests for POST /api/whatsapp/incoming endpoint"""
    
    def test_incoming_endpoint_exists(self):
        """Test that the incoming webhook endpoint exists"""
        # Test with empty body - should return ignored
        response = requests.post(f"{BASE_URL}/api/webhook/whatsapp-incoming", json={})
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "ignored"
        print(f"Incoming webhook (empty): {data}")
    
    def test_incoming_unknown_sender(self):
        """Test incoming message from unknown sender"""
        response = requests.post(f"{BASE_URL}/api/webhook/whatsapp-incoming", json={
            "from": "5511999999999",
            "body": "Test message",
            "messageId": "test_unknown_001",
            "pushName": "Unknown"
        })
        assert response.status_code == 200
        data = response.json()
        assert data.get("status") == "unknown_sender"
        print(f"Incoming webhook (unknown sender): {data}")
    
    def test_incoming_known_sender_triggers_analysis(self):
        """Test that incoming message from known sender triggers analysis"""
        # First get a known guest's phone
        guests_response = requests.get(f"{BASE_URL}/api/marketing/guests")
        assert guests_response.status_code == 200
        guests = guests_response.json().get("guests", [])
        
        if not guests:
            pytest.skip("No guests available for testing")
        
        # Use the first guest's phone
        guest = guests[0]
        phone = guest["phone"].replace("+", "")
        guest_name = guest["name"]
        
        print(f"Testing incoming message for guest: {guest_name} ({phone})")
        
        # Send a test message
        response = requests.post(f"{BASE_URL}/api/webhook/whatsapp-incoming", json={
            "from": phone,
            "body": "Mensagem de teste para verificar analise",
            "messageId": f"test_analysis_{int(time.time())}",
            "pushName": guest_name
        })
        
        assert response.status_code == 200
        data = response.json()
        
        # Should be processed (not ignored or unknown_sender)
        assert data.get("status") == "processed", f"Expected 'processed', got: {data}"
        assert data.get("guest") == guest_name
        
        print(f"Incoming message processed for {guest_name}: {data}")
        
        # Verify the conversation was updated
        time.sleep(1)  # Wait for DB update
        
        updated_guests = requests.get(f"{BASE_URL}/api/marketing/guests").json().get("guests", [])
        updated_guest = next((g for g in updated_guests if g["name"] == guest_name), None)
        
        assert updated_guest is not None
        assert updated_guest.get("dossier_data", {}).get("last_analysis") is not None, \
            "Analysis should have been triggered and last_analysis updated"
        
        print(f"Analysis verified - last_analysis: {updated_guest['dossier_data'].get('last_analysis')}")


class TestConversationHistory:
    """Tests for conversation history display"""
    
    def test_guests_have_conversation_history(self):
        """Test that guests have conversation history"""
        response = requests.get(f"{BASE_URL}/api/marketing/guests")
        assert response.status_code == 200
        data = response.json()
        
        for guest in data["guests"]:
            conv = guest.get("conversation_history", [])
            print(f"Guest {guest['name']}: {len(conv)} messages")
            
            # Verify conversation structure
            for msg in conv[:3]:  # Check first 3 messages
                assert "from" in msg, f"Message missing 'from' field: {msg}"
                assert "text" in msg, f"Message missing 'text' field: {msg}"
                assert msg["from"] in ["agent", "guest"], f"Invalid 'from' value: {msg['from']}"


class TestGuestDetailEndpoint:
    """Tests for individual guest detail endpoint"""
    
    def test_get_guest_by_id(self):
        """Test getting a specific guest by ID"""
        # First get list of guests
        response = requests.get(f"{BASE_URL}/api/marketing/guests")
        assert response.status_code == 200
        guests = response.json().get("guests", [])
        
        if not guests:
            pytest.skip("No guests available")
        
        guest_id = guests[0]["id"]
        
        # Get specific guest
        detail_response = requests.get(f"{BASE_URL}/api/marketing/guests/{guest_id}")
        assert detail_response.status_code == 200
        
        guest = detail_response.json()
        assert guest.get("id") == guest_id
        assert "name" in guest
        assert "dossier_data" in guest
        assert "conversation_history" in guest
        
        print(f"Guest detail retrieved: {guest['name']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
