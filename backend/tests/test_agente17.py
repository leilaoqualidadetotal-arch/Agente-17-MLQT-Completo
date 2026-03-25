"""
Backend API Tests for Agente 17 MLQT
Tests: Health, Memories, Profiles, Conversations CRUD, and Chat (SSE streaming) endpoints
"""
import pytest
import requests
import os
import json
import time

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')

class TestHealthEndpoint:
    """Health check endpoint tests"""
    
    def test_health_returns_ok(self):
        """GET /api/health should return status ok"""
        response = requests.get(f"{BASE_URL}/api/health", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["agent"] == "Agente 17 MLQT"
        print(f"✓ Health check passed: {data}")
    
    def test_health_db_connected(self):
        """GET /api/health should show db_connected: true"""
        response = requests.get(f"{BASE_URL}/api/health", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert data["db_connected"] == True
        print(f"✓ Database connected: {data['db_connected']}")


class TestMemoriesEndpoint:
    """Memories endpoint tests - verifies seeded data"""
    
    def test_memories_returns_list(self):
        """GET /api/memories should return list of memories"""
        response = requests.get(f"{BASE_URL}/api/memories", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "memories" in data
        assert isinstance(data["memories"], list)
        print(f"✓ Memories endpoint returned {len(data['memories'])} memories")
    
    def test_memories_has_entries(self):
        """GET /api/memories should have seeded entries"""
        response = requests.get(f"{BASE_URL}/api/memories", timeout=10)
        assert response.status_code == 200
        data = response.json()
        memories = data.get("memories", [])
        assert len(memories) >= 20, f"Expected at least 20 memories, got {len(memories)}"
        print(f"✓ Correct number of seeded memories: {len(memories)}")
    
    def test_memories_have_required_fields(self):
        """Each memory should have id, content, category, metadata, created_at"""
        response = requests.get(f"{BASE_URL}/api/memories", timeout=10)
        assert response.status_code == 200
        data = response.json()
        memories = data.get("memories", [])
        
        for memory in memories[:5]:  # Check first 5
            assert "id" in memory
            assert "content" in memory
            assert "category" in memory
            assert "metadata" in memory
            assert "created_at" in memory
        print(f"✓ Memory structure validated")
    
    def test_memories_contain_16th_auction_data(self):
        """Memories should contain 16th auction data"""
        response = requests.get(f"{BASE_URL}/api/memories", timeout=10)
        assert response.status_code == 200
        data = response.json()
        memories = data.get("memories", [])
        
        # Check for key categories
        categories = [m["category"] for m in memories]
        assert "buyer_profile" in categories, "Missing buyer_profile category"
        assert "lot_detail" in categories, "Missing lot_detail category"
        assert "event_overview" in categories, "Missing event_overview category"
        print(f"✓ 16th auction data categories present: {set(categories)}")


class TestProfilesEndpoint:
    """Profiles endpoint tests"""
    
    def test_profiles_returns_list(self):
        """GET /api/profiles should return list of profiles"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "profiles" in data
        assert isinstance(data["profiles"], list)
        print(f"✓ Profiles endpoint returned {len(data['profiles'])} profiles")
    
    def test_profiles_have_required_fields(self):
        """Each profile should have id, full_name, dossier_data, last_search"""
        response = requests.get(f"{BASE_URL}/api/profiles", timeout=10)
        assert response.status_code == 200
        data = response.json()
        profiles = data.get("profiles", [])
        
        if len(profiles) > 0:
            for profile in profiles[:3]:  # Check first 3
                assert "id" in profile
                assert "full_name" in profile
                assert "dossier_data" in profile
                assert "last_search" in profile
            print(f"✓ Profile structure validated")
        else:
            print(f"✓ No profiles yet (empty list is valid)")


class TestConversationsEndpoint:
    """Conversations CRUD endpoint tests"""
    
    @pytest.fixture(autouse=True)
    def setup_and_teardown(self):
        """Setup and teardown for conversation tests"""
        self.created_conv_ids = []
        yield
        # Cleanup: delete any conversations created during tests
        for conv_id in self.created_conv_ids:
            try:
                requests.delete(f"{BASE_URL}/api/conversations/{conv_id}", timeout=10)
            except:
                pass
    
    def test_conversations_list_returns_array(self):
        """GET /api/conversations should return list of conversations"""
        response = requests.get(f"{BASE_URL}/api/conversations", timeout=10)
        assert response.status_code == 200
        data = response.json()
        assert "conversations" in data
        assert isinstance(data["conversations"], list)
        print(f"✓ Conversations endpoint returned {len(data['conversations'])} conversations")
    
    def test_create_conversation_auto_title(self):
        """POST /api/conversations should create conversation with auto-generated title from first user message"""
        payload = {
            "messages": [
                {"role": "user", "content": "TEST_Pergunta sobre o mercado de gado"}
            ]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/conversations",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "id" in data
        assert "title" in data
        assert data["status"] == "created"
        # Title should be auto-generated from first user message
        assert "TEST_Pergunta sobre o mercado de gado" in data["title"]
        
        self.created_conv_ids.append(data["id"])
        print(f"✓ Conversation created with auto-title: {data['title']}")
    
    def test_get_conversation_by_id(self):
        """GET /api/conversations/{id} should return specific conversation with messages"""
        # First create a conversation
        create_payload = {
            "messages": [
                {"role": "user", "content": "TEST_Mensagem de teste"},
                {"role": "assistant", "content": "Resposta de teste"}
            ]
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/conversations",
            json=create_payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        assert create_response.status_code == 200
        conv_id = create_response.json()["id"]
        self.created_conv_ids.append(conv_id)
        
        # Now get the conversation
        get_response = requests.get(f"{BASE_URL}/api/conversations/{conv_id}", timeout=10)
        
        assert get_response.status_code == 200
        data = get_response.json()
        assert data["id"] == conv_id
        assert "title" in data
        assert "messages" in data
        assert len(data["messages"]) == 2
        assert data["messages"][0]["role"] == "user"
        assert data["messages"][1]["role"] == "assistant"
        assert "created_at" in data
        assert "updated_at" in data
        print(f"✓ Conversation retrieved with {len(data['messages'])} messages")
    
    def test_update_conversation(self):
        """POST /api/conversations with existing id should update the conversation"""
        # First create a conversation
        create_payload = {
            "messages": [{"role": "user", "content": "TEST_Mensagem original"}]
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/conversations",
            json=create_payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        assert create_response.status_code == 200
        conv_id = create_response.json()["id"]
        self.created_conv_ids.append(conv_id)
        
        # Now update the conversation
        update_payload = {
            "id": conv_id,
            "messages": [
                {"role": "user", "content": "TEST_Mensagem original"},
                {"role": "assistant", "content": "Nova resposta adicionada"}
            ],
            "title": "TEST_Titulo Atualizado"
        }
        
        update_response = requests.post(
            f"{BASE_URL}/api/conversations",
            json=update_payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        assert update_response.status_code == 200
        data = update_response.json()
        assert data["id"] == conv_id
        assert data["status"] == "updated"
        assert data["title"] == "TEST_Titulo Atualizado"
        
        # Verify update persisted
        get_response = requests.get(f"{BASE_URL}/api/conversations/{conv_id}", timeout=10)
        assert get_response.status_code == 200
        get_data = get_response.json()
        assert len(get_data["messages"]) == 2
        assert get_data["title"] == "TEST_Titulo Atualizado"
        print(f"✓ Conversation updated successfully")
    
    def test_delete_conversation(self):
        """DELETE /api/conversations/{id} should delete the conversation"""
        # First create a conversation
        create_payload = {
            "messages": [{"role": "user", "content": "TEST_Conversa para deletar"}]
        }
        
        create_response = requests.post(
            f"{BASE_URL}/api/conversations",
            json=create_payload,
            headers={"Content-Type": "application/json"},
            timeout=10
        )
        
        assert create_response.status_code == 200
        conv_id = create_response.json()["id"]
        
        # Delete the conversation
        delete_response = requests.delete(f"{BASE_URL}/api/conversations/{conv_id}", timeout=10)
        
        assert delete_response.status_code == 200
        data = delete_response.json()
        assert data["status"] == "deleted"
        
        # Verify deletion - should return 404
        get_response = requests.get(f"{BASE_URL}/api/conversations/{conv_id}", timeout=10)
        assert get_response.status_code == 404
        print(f"✓ Conversation deleted and verified")
    
    def test_get_nonexistent_conversation_returns_404(self):
        """GET /api/conversations/{id} with invalid id should return 404"""
        response = requests.get(f"{BASE_URL}/api/conversations/00000000-0000-0000-0000-000000000000", timeout=10)
        assert response.status_code == 404
        data = response.json()
        assert "error" in data
        print(f"✓ Nonexistent conversation returns 404")


class TestChatEndpoint:
    """Chat endpoint tests with SSE streaming"""
    
    def parse_sse_response(self, response):
        """Parse SSE streaming response and extract events"""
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
                        tools_used.append(data.get("tool"))
                except json.JSONDecodeError:
                    continue
        
        return {
            "events": events,
            "full_text": full_text,
            "tools_used": tools_used
        }
    
    def test_chat_accepts_messages(self):
        """POST /api/chat should accept messages and return SSE stream"""
        payload = {
            "messages": [
                {"role": "user", "content": "Ola, quem e voce?"}
            ]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json=payload,
            headers={"Content-Type": "application/json"},
            stream=True,
            timeout=60
        )
        
        assert response.status_code == 200
        assert "text/event-stream" in response.headers.get("content-type", "")
        
        result = self.parse_sse_response(response)
        assert len(result["events"]) > 0, "No SSE events received"
        assert any(e.get("type") == "done" for e in result["events"]), "Missing 'done' event"
        print(f"✓ Chat endpoint accepted message, received {len(result['events'])} events")
        print(f"  Response preview: {result['full_text'][:200]}...")
    
    def test_chat_16th_auction_buyer_question(self):
        """POST /api/chat asking about 16th auction buyer should trigger recallMemory"""
        payload = {
            "messages": [
                {"role": "user", "content": "Quem foi o maior comprador do 16o leilao?"}
            ]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json=payload,
            headers={"Content-Type": "application/json"},
            stream=True,
            timeout=90
        )
        
        assert response.status_code == 200
        result = self.parse_sse_response(response)
        
        # Should use recallMemory tool
        assert "recallMemory" in result["tools_used"], f"Expected recallMemory tool, got: {result['tools_used']}"
        
        # Response should mention Paulo de Tarso
        full_text_lower = result["full_text"].lower()
        assert "paulo" in full_text_lower or "tarso" in full_text_lower, \
            f"Expected Paulo de Tarso in response, got: {result['full_text'][:500]}"
        
        print(f"✓ 16th auction buyer question answered correctly")
        print(f"  Tools used: {result['tools_used']}")
        print(f"  Response preview: {result['full_text'][:300]}...")
    
    def test_chat_lot_details_question(self):
        """POST /api/chat asking about specific lot should return correct data"""
        payload = {
            "messages": [
                {"role": "user", "content": "Detalhes do lote 01 do 16o leilao"}
            ]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json=payload,
            headers={"Content-Type": "application/json"},
            stream=True,
            timeout=90
        )
        
        assert response.status_code == 200
        result = self.parse_sse_response(response)
        
        # Should use recallMemory tool
        assert "recallMemory" in result["tools_used"], f"Expected recallMemory tool, got: {result['tools_used']}"
        
        # Response should contain lot 01 details (Tricross Bonsmara, 307kg, Gabriel Sales)
        full_text_lower = result["full_text"].lower()
        has_lot_info = any([
            "bonsmara" in full_text_lower,
            "tricross" in full_text_lower,
            "307" in result["full_text"],
            "gabriel" in full_text_lower
        ])
        
        assert has_lot_info, f"Expected lot 01 details in response, got: {result['full_text'][:500]}"
        
        print(f"✓ Lot details question answered correctly")
        print(f"  Tools used: {result['tools_used']}")
        print(f"  Response preview: {result['full_text'][:300]}...")
    
    def test_chat_rc_agropecuaria_question(self):
        """POST /api/chat asking about RC Agropecuaria should work without errors"""
        payload = {
            "messages": [
                {"role": "user", "content": "Me fale sobre a RC Agropecuaria"}
            ]
        }
        
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json=payload,
            headers={"Content-Type": "application/json"},
            stream=True,
            timeout=90
        )
        
        assert response.status_code == 200
        result = self.parse_sse_response(response)
        
        # Should have some response
        assert len(result["full_text"]) > 50, "Response too short"
        
        # Should not have error events
        error_events = [e for e in result["events"] if e.get("type") == "error"]
        assert len(error_events) == 0, f"Got error events: {error_events}"
        
        # Response should mention RC Agropecuaria or Rodrigo Canabrava
        full_text_lower = result["full_text"].lower()
        has_rc_info = any([
            "rc agropecuaria" in full_text_lower,
            "rodrigo" in full_text_lower,
            "canabrava" in full_text_lower,
            "bocaiuva" in full_text_lower
        ])
        
        assert has_rc_info, f"Expected RC Agropecuaria info in response"
        
        print(f"✓ RC Agropecuaria question answered correctly")
        print(f"  Tools used: {result['tools_used']}")
        print(f"  Response preview: {result['full_text'][:300]}...")


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
