"""
Tests for support tools (FAQ search, order status, ticket creation)

Following TDD: Write tests FIRST, then implement tools.py
"""
import pytest
from tools import SupportTools


class TestSupportTools:
    """Test suite for customer support tools"""

    @pytest.fixture
    def support_tools(self):
        """Create SupportTools instance for testing"""
        return SupportTools()

    # ==================== FAQ SEARCH TESTS ====================

    def test_search_faq_returns_answer(self, support_tools):
        """Test: FAQ search returns relevant answer for valid query"""
        result = support_tools.search_faq("How do I reset my password?")

        assert result is not None
        assert 'answer' in result
        assert 'confidence' in result
        assert 'source' in result
        assert isinstance(result['confidence'], float)
        assert 0.0 <= result['confidence'] <= 1.0

    def test_search_faq_empty_query(self, support_tools):
        """Test: Empty query returns error"""
        result = support_tools.search_faq("")

        assert result is not None
        assert result.get('error') is not None
        assert 'empty' in result['error'].lower() or 'invalid' in result['error'].lower()

    def test_search_faq_no_match(self, support_tools):
        """Test: Query with no matches returns low confidence"""
        result = support_tools.search_faq("xyzabc123nonsense")

        assert result is not None
        assert 'answer' in result
        # Low confidence when no good match
        assert result['confidence'] < 0.5

    # ==================== ORDER STATUS TESTS ====================

    def test_get_order_status_valid_id(self, support_tools):
        """Test: Valid order ID returns complete status"""
        result = support_tools.get_order_status("ORD-12345")

        assert result is not None
        assert 'status' in result
        assert 'tracking' in result
        assert 'eta' in result
        assert result['status'] in ['pending', 'processing', 'shipped', 'delivered']

    def test_get_order_status_invalid_id(self, support_tools):
        """Test: Invalid order ID returns error"""
        result = support_tools.get_order_status("INVALID-123")

        assert result is not None
        assert result.get('error') is not None
        assert 'not found' in result['error'].lower() or 'invalid' in result['error'].lower()

    def test_get_order_status_empty_id(self, support_tools):
        """Test: Empty order ID returns error"""
        result = support_tools.get_order_status("")

        assert result is not None
        assert result.get('error') is not None

    def test_get_order_status_format_validation(self, support_tools):
        """Test: Order ID must match expected format (ORD-XXXXX)"""
        # Valid formats should work
        valid_result = support_tools.get_order_status("ORD-99999")
        assert valid_result.get('error') is None or 'not found' in valid_result.get('error', '').lower()

        # Invalid formats should error
        invalid_result = support_tools.get_order_status("12345")  # Missing ORD- prefix
        assert invalid_result.get('error') is not None

    # ==================== TICKET CREATION TESTS ====================

    def test_create_ticket_all_priorities(self, support_tools):
        """Test: Ticket creation works for all priority levels"""
        priorities = ['low', 'medium', 'high', 'urgent']

        for priority in priorities:
            result = support_tools.create_ticket(
                issue="Test issue",
                priority=priority
            )

            assert result is not None
            assert 'ticket_id' in result
            assert 'created_at' in result
            assert result['ticket_id'].startswith('TKT-')

    def test_create_ticket_empty_issue(self, support_tools):
        """Test: Empty issue description returns error"""
        result = support_tools.create_ticket(
            issue="",
            priority="medium"
        )

        assert result is not None
        assert result.get('error') is not None

    def test_create_ticket_invalid_priority(self, support_tools):
        """Test: Invalid priority returns error"""
        result = support_tools.create_ticket(
            issue="Test issue",
            priority="super-duper-urgent"  # Invalid priority
        )

        assert result is not None
        assert result.get('error') is not None
        assert 'priority' in result['error'].lower()

    def test_create_ticket_generates_unique_ids(self, support_tools):
        """Test: Each ticket gets unique ID"""
        result1 = support_tools.create_ticket("Issue 1", "low")
        result2 = support_tools.create_ticket("Issue 2", "low")

        assert result1['ticket_id'] != result2['ticket_id']

    def test_create_ticket_timestamps_valid(self, support_tools):
        """Test: Created timestamp is valid ISO format"""
        import re
        result = support_tools.create_ticket("Test issue", "medium")

        # Check ISO 8601 format (e.g., 2025-09-30T18:30:00Z)
        iso_pattern = r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}'
        assert re.search(iso_pattern, result['created_at'])


# ==================== INTEGRATION TESTS ====================

def test_all_tools_return_dict():
    """Test: All tools return dictionary format"""
    tools = SupportTools()

    faq_result = tools.search_faq("test")
    order_result = tools.get_order_status("ORD-12345")
    ticket_result = tools.create_ticket("test", "low")

    assert isinstance(faq_result, dict)
    assert isinstance(order_result, dict)
    assert isinstance(ticket_result, dict)


def test_tools_handle_special_characters():
    """Test: Tools handle special characters safely"""
    tools = SupportTools()

    # Should not crash with special characters
    result = tools.search_faq("How do I reset my <script>alert('xss')</script> password?")
    assert result is not None

    result = tools.create_ticket("Issue with '; DROP TABLE users;--", "low")
    assert result is not None
