"""
Tests for guardrails module
"""
import pytest
import time
from guardrails import InputValidator, OutputFilter, RateLimiter, CostController, GuardrailsManager


class TestInputValidator:
    """Test input validation"""

    def test_valid_input(self):
        """Test valid input passes"""
        validator = InputValidator()
        valid, error = validator.validate("How do I reset my password?")

        assert valid is True
        assert error is None

    def test_empty_input(self):
        """Test empty input fails"""
        validator = InputValidator()
        valid, error = validator.validate("")

        assert valid is False
        assert "empty" in error.lower()

    def test_input_too_short(self):
        """Test input too short"""
        validator = InputValidator(min_length=10)
        valid, error = validator.validate("Hi")

        assert valid is False
        assert "too short" in error.lower()

    def test_input_too_long(self):
        """Test input too long"""
        validator = InputValidator(max_length=20)
        valid, error = validator.validate("a" * 100)

        assert valid is False
        assert "too long" in error.lower()

    def test_profanity_detection(self):
        """Test profanity detection"""
        validator = InputValidator()
        valid, error = validator.validate("This is badword1 content")

        assert valid is False
        assert "inappropriate" in error.lower()

    def test_sql_injection_detection(self):
        """Test SQL injection detection"""
        validator = InputValidator()
        valid, error = validator.validate("' or 1=1")

        assert valid is False
        assert "malicious" in error.lower()


class TestOutputFilter:
    """Test output filtering"""

    def test_mask_email(self):
        """Test email masking"""
        filter = OutputFilter(mask_pii=True)
        output = filter.filter("Contact us at support@example.com")

        assert "[EMAIL_REDACTED]" in output
        assert "support@example.com" not in output

    def test_mask_phone(self):
        """Test phone number masking"""
        filter = OutputFilter(mask_pii=True)
        output = filter.filter("Call us at 555-123-4567")

        assert "[PHONE_REDACTED]" in output
        assert "555-123-4567" not in output

    def test_mask_ssn(self):
        """Test SSN masking"""
        filter = OutputFilter(mask_pii=True)
        output = filter.filter("SSN: 123-45-6789")

        assert "[SSN_REDACTED]" in output
        assert "123-45-6789" not in output

    def test_mask_credit_card(self):
        """Test credit card masking"""
        filter = OutputFilter(mask_pii=True)
        output = filter.filter("Card: 1234 5678 9012 3456")

        assert "[CARD_REDACTED]" in output
        assert "1234 5678 9012 3456" not in output

    def test_no_masking_when_disabled(self):
        """Test no masking when disabled"""
        filter = OutputFilter(mask_pii=False)
        original = "Email: test@example.com"
        output = filter.filter(original)

        assert output == original


class TestRateLimiter:
    """Test rate limiting"""

    def test_allow_initial_requests(self):
        """Test initial requests are allowed"""
        limiter = RateLimiter(max_requests=5, time_window=60)

        for i in range(5):
            allowed, error = limiter.is_allowed("user1")
            assert allowed is True

    def test_block_excess_requests(self):
        """Test excess requests are blocked"""
        limiter = RateLimiter(max_requests=3, time_window=60)

        # Make 3 requests (should succeed)
        for i in range(3):
            allowed, _ = limiter.is_allowed("user1")
            assert allowed is True

        # 4th request should fail
        allowed, error = limiter.is_allowed("user1")
        assert allowed is False
        assert "rate limit" in error.lower()

    def test_different_users_independent(self):
        """Test different users have independent limits"""
        limiter = RateLimiter(max_requests=2, time_window=60)

        # User1 makes 2 requests
        limiter.is_allowed("user1")
        limiter.is_allowed("user1")

        # User2 should still be allowed
        allowed, _ = limiter.is_allowed("user2")
        assert allowed is True

    def test_time_window_reset(self):
        """Test requests reset after time window"""
        limiter = RateLimiter(max_requests=2, time_window=1)

        # Make 2 requests
        limiter.is_allowed("user1")
        limiter.is_allowed("user1")

        # 3rd should fail
        allowed, _ = limiter.is_allowed("user1")
        assert allowed is False

        # Wait for window to pass
        time.sleep(1.1)

        # Should be allowed again
        allowed, _ = limiter.is_allowed("user1")
        assert allowed is True

    def test_get_remaining_requests(self):
        """Test getting remaining requests"""
        limiter = RateLimiter(max_requests=5, time_window=60)

        assert limiter.get_remaining_requests("user1") == 5

        limiter.is_allowed("user1")
        assert limiter.get_remaining_requests("user1") == 4

        limiter.is_allowed("user1")
        limiter.is_allowed("user1")
        assert limiter.get_remaining_requests("user1") == 2


class TestCostController:
    """Test cost controls"""

    def test_initial_budget_check(self):
        """Test initial request within budget"""
        controller = CostController(max_cost_per_user=1.0)

        within_budget, error = controller.is_within_budget("user1", 0.5)
        assert within_budget is True

    def test_budget_exceeded(self):
        """Test budget exceeded"""
        controller = CostController(max_cost_per_user=1.0)

        # Record $0.8 cost
        controller.record_cost("user1", 0.8)

        # Try to spend $0.5 more (would exceed $1.0)
        within_budget, error = controller.is_within_budget("user1", 0.5)
        assert within_budget is False
        assert "budget" in error.lower()

    def test_record_cost(self):
        """Test recording costs"""
        controller = CostController(max_cost_per_user=1.0)

        controller.record_cost("user1", 0.3)
        controller.record_cost("user1", 0.2)

        spending = controller.get_user_spending("user1")
        assert spending['spent_usd'] == 0.5

    def test_different_users_independent_budgets(self):
        """Test different users have independent budgets"""
        controller = CostController(max_cost_per_user=1.0)

        controller.record_cost("user1", 0.9)
        controller.record_cost("user2", 0.1)

        # User1 near limit
        within_budget, _ = controller.is_within_budget("user1", 0.2)
        assert within_budget is False

        # User2 still has budget
        within_budget, _ = controller.is_within_budget("user2", 0.5)
        assert within_budget is True

    def test_get_user_spending(self):
        """Test getting user spending summary"""
        controller = CostController(max_cost_per_user=1.0)

        controller.record_cost("user1", 0.6)

        spending = controller.get_user_spending("user1")

        assert spending['spent_usd'] == 0.6
        assert spending['remaining_usd'] == 0.4
        assert spending['budget_used_percent'] == 60.0


class TestGuardrailsManager:
    """Test guardrails manager integration"""

    def test_validate_input_all_checks(self):
        """Test input validation with all checks"""
        manager = GuardrailsManager(
            max_input_length=100,
            rate_limit_requests=5,
            max_cost_per_user=1.0
        )

        # First request should pass
        valid, error = manager.validate_input("user1", "How do I reset password?", 0.002)
        assert valid is True

    def test_input_validation_fails(self):
        """Test input validation failure"""
        manager = GuardrailsManager(max_input_length=10)

        valid, error = manager.validate_input("user1", "a" * 100, 0.002)
        assert valid is False
        assert "too long" in error.lower()

    def test_rate_limit_fails(self):
        """Test rate limit failure"""
        manager = GuardrailsManager(rate_limit_requests=2, rate_limit_window=60)

        # 2 requests succeed
        manager.validate_input("user1", "Query 1", 0.002)
        manager.validate_input("user1", "Query 2", 0.002)

        # 3rd fails
        valid, error = manager.validate_input("user1", "Query 3", 0.002)
        assert valid is False
        assert "rate limit" in error.lower()

    def test_cost_limit_fails(self):
        """Test cost limit failure"""
        manager = GuardrailsManager(max_cost_per_user=0.01)

        # Record high cost
        manager.record_cost("user1", 0.009)

        # Next request exceeds budget
        valid, error = manager.validate_input("user1", "Query", 0.002)
        assert valid is False
        assert "budget" in error.lower()

    def test_filter_output(self):
        """Test output filtering"""
        manager = GuardrailsManager(mask_pii=True)

        output = manager.filter_output("Email: test@example.com")
        assert "[EMAIL_REDACTED]" in output

    def test_get_user_status(self):
        """Test getting user status"""
        manager = GuardrailsManager(
            rate_limit_requests=10,
            max_cost_per_user=1.0
        )

        manager.validate_input("user1", "Query", 0.002)
        manager.record_cost("user1", 0.002)

        status = manager.get_user_status("user1")

        assert 'remaining_requests' in status
        assert 'spending' in status
        assert status['spending']['spent_usd'] == 0.002
