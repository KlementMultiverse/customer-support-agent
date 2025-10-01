"""
Guardrails Module - Input/Output Validation and Safety Controls

Provides:
- Input validation (length, content filtering, injection prevention)
- Output filtering (PII masking, content sanitization)
- Rate limiting (per-user request limits)
- Cost controls (budget enforcement)
"""
import re
import time
from typing import Dict, Any, Optional, Tuple
from collections import defaultdict, deque
from datetime import datetime, timedelta


class InputValidator:
    """
    Validates user input for safety and correctness
    """

    # Common profanity list (minimal for demonstration)
    PROFANITY_WORDS = {'badword1', 'badword2', 'inappropriate'}  # Add real words as needed

    # SQL injection patterns
    SQL_INJECTION_PATTERNS = [
        r"('\s*(or|and)\s*'?\d+)",  # ' or 1=1
        r"(;\s*drop\s+table)",       # ; drop table
        r"(union\s+select)",         # union select
        r"(--\s*$)"                  # SQL comment
    ]

    def __init__(self, max_length: int = 500, min_length: int = 1):
        """
        Initialize input validator

        Args:
            max_length: Maximum allowed input length
            min_length: Minimum allowed input length
        """
        self.max_length = max_length
        self.min_length = min_length

    def validate(self, user_input: str) -> Tuple[bool, Optional[str]]:
        """
        Validate user input

        Args:
            user_input: User's message

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Check empty
        if not user_input or not user_input.strip():
            return False, "Input cannot be empty"

        # Check length
        if len(user_input) < self.min_length:
            return False, f"Input too short (minimum {self.min_length} characters)"

        if len(user_input) > self.max_length:
            return False, f"Input too long (maximum {self.max_length} characters)"

        # Check for profanity
        if self._contains_profanity(user_input):
            return False, "Input contains inappropriate language"

        # Check for injection attempts
        if self._contains_injection_attempt(user_input):
            return False, "Input contains potentially malicious patterns"

        return True, None

    def _contains_profanity(self, text: str) -> bool:
        """Check if text contains profanity"""
        text_lower = text.lower()
        for word in self.PROFANITY_WORDS:
            if word in text_lower:
                return True
        return False

    def _contains_injection_attempt(self, text: str) -> bool:
        """Check for SQL injection patterns"""
        text_lower = text.lower()
        for pattern in self.SQL_INJECTION_PATTERNS:
            if re.search(pattern, text_lower):
                return True
        return False


class OutputFilter:
    """
    Filters agent output for safety and privacy
    """

    # PII patterns
    EMAIL_PATTERN = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    PHONE_PATTERN = r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b'
    SSN_PATTERN = r'\b\d{3}-\d{2}-\d{4}\b'
    CREDIT_CARD_PATTERN = r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b'

    def __init__(self, mask_pii: bool = True):
        """
        Initialize output filter

        Args:
            mask_pii: Whether to mask PII in output
        """
        self.mask_pii = mask_pii

    def filter(self, output: str) -> str:
        """
        Filter output text

        Args:
            output: Agent's response

        Returns:
            Filtered output
        """
        if self.mask_pii:
            output = self._mask_pii(output)

        return output

    def _mask_pii(self, text: str) -> str:
        """Mask personally identifiable information"""
        # Mask emails
        text = re.sub(self.EMAIL_PATTERN, '[EMAIL_REDACTED]', text)

        # Mask phone numbers
        text = re.sub(self.PHONE_PATTERN, '[PHONE_REDACTED]', text)

        # Mask SSNs
        text = re.sub(self.SSN_PATTERN, '[SSN_REDACTED]', text)

        # Mask credit cards
        text = re.sub(self.CREDIT_CARD_PATTERN, '[CARD_REDACTED]', text)

        return text


class RateLimiter:
    """
    Rate limiter to prevent abuse
    """

    def __init__(self, max_requests: int = 10, time_window: int = 60):
        """
        Initialize rate limiter

        Args:
            max_requests: Maximum requests allowed in time window
            time_window: Time window in seconds
        """
        self.max_requests = max_requests
        self.time_window = time_window
        self.user_requests = defaultdict(deque)  # user_id -> deque of timestamps

    def is_allowed(self, user_id: str) -> Tuple[bool, Optional[str]]:
        """
        Check if user is allowed to make request

        Args:
            user_id: User identifier

        Returns:
            Tuple of (is_allowed, error_message)
        """
        now = time.time()
        cutoff_time = now - self.time_window

        # Remove old requests outside time window
        user_queue = self.user_requests[user_id]
        while user_queue and user_queue[0] < cutoff_time:
            user_queue.popleft()

        # Check if under limit
        if len(user_queue) >= self.max_requests:
            oldest_request = user_queue[0]
            retry_after = int(oldest_request + self.time_window - now)
            return False, f"Rate limit exceeded. Try again in {retry_after} seconds"

        # Add current request
        user_queue.append(now)

        return True, None

    def get_remaining_requests(self, user_id: str) -> int:
        """
        Get remaining requests for user

        Args:
            user_id: User identifier

        Returns:
            Number of remaining requests
        """
        now = time.time()
        cutoff_time = now - self.time_window

        # Remove old requests
        user_queue = self.user_requests[user_id]
        while user_queue and user_queue[0] < cutoff_time:
            user_queue.popleft()

        return max(0, self.max_requests - len(user_queue))


class CostController:
    """
    Controls costs per user/session
    """

    def __init__(self, max_cost_per_user: float = 1.0):
        """
        Initialize cost controller

        Args:
            max_cost_per_user: Maximum cost per user in USD
        """
        self.max_cost_per_user = max_cost_per_user
        self.user_costs = defaultdict(float)  # user_id -> total cost

    def is_within_budget(self, user_id: str, estimated_cost: float) -> Tuple[bool, Optional[str]]:
        """
        Check if request is within user's budget

        Args:
            user_id: User identifier
            estimated_cost: Estimated cost of request

        Returns:
            Tuple of (is_within_budget, error_message)
        """
        current_cost = self.user_costs[user_id]
        projected_cost = current_cost + estimated_cost

        if projected_cost > self.max_cost_per_user:
            remaining_budget = max(0, self.max_cost_per_user - current_cost)
            return False, f"Budget exceeded. Remaining budget: ${remaining_budget:.4f}"

        return True, None

    def record_cost(self, user_id: str, cost: float):
        """
        Record cost for user

        Args:
            user_id: User identifier
            cost: Cost in USD
        """
        self.user_costs[user_id] += cost

    def get_user_spending(self, user_id: str) -> Dict[str, Any]:
        """
        Get user spending summary

        Args:
            user_id: User identifier

        Returns:
            Spending summary
        """
        spent = self.user_costs[user_id]
        return {
            'spent_usd': round(spent, 4),
            'remaining_usd': round(max(0, self.max_cost_per_user - spent), 4),
            'budget_used_percent': round((spent / self.max_cost_per_user) * 100, 2)
        }


class GuardrailsManager:
    """
    Manages all guardrails together
    """

    def __init__(
        self,
        max_input_length: int = 500,
        mask_pii: bool = True,
        rate_limit_requests: int = 10,
        rate_limit_window: int = 60,
        max_cost_per_user: float = 1.0
    ):
        """
        Initialize guardrails manager

        Args:
            max_input_length: Maximum input length
            mask_pii: Whether to mask PII
            rate_limit_requests: Max requests in time window
            rate_limit_window: Time window in seconds
            max_cost_per_user: Max cost per user in USD
        """
        self.input_validator = InputValidator(max_length=max_input_length)
        self.output_filter = OutputFilter(mask_pii=mask_pii)
        self.rate_limiter = RateLimiter(
            max_requests=rate_limit_requests,
            time_window=rate_limit_window
        )
        self.cost_controller = CostController(max_cost_per_user=max_cost_per_user)

    def validate_input(self, user_id: str, user_input: str, estimated_cost: float = 0.002) -> Tuple[bool, Optional[str]]:
        """
        Validate input with all checks

        Args:
            user_id: User identifier
            user_input: User's message
            estimated_cost: Estimated cost of request

        Returns:
            Tuple of (is_valid, error_message)
        """
        # Input validation
        valid, error = self.input_validator.validate(user_input)
        if not valid:
            return False, error

        # Rate limiting
        allowed, error = self.rate_limiter.is_allowed(user_id)
        if not allowed:
            return False, error

        # Cost control
        within_budget, error = self.cost_controller.is_within_budget(user_id, estimated_cost)
        if not within_budget:
            return False, error

        return True, None

    def filter_output(self, output: str) -> str:
        """Filter output"""
        return self.output_filter.filter(output)

    def record_cost(self, user_id: str, cost: float):
        """Record cost for user"""
        self.cost_controller.record_cost(user_id, cost)

    def get_user_status(self, user_id: str) -> Dict[str, Any]:
        """
        Get user status summary

        Args:
            user_id: User identifier

        Returns:
            Status summary
        """
        return {
            'remaining_requests': self.rate_limiter.get_remaining_requests(user_id),
            'spending': self.cost_controller.get_user_spending(user_id)
        }
