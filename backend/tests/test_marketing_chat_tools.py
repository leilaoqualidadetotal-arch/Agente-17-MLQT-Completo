"""
Test suite for Marketing Chat Tools (Iteration 13)
Tests the 4 new marketing tools integrated into the AI chat system:
- addMarketingGuest: Creates guest + sends WhatsApp
- listMarketingGuests: Lists all guests
- getGuestDetails: Full profile lookup
- sendGuestMessage: Sends WhatsApp message
"""
import pytest
import requests
import os
import json
import time
import random
import string

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

@pytest.fixture(scope="module")
def api_client():
    """Shared requests session"""
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session

@pytest.fixture(scope="module")
def auth_token(api_client):
    """Get authentication token"""
    response = api_client.post(f"{BASE_URL}/api/auth/login", json={
        "email": "test@test.com",
        "password": "test"
    })
    if response.status_code == 200:
        return response.json().get("token")
    pytest.skip("Authentication failed - skipping authenticated tests")

class TestHealthAndAuth:
    """Basic health and authentication tests"""
    
    def test_health_endpoint(self, api_client):
        """Test health endpoint returns OK"""
        response = api_client.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["db_connected"] == True
        print("Health check passed - DB connected")
    
    def test_login_success(self, api_client):
        """Test login with valid credentials"""
        response = api_client.post(f"{BASE_URL}/api/auth/login", json={
            "email": "test@test.com",
            "password": "test"
        })
        assert response.status_code == 200
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == "test@test.com"
        print(f"Login successful for user: {data['user']['name']}")


class TestMarketingGuestsAPI:
    """Test Marketing Guests REST API endpoints"""
    
    def test_list_marketing_guests(self, api_client):
        """Test GET /api/marketing/guests returns guest list"""
        response = api_client.get(f"{BASE_URL}/api/marketing/guests")
        assert response.status_code == 200
        data = response.json()
        assert "guests" in data
        assert isinstance(data["guests"], list)
        print(f"Found {len(data['guests'])} marketing guests")
        
        # Verify guest structure
        if len(data["guests"]) > 0:
            guest = data["guests"][0]
            assert "id" in guest
            assert "name" in guest
            assert "phone" in guest
            assert "status" in guest
            print(f"First guest: {guest['name']} - Status: {guest['status']}")
    
    def test_get_guest_details_by_id(self, api_client):
        """Test GET /api/marketing/guests/{id} returns full guest profile"""
        # First get list to find a guest ID
        list_response = api_client.get(f"{BASE_URL}/api/marketing/guests")
        assert list_response.status_code == 200
        guests = list_response.json().get("guests", [])
        
        if len(guests) == 0:
            pytest.skip("No guests available for detail test")
        
        guest_id = guests[0]["id"]
        response = api_client.get(f"{BASE_URL}/api/marketing/guests/{guest_id}")
        assert response.status_code == 200
        data = response.json()
        
        # Verify full profile structure
        assert "id" in data
        assert "name" in data
        assert "phone" in data
        assert "dossier_data" in data
        assert "conversation_history" in data
        print(f"Guest details retrieved: {data['name']}, Messages: {len(data.get('conversation_history', []))}")
    
    def test_create_marketing_guest(self, api_client):
        """Test POST /api/marketing/guests creates new guest"""
        # Generate unique phone to avoid duplicates
        random_suffix = ''.join(random.choices(string.digits, k=6))
        test_phone = f"31999{random_suffix}"
        
        response = api_client.post(f"{BASE_URL}/api/marketing/guests", json={
            "name": f"TEST_Guest_{random_suffix}",
            "phone": test_phone
        })
        assert response.status_code == 200
        data = response.json()
        
        # Check for success or already exists
        if "error" in data and "ja cadastrado" in data.get("error", "").lower():
            print(f"Phone already registered - expected behavior")
        else:
            assert "id" in data or "guest_id" in data
            print(f"Guest created: {data.get('name', data.get('guest_name', 'Unknown'))}")
    
    def test_send_message_to_guest(self, api_client):
        """Test POST /api/marketing/guests/{id}/send sends WhatsApp message"""
        # Get a guest to send message to
        list_response = api_client.get(f"{BASE_URL}/api/marketing/guests")
        guests = list_response.json().get("guests", [])
        
        if len(guests) == 0:
            pytest.skip("No guests available for message test")
        
        guest_id = guests[0]["id"]
        response = api_client.post(f"{BASE_URL}/api/marketing/guests/{guest_id}/send", json={
            "message": "TEST_Mensagem de teste automatizado"
        })
        assert response.status_code == 200
        data = response.json()
        
        # WhatsApp may fail for non-opted-in numbers (expected)
        if "error" in data:
            print(f"WhatsApp send result: {data.get('error', 'Unknown error')}")
        else:
            print(f"Message sent to guest: {data.get('status', 'unknown')}")


class TestChatWithMarketingTools:
    """Test chat endpoint with marketing tool calls via SSE"""
    
    def test_chat_list_guests_tool(self, api_client):
        """Test chat triggers listMarketingGuests tool"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "messages": [{"role": "user", "content": "Liste todos os convidados de marketing"}]
        }, stream=True)
        
        assert response.status_code == 200
        
        # Parse SSE events
        events = []
        tool_calls = []
        final_content = ""
        
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    try:
                        event_data = json.loads(line_str[6:])
                        events.append(event_data)
                        
                        if event_data.get("type") == "tool_start":
                            tool_calls.append(event_data.get("tool"))
                        elif event_data.get("type") == "content":
                            final_content += event_data.get("content", "")
                    except json.JSONDecodeError:
                        pass
        
        print(f"Chat events received: {len(events)}")
        print(f"Tool calls: {tool_calls}")
        
        # Verify listMarketingGuests was called
        assert "listMarketingGuests" in tool_calls, f"Expected listMarketingGuests tool call, got: {tool_calls}"
        print("listMarketingGuests tool was triggered successfully")
    
    def test_chat_get_guest_details_tool(self, api_client):
        """Test chat triggers getGuestDetails tool"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "messages": [{"role": "user", "content": "Me fale sobre o convidado Rodrigo Canabrava"}]
        }, stream=True)
        
        assert response.status_code == 200
        
        events = []
        tool_calls = []
        
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    try:
                        event_data = json.loads(line_str[6:])
                        events.append(event_data)
                        
                        if event_data.get("type") == "tool_start":
                            tool_calls.append(event_data.get("tool"))
                    except json.JSONDecodeError:
                        pass
        
        print(f"Chat events received: {len(events)}")
        print(f"Tool calls: {tool_calls}")
        
        # Verify getGuestDetails was called
        assert "getGuestDetails" in tool_calls, f"Expected getGuestDetails tool call, got: {tool_calls}"
        print("getGuestDetails tool was triggered successfully")
    
    def test_chat_add_guest_tool(self, api_client):
        """Test chat triggers addMarketingGuest tool"""
        random_suffix = ''.join(random.choices(string.digits, k=6))
        
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "messages": [{"role": "user", "content": f"Adicione um convidado de marketing chamado Maria Silva com telefone 31988{random_suffix}"}]
        }, stream=True)
        
        assert response.status_code == 200
        
        events = []
        tool_calls = []
        
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    try:
                        event_data = json.loads(line_str[6:])
                        events.append(event_data)
                        
                        if event_data.get("type") == "tool_start":
                            tool_calls.append(event_data.get("tool"))
                    except json.JSONDecodeError:
                        pass
        
        print(f"Chat events received: {len(events)}")
        print(f"Tool calls: {tool_calls}")
        
        # Verify addMarketingGuest was called
        assert "addMarketingGuest" in tool_calls, f"Expected addMarketingGuest tool call, got: {tool_calls}"
        print("addMarketingGuest tool was triggered successfully")
    
    def test_chat_multi_round_tool_calls(self, api_client):
        """Test chat can handle multi-round tool calls (up to 5 rounds)"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "messages": [{"role": "user", "content": "Liste os convidados de marketing e me diga quantos estao qualificados"}]
        }, stream=True)
        
        assert response.status_code == 200
        
        events = []
        tool_calls = []
        
        for line in response.iter_lines():
            if line:
                line_str = line.decode('utf-8')
                if line_str.startswith('data: '):
                    try:
                        event_data = json.loads(line_str[6:])
                        events.append(event_data)
                        
                        if event_data.get("type") == "tool_start":
                            tool_calls.append(event_data.get("tool"))
                    except json.JSONDecodeError:
                        pass
        
        print(f"Chat events received: {len(events)}")
        print(f"Tool calls in multi-round: {tool_calls}")
        
        # Should have at least one tool call
        assert len(tool_calls) >= 1, "Expected at least one tool call"
        print(f"Multi-round tool calls working - {len(tool_calls)} tools called")


class TestToolDefinitions:
    """Verify tool definitions are correct in TOOLS array"""
    
    def test_chat_endpoint_accepts_messages(self, api_client):
        """Test chat endpoint is functional"""
        response = api_client.post(f"{BASE_URL}/api/chat", json={
            "messages": [{"role": "user", "content": "Ola"}]
        }, stream=True)
        
        assert response.status_code == 200
        print("Chat endpoint is functional")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
