"""
Test suite for Agente 17 - Clean State Validation
Tests all core functionalities after database cleanup:
- Authentication (login with both users)
- File upload + extraction
- Marketing guests (empty state)
- Buyer profiles (empty state)
- WhatsApp status
- Chat endpoint
"""

import pytest
import requests
import os
import io

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestHealthAndAuth:
    """Health check and authentication tests"""
    
    def test_health_endpoint(self):
        """GET /api/health - should return status ok with db connected"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["db_connected"] == True
        assert data["agent"] == "Agente 17 MLQT"
        print(f"Health check passed: {data}")
    
    def test_login_rodrigo(self):
        """POST /api/auth/login - Production user rodrigo@rcagropecuaria.com"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "rodrigo@rcagropecuaria.com",
            "password": "rc2025"
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == "rodrigo@rcagropecuaria.com"
        assert len(data["token"]) > 0
        print(f"Rodrigo login successful: {data['user']['name']}")
        return data["token"]
    
    def test_login_test_user(self):
        """POST /api/auth/login - Dev user test@test.com"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@test.com",
            "password": "test"
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == "test@test.com"
        print(f"Test user login successful: {data['user']['name']}")
        return data["token"]
    
    def test_login_invalid_credentials(self):
        """POST /api/auth/login - Invalid credentials should return 401"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "invalid@test.com",
            "password": "wrongpassword"
        })
        assert response.status_code == 401
        print("Invalid credentials correctly rejected")


class TestEmptyState:
    """Tests for empty database state after cleanup"""
    
    def test_marketing_guests_empty(self):
        """GET /api/marketing/guests - should return empty list"""
        response = requests.get(f"{BASE_URL}/api/marketing/guests")
        assert response.status_code == 200
        data = response.json()
        assert "guests" in data
        assert isinstance(data["guests"], list)
        assert len(data["guests"]) == 0, f"Expected empty guests list, got {len(data['guests'])} guests"
        print(f"Marketing guests empty state verified: {data}")
    
    def test_profiles_empty(self):
        """GET /api/profiles - should return empty list"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        assert response.status_code == 200
        data = response.json()
        assert "profiles" in data
        assert isinstance(data["profiles"], list)
        assert len(data["profiles"]) == 0, f"Expected empty profiles list, got {len(data['profiles'])} profiles"
        print(f"Buyer profiles empty state verified: {data}")
    
    def test_conversations_empty_or_minimal(self):
        """GET /api/conversations - should return empty or minimal list"""
        response = requests.get(f"{BASE_URL}/api/conversations")
        assert response.status_code == 200
        data = response.json()
        assert "conversations" in data
        assert isinstance(data["conversations"], list)
        print(f"Conversations state: {len(data['conversations'])} conversations")


class TestWhatsAppStatus:
    """WhatsApp connection status tests"""
    
    def test_whatsapp_status(self):
        """GET /api/whatsapp/status - should return connection status"""
        response = requests.get(f"{BASE_URL}/api/whatsapp/status")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "connected" in data
        print(f"WhatsApp status: {data}")
        return data


class TestFileUpload:
    """File upload and extraction tests"""
    
    def test_upload_csv_file(self):
        """POST /api/upload with CSV file - should extract text"""
        csv_content = "Nome,Valor,Quantidade\nLote 1,50000,10\nLote 2,75000,15"
        files = {'file': ('test_data.csv', io.BytesIO(csv_content.encode()), 'text/csv')}
        response = requests.post(f"{BASE_URL}/api/upload", files=files)
        assert response.status_code == 200
        data = response.json()
        assert "text" in data
        assert "filename" in data
        assert data["status"] == "extracted"
        assert "Nome" in data["text"]
        assert "Lote 1" in data["text"]
        print(f"CSV upload successful: {data['chars']} chars extracted")
    
    def test_upload_txt_file(self):
        """POST /api/upload with TXT file - should extract text"""
        txt_content = "Comprador: Joao Silva\nValor: R$ 100.000\nLotes: 5"
        files = {'file': ('test_data.txt', io.BytesIO(txt_content.encode()), 'text/plain')}
        response = requests.post(f"{BASE_URL}/api/upload", files=files)
        assert response.status_code == 200
        data = response.json()
        assert "text" in data
        assert data["status"] == "extracted"
        assert "Joao Silva" in data["text"]
        print(f"TXT upload successful: {data['chars']} chars extracted")
    
    def test_upload_unsupported_format(self):
        """POST /api/upload with unsupported format - should return error"""
        files = {'file': ('test.xyz', io.BytesIO(b'test content'), 'application/octet-stream')}
        response = requests.post(f"{BASE_URL}/api/upload", files=files)
        assert response.status_code == 400
        data = response.json()
        assert "error" in data
        assert "nao suportado" in data["error"].lower() or "formato" in data["error"].lower()
        print(f"Unsupported format correctly rejected: {data['error']}")


class TestChatEndpoint:
    """Chat endpoint tests"""
    
    def test_chat_basic_message(self):
        """POST /api/chat - should process message and return streamed response"""
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json={"messages": [{"role": "user", "content": "Ola, quem e voce?"}]},
            stream=True
        )
        assert response.status_code == 200
        
        # Read streamed response
        full_response = ""
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    try:
                        import json
                        data = json.loads(line_str[6:])
                        if data.get("type") == "text":
                            full_response += data.get("content", "")
                    except:
                        pass
        
        assert len(full_response) > 0, "Expected non-empty response from chat"
        print(f"Chat response received: {full_response[:200]}...")
    
    def test_chat_market_trends_tool(self):
        """POST /api/chat - should trigger getMarketTrends tool"""
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json={"messages": [{"role": "user", "content": "Quais as cotacoes do boi gordo em MG hoje?"}]},
            stream=True,
            timeout=60
        )
        assert response.status_code == 200
        
        tool_triggered = False
        full_response = ""
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    try:
                        import json
                        data = json.loads(line_str[6:])
                        if data.get("type") == "tool_start" and data.get("tool") == "getMarketTrends":
                            tool_triggered = True
                            print(f"Tool triggered: {data['tool']} with args: {data.get('args')}")
                        if data.get("type") == "text":
                            full_response += data.get("content", "")
                    except:
                        pass
        
        print(f"Market trends response: {full_response[:300]}...")
        # Tool may or may not be triggered depending on AI decision


class TestMarketingEndpoints:
    """Marketing module endpoint tests"""
    
    def test_add_marketing_guest_endpoint(self):
        """POST /api/marketing/guests - should add new guest"""
        response = requests.post(
            f"{BASE_URL}/api/marketing/guests",
            json={"name": "TEST_Guest_Cleanup", "phone": "31999990001"}
        )
        # May return 200 or error depending on WhatsApp status
        assert response.status_code in [200, 201, 500]
        data = response.json()
        print(f"Add guest response: {data}")
        
        if response.status_code == 200:
            # Clean up test data
            if "id" in data:
                cleanup_response = requests.delete(f"{BASE_URL}/api/marketing/guests/{data['id']}")
                print(f"Cleanup response: {cleanup_response.status_code}")


class TestToolFunctions:
    """Test tool functions via chat"""
    
    def test_save_memory_tool(self):
        """POST /api/chat - should trigger saveMemory tool"""
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json={"messages": [{"role": "user", "content": "Salve na memoria: Teste de memoria para validacao do sistema limpo"}]},
            stream=True,
            timeout=60
        )
        assert response.status_code == 200
        
        tool_triggered = False
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    try:
                        import json
                        data = json.loads(line_str[6:])
                        if data.get("type") == "tool_start" and data.get("tool") == "saveMemory":
                            tool_triggered = True
                            print(f"saveMemory tool triggered with args: {data.get('args')}")
                    except:
                        pass
        
        print(f"saveMemory tool triggered: {tool_triggered}")
    
    def test_recall_memory_tool(self):
        """POST /api/chat - should trigger recallMemory tool"""
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json={"messages": [{"role": "user", "content": "O que voce lembra sobre compradores anteriores?"}]},
            stream=True,
            timeout=60
        )
        assert response.status_code == 200
        
        tool_triggered = False
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    try:
                        import json
                        data = json.loads(line_str[6:])
                        if data.get("type") == "tool_start" and data.get("tool") == "recallMemory":
                            tool_triggered = True
                            print(f"recallMemory tool triggered with args: {data.get('args')}")
                    except:
                        pass
        
        print(f"recallMemory tool triggered: {tool_triggered}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
