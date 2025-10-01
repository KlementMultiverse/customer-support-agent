"""
Tests for the Support Agent ReAct loop

Tests the agent's ability to:
- Use tools correctly
- Maintain conversation context
- Track token usage
- Handle errors gracefully
"""
import pytest
from unittest.mock import Mock, patch, MagicMock
from agent import SupportAgent


class TestSupportAgent:
    """Test suite for Support Agent"""

    @pytest.fixture
    def mock_openai_response(self):
        """Mock OpenAI API response"""
        def _create_response(content=None, tool_calls=None, prompt_tokens=100, completion_tokens=50):
            response = Mock()
            response.usage = Mock()
            response.usage.prompt_tokens = prompt_tokens
            response.usage.completion_tokens = completion_tokens

            message = Mock()
            message.content = content
            message.tool_calls = tool_calls

            response.choices = [Mock(message=message)]
            return response

        return _create_response

    @pytest.fixture
    def agent_with_mock_api(self):
        """Create agent with mocked OpenAI API"""
        with patch('agent.OpenAI') as mock_openai:
            agent = SupportAgent(api_key='test-key')
            agent.client = mock_openai.return_value
            return agent

    # ==================== BASIC FUNCTIONALITY ====================

    def test_agent_initialization(self):
        """Test: Agent initializes correctly"""
        agent = SupportAgent(api_key='test-key')

        assert agent.api_key == 'test-key'
        assert agent.model == 'gpt-4o-mini'
        assert agent.conversation_history == []
        assert agent.total_input_tokens == 0
        assert agent.total_output_tokens == 0

    def test_agent_requires_api_key(self):
        """Test: Agent requires API key"""
        with patch('agent.OPENAI_API_KEY', None):
            with pytest.raises(ValueError, match="OpenAI API key required"):
                SupportAgent()

    # ==================== CONVERSATION MANAGEMENT ====================

    def test_conversation_history_tracking(self, agent_with_mock_api, mock_openai_response):
        """Test: Agent tracks conversation history"""
        agent = agent_with_mock_api

        # Mock response without tool calls (direct answer)
        agent.client.chat.completions.create.return_value = mock_openai_response(
            content="Hello! How can I help you?"
        )

        # Send message
        agent.chat("Hello")

        # Check history has user message and agent response
        assert len(agent.conversation_history) == 2
        assert agent.conversation_history[0]['role'] == 'user'
        assert agent.conversation_history[0]['content'] == 'Hello'
        assert agent.conversation_history[1]['role'] == 'assistant'

    def test_reset_conversation(self, agent_with_mock_api):
        """Test: Conversation can be reset"""
        agent = agent_with_mock_api
        agent.conversation_history = [{'role': 'user', 'content': 'test'}]

        agent.reset_conversation()

        assert agent.conversation_history == []

    # ==================== TOOL CALLING ====================

    def test_agent_calls_get_order_status(self, agent_with_mock_api, mock_openai_response):
        """Test: Agent calls get_order_status tool"""
        agent = agent_with_mock_api

        # First response: tool call
        tool_call_mock = Mock()
        tool_call_mock.id = 'call_123'
        tool_call_mock.function.name = 'get_order_status'
        tool_call_mock.function.arguments = '{"order_id": "ORD-12345"}'

        # Second response: final answer
        agent.client.chat.completions.create.side_effect = [
            mock_openai_response(tool_calls=[tool_call_mock]),
            mock_openai_response(content="Your order has shipped!")
        ]

        response = agent.chat("Where is order ORD-12345?")

        assert "shipped" in response.lower() or "order" in response.lower()
        assert agent.client.chat.completions.create.call_count == 2

    def test_agent_calls_search_faq(self, agent_with_mock_api, mock_openai_response):
        """Test: Agent calls search_faq tool"""
        agent = agent_with_mock_api

        # Tool call for FAQ search
        tool_call_mock = Mock()
        tool_call_mock.id = 'call_456'
        tool_call_mock.function.name = 'search_faq'
        tool_call_mock.function.arguments = '{"query": "reset password"}'

        agent.client.chat.completions.create.side_effect = [
            mock_openai_response(tool_calls=[tool_call_mock]),
            mock_openai_response(content="Click Forgot Password on login page")
        ]

        response = agent.chat("How do I reset my password?")

        assert response is not None
        assert len(response) > 0

    def test_agent_calls_create_ticket(self, agent_with_mock_api, mock_openai_response):
        """Test: Agent calls create_ticket tool"""
        agent = agent_with_mock_api

        # Tool call for ticket creation
        tool_call_mock = Mock()
        tool_call_mock.id = 'call_789'
        tool_call_mock.function.name = 'create_ticket'
        tool_call_mock.function.arguments = '{"issue": "Item damaged", "priority": "high"}'

        agent.client.chat.completions.create.side_effect = [
            mock_openai_response(tool_calls=[tool_call_mock]),
            mock_openai_response(content="I've created ticket TKT-1234")
        ]

        response = agent.chat("My item arrived damaged")

        assert "ticket" in response.lower() or "created" in response.lower()

    # ==================== TOKEN TRACKING ====================

    def test_token_usage_tracking(self, agent_with_mock_api, mock_openai_response):
        """Test: Agent tracks token usage"""
        agent = agent_with_mock_api

        agent.client.chat.completions.create.return_value = mock_openai_response(
            content="Test response",
            prompt_tokens=150,
            completion_tokens=75
        )

        agent.chat("Test message")

        assert agent.total_input_tokens == 150
        assert agent.total_output_tokens == 75

    def test_get_stats(self, agent_with_mock_api):
        """Test: get_stats returns correct information"""
        agent = agent_with_mock_api
        agent.total_input_tokens = 1000
        agent.total_output_tokens = 500

        stats = agent.get_stats()

        assert stats['total_input_tokens'] == 1000
        assert stats['total_output_tokens'] == 500
        assert stats['total_tokens'] == 1500
        assert 'total_cost_usd' in stats
        assert stats['total_cost_usd'] > 0  # Should have some cost

    def test_cost_calculation(self, agent_with_mock_api):
        """Test: Cost is calculated correctly"""
        agent = agent_with_mock_api

        # 1M input tokens + 1M output tokens
        agent.total_input_tokens = 1_000_000
        agent.total_output_tokens = 1_000_000

        stats = agent.get_stats()

        # $0.15 per 1M input + $0.60 per 1M output = $0.75 total
        assert stats['input_cost_usd'] == 0.15
        assert stats['output_cost_usd'] == 0.60
        assert stats['total_cost_usd'] == 0.75

    # ==================== ERROR HANDLING ====================

    def test_invalid_tool_name_handling(self, agent_with_mock_api):
        """Test: Agent handles invalid tool names"""
        agent = agent_with_mock_api

        result = agent._execute_tool('invalid_function', {})

        assert 'error' in result
        assert 'Unknown function' in result['error']

    def test_tool_execution_error_handling(self, agent_with_mock_api):
        """Test: Agent handles tool execution errors"""
        agent = agent_with_mock_api

        # Call with invalid arguments (missing required field)
        result = agent._execute_tool('search_faq', {})  # Missing 'query'

        assert 'error' in result

    def test_max_iterations_prevents_infinite_loop(self, agent_with_mock_api, mock_openai_response):
        """Test: Agent stops after max iterations (2)"""
        agent = agent_with_mock_api

        # Mock always returns tool call (would loop forever)
        tool_call_mock = Mock()
        tool_call_mock.id = 'call_loop'
        tool_call_mock.function.name = 'search_faq'
        tool_call_mock.function.arguments = '{"query": "test"}'

        agent.client.chat.completions.create.return_value = mock_openai_response(
            tool_calls=[tool_call_mock]
        )

        response = agent.chat("Test")

        # Should return error message after 2 iterations
        assert "trouble processing" in response or "rephras" in response

    # ==================== MESSAGE BUILDING ====================

    def test_build_messages_includes_system_prompt(self, agent_with_mock_api):
        """Test: Messages include system prompt"""
        agent = agent_with_mock_api

        messages = agent._build_messages()

        assert len(messages) >= 1
        assert messages[0]['role'] == 'system'
        assert 'customer support' in messages[0]['content'].lower()

    def test_build_messages_limits_history(self, agent_with_mock_api):
        """Test: Only last 10 messages kept"""
        agent = agent_with_mock_api

        # Add 20 messages
        for i in range(20):
            agent.conversation_history.append({'role': 'user', 'content': f'Message {i}'})

        messages = agent._build_messages()

        # System prompt + last 10 messages = 11 total
        assert len(messages) <= 11


# ==================== INTEGRATION TESTS ====================

@pytest.mark.integration
class TestAgentIntegration:
    """Integration tests with real OpenAI API (optional, requires API key)"""

    @pytest.mark.skip(reason="Requires OpenAI API key and costs money")
    def test_real_faq_query(self):
        """Test: Real FAQ query works end-to-end"""
        import os
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("No API key")

        agent = SupportAgent()
        response = agent.chat("How do I reset my password?")

        assert len(response) > 0
        assert "password" in response.lower()

    @pytest.mark.skip(reason="Requires OpenAI API key and costs money")
    def test_real_order_query(self):
        """Test: Real order query works end-to-end"""
        import os
        if not os.getenv('OPENAI_API_KEY'):
            pytest.skip("No API key")

        agent = SupportAgent()
        response = agent.chat("Where is order ORD-12345?")

        assert len(response) > 0
        assert "ORD-12345" in response or "shipped" in response.lower()
