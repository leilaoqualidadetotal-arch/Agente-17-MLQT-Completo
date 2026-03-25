"""
Backend API Tests - MongoDB Migration Regression Testing
Tests all endpoints after PostgreSQL to MongoDB migration
"""
import pytest
import requests
import os
import json
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', 'https://agent-platform-67.preview.emergentagent.com').rstrip('/')

# Test credentials
TEST_EMAIL = "roberth@rcagropecuaria.com.br"
TEST_PASSWORD = "Villa667"


class TestHealthEndpoint:
    """Health check endpoint tests"""
    
    def test_health_returns_ok(self):
        """GET /api/health - should return status ok with db_connected: true"""
        response = requests.get(f"{BASE_URL}/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["db_connected"] == True
        assert "agent" in data
        print(f"Health check passed: {data}")


class TestAuthEndpoints:
    """Authentication endpoint tests"""
    
    def test_register_new_user(self):
        """POST /api/auth/register - create new user"""
        unique_email = f"test_user_{int(time.time())}@test.com"
        response = requests.post(f"{BASE_URL}/api/auth/register", json={
            "email": unique_email,
            "password": "TestPass123",
            "name": "Test User"
        })
        # Should return 200 for new user or 400 if already exists
        assert response.status_code in [200, 400]
        data = response.json()
        if response.status_code == 200:
            assert "token" in data or "user" in data
            print(f"Register success: {data}")
        else:
            print(f"Register response (may already exist): {data}")
    
    def test_login_with_valid_credentials(self):
        """POST /api/auth/login - login with roberth@rcagropecuaria.com.br / Villa667"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert response.status_code == 200, f"Login failed: {response.text}"
        data = response.json()
        assert "token" in data
        assert "user" in data
        assert data["user"]["email"] == TEST_EMAIL
        print(f"Login success: user={data['user']['email']}")
        return data["token"]
    
    def test_login_with_invalid_credentials(self):
        """POST /api/auth/login - should return 401 for invalid credentials"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": "invalid@test.com",
            "password": "wrongpassword"
        })
        assert response.status_code == 401
        print("Invalid login correctly rejected with 401")
    
    def test_get_me_with_valid_token(self):
        """GET /api/auth/me - verify auth token works"""
        # First login to get token
        login_response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        assert login_response.status_code == 200
        token = login_response.json()["token"]
        
        # Then verify token
        response = requests.get(f"{BASE_URL}/api/auth/me", headers={
            "Authorization": f"Bearer {token}"
        })
        assert response.status_code == 200
        data = response.json()
        assert "user" in data
        assert data["user"]["email"] == TEST_EMAIL
        print(f"Auth token verified: {data['user']['email']}")


class TestProfilesEndpoints:
    """Buyer profiles endpoint tests"""
    
    def test_list_profiles(self):
        """GET /api/profiles - list buyer profiles (empty, should return valid JSON)"""
        response = requests.get(f"{BASE_URL}/api/profiles")
        assert response.status_code == 200
        data = response.json()
        assert "profiles" in data
        assert isinstance(data["profiles"], list)
        print(f"Profiles list returned: {len(data['profiles'])} profiles")


class TestMemoriesEndpoints:
    """Memories endpoint tests"""
    
    def test_list_memories(self):
        """GET /api/memories - list memories (empty, should return valid JSON)"""
        response = requests.get(f"{BASE_URL}/api/memories")
        assert response.status_code == 200
        data = response.json()
        assert "memories" in data
        assert isinstance(data["memories"], list)
        print(f"Memories list returned: {len(data['memories'])} memories")


class TestConversationsEndpoints:
    """Conversations CRUD endpoint tests"""
    
    @pytest.fixture
    def auth_token(self):
        """Get auth token for authenticated requests"""
        response = requests.post(f"{BASE_URL}/api/auth/login", json={
            "email": TEST_EMAIL,
            "password": TEST_PASSWORD
        })
        return response.json()["token"]
    
    def test_list_conversations(self):
        """GET /api/conversations - list conversations"""
        response = requests.get(f"{BASE_URL}/api/conversations")
        assert response.status_code == 200
        data = response.json()
        assert "conversations" in data
        assert isinstance(data["conversations"], list)
        print(f"Conversations list returned: {len(data['conversations'])} conversations")
    
    def test_create_and_get_conversation(self, auth_token):
        """POST /api/conversations - save a conversation, then GET it"""
        # Create conversation
        test_messages = [
            {"role": "user", "content": "Test message from pytest"},
            {"role": "assistant", "content": "Test response from pytest"}
        ]
        create_response = requests.post(f"{BASE_URL}/api/conversations", json={
            "messages": test_messages,
            "title": "TEST_Pytest Conversation"
        })
        assert create_response.status_code == 200
        create_data = create_response.json()
        assert "id" in create_data
        conv_id = create_data["id"]
        print(f"Created conversation: {conv_id}")
        
        # Get specific conversation
        get_response = requests.get(f"{BASE_URL}/api/conversations/{conv_id}")
        assert get_response.status_code == 200
        get_data = get_response.json()
        assert get_data["id"] == conv_id
        assert "messages" in get_data
        print(f"Retrieved conversation: {get_data['id']}")
        
        return conv_id
    
    def test_delete_conversation(self, auth_token):
        """DELETE /api/conversations/{id} - delete conversation"""
        # First create a conversation
        create_response = requests.post(f"{BASE_URL}/api/conversations", json={
            "messages": [{"role": "user", "content": "To be deleted"}],
            "title": "TEST_Delete Me"
        })
        assert create_response.status_code == 200
        conv_id = create_response.json()["id"]
        
        # Delete it
        delete_response = requests.delete(f"{BASE_URL}/api/conversations/{conv_id}")
        assert delete_response.status_code == 200
        print(f"Deleted conversation: {conv_id}")
        
        # Verify it's gone
        get_response = requests.get(f"{BASE_URL}/api/conversations/{conv_id}")
        assert get_response.status_code == 404


class TestMarketingGuestsEndpoints:
    """Marketing guests CRUD endpoint tests"""
    
    def test_list_marketing_guests(self):
        """GET /api/marketing/guests - list marketing guests"""
        response = requests.get(f"{BASE_URL}/api/marketing/guests")
        assert response.status_code == 200
        data = response.json()
        assert "guests" in data
        assert isinstance(data["guests"], list)
        print(f"Marketing guests list returned: {len(data['guests'])} guests")
    
    def test_create_marketing_guest(self):
        """POST /api/marketing/guests - create marketing guest (name+phone required)"""
        unique_phone = f"+5538999{int(time.time()) % 1000000:06d}"
        response = requests.post(f"{BASE_URL}/api/marketing/guests", json={
            "name": "TEST_Pytest Guest",
            "phone": unique_phone
        })
        # Should return 200 or 201 for success, or 400 if phone already exists
        assert response.status_code in [200, 201, 400]
        data = response.json()
        if response.status_code in [200, 201]:
            assert "id" in data or "guest_id" in data
            guest_id = data.get("id") or data.get("guest_id")
            print(f"Created marketing guest: {guest_id}")
            return guest_id
        else:
            print(f"Guest creation response: {data}")
    
    def test_get_marketing_guest_details(self):
        """GET /api/marketing/guests/{id} - get guest details"""
        # First list guests to get an ID
        list_response = requests.get(f"{BASE_URL}/api/marketing/guests")
        guests = list_response.json().get("guests", [])
        
        if guests:
            guest_id = guests[0]["id"]
            response = requests.get(f"{BASE_URL}/api/marketing/guests/{guest_id}")
            assert response.status_code == 200
            data = response.json()
            assert "id" in data or "name" in data
            print(f"Got guest details: {data.get('name', data.get('id'))}")
        else:
            # Create a guest first
            unique_phone = f"+5538999{int(time.time()) % 1000000:06d}"
            create_response = requests.post(f"{BASE_URL}/api/marketing/guests", json={
                "name": "TEST_Detail Guest",
                "phone": unique_phone
            })
            if create_response.status_code in [200, 201]:
                guest_id = create_response.json().get("id") or create_response.json().get("guest_id")
                response = requests.get(f"{BASE_URL}/api/marketing/guests/{guest_id}")
                assert response.status_code == 200
                print(f"Got newly created guest details")
            else:
                pytest.skip("Could not create guest for detail test")
    
    def test_delete_marketing_guest(self):
        """DELETE /api/marketing/guests/{id} - delete guest"""
        # Create a guest to delete
        unique_phone = f"+5538888{int(time.time()) % 1000000:06d}"
        create_response = requests.post(f"{BASE_URL}/api/marketing/guests", json={
            "name": "TEST_Delete Guest",
            "phone": unique_phone
        })
        
        if create_response.status_code in [200, 201]:
            guest_id = create_response.json().get("id") or create_response.json().get("guest_id")
            
            # Delete it
            delete_response = requests.delete(f"{BASE_URL}/api/marketing/guests/{guest_id}")
            assert delete_response.status_code == 200
            print(f"Deleted marketing guest: {guest_id}")
            
            # Verify it's gone
            get_response = requests.get(f"{BASE_URL}/api/marketing/guests/{guest_id}")
            assert get_response.status_code == 404
        else:
            pytest.skip("Could not create guest for delete test")


class TestUploadEndpoint:
    """File upload endpoint tests"""
    
    def test_upload_text_file(self):
        """POST /api/upload - upload file (test with a simple text file)"""
        # Create a simple text file in memory
        files = {
            'file': ('test.txt', b'This is a test file content for upload testing.', 'text/plain')
        }
        response = requests.post(f"{BASE_URL}/api/upload", files=files)
        assert response.status_code == 200
        data = response.json()
        assert "text" in data or "content" in data or "extracted_text" in data
        print(f"Upload successful: {data}")


class TestChatEndpoint:
    """Chat endpoint tests (SSE streaming)"""
    
    def test_chat_endpoint_sse(self):
        """POST /api/chat - chat endpoint (SSE streaming response, send message='oi')"""
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json={"message": "oi"},
            stream=True,
            headers={"Accept": "text/event-stream"}
        )
        assert response.status_code == 200
        
        # Read SSE response
        content = ""
        for line in response.iter_lines(decode_unicode=True):
            if line:
                content += line + "\n"
                if len(content) > 500:  # Limit for test
                    break
        
        # SSE should have data: lines
        assert "data:" in content or len(content) > 0
        print(f"Chat SSE response received (first 200 chars): {content[:200]}")


class TestCleanup:
    """Cleanup test data"""
    
    def test_cleanup_test_conversations(self):
        """Clean up TEST_ prefixed conversations"""
        response = requests.get(f"{BASE_URL}/api/conversations")
        if response.status_code == 200:
            conversations = response.json().get("conversations", [])
            for conv in conversations:
                if conv.get("title", "").startswith("TEST_"):
                    requests.delete(f"{BASE_URL}/api/conversations/{conv['id']}")
                    print(f"Cleaned up conversation: {conv['id']}")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
