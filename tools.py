
# Add comprehensive error handling
import logging
import sys
from functools import wraps

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def handle_errors(func):
    """Decorator for error handling"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {e}")
            raise
    return wrapper


"""
Customer Support Tools - Now with REAL SQLite Database!

Three core functions for the support agent:
1. search_faq - Search knowledge base
2. get_order_status - Look up order information
3. create_ticket - Create support ticket for escalation
"""
import re
from datetime import datetime, timezone
from typing import Dict, Any
from database import get_database


class SupportTools:
    """Support tools for customer service agent - using SQLite database"""

    def __init__(self):
        """Initialize support tools with database connection"""
        self.db = get_database()

    def search_faq(self, query: str) -> Dict[str, Any]:
        """
        Search FAQ database for relevant answers

        Args:
            query: User's question

        Returns:
            dict: {
                'answer': str,
                'confidence': float (0.0-1.0),
                'source': str
            } or {'error': str}
        """
        # Validation
        if not query or not query.strip():
            return {'error': 'Query cannot be empty'}

        # Search database
        results = self.db.search_faqs(query)

        # Return best match
        if results and results[0]['confidence'] > 0:
            best = results[0]
            return {
                'answer': best['answer'],
                'confidence': best['confidence'],
                'source': best['question']
            }

        # No good match found
        return {
            'answer': "I couldn't find a specific answer to your question. Let me create a ticket for our support team.",
            'confidence': 0.1,
            'source': 'fallback'
        }

    def get_order_status(self, order_id: str) -> Dict[str, Any]:
        """
        Look up order status by ID

        Args:
            order_id: Order identifier (format: ORD-XXXXX)

        Returns:
            dict: {
                'status': str,
                'tracking': str,
                'eta': str
            } or {'error': str}
        """
        # Validation
        if not order_id or not order_id.strip():
            return {'error': 'Order ID cannot be empty'}

        # Validate format (ORD-XXXXX)
        if not re.match(r'^ORD-\d{5}$', order_id):
            return {'error': 'Invalid order ID format. Expected format: ORD-XXXXX'}

        # Look up in database
        order = self.db.get_order(order_id)

        if order:
            return {
                'status': order['status'],
                'tracking': order['tracking'] or 'Not available yet',
                'eta': order['eta']
            }

        # Order not found
        return {'error': f'Order {order_id} not found in system'}

    def create_ticket(self, issue: str, priority: str) -> Dict[str, Any]:
        """
        Create support ticket for escalation

        Args:
            issue: Issue description
            priority: Ticket priority (low, medium, high, urgent)

        Returns:
            dict: {
                'ticket_id': str,
                'created_at': str (ISO format)
            } or {'error': str}
        """
        # Validation
        if not issue or not issue.strip():
            return {'error': 'Issue description cannot be empty'}

        valid_priorities = ['low', 'medium', 'high', 'urgent']
        if priority.lower() not in valid_priorities:
            return {'error': f'Invalid priority. Must be one of: {", ".join(valid_priorities)}'}

        # Create ticket in database
        ticket_id = self.db.create_ticket(issue, priority.lower())

        # Get ticket details
        ticket = self.db.get_ticket(ticket_id)

        return {
            'ticket_id': ticket['ticket_id'],
            'created_at': ticket['created_at'],
            'priority': ticket['priority'],
            'issue': ticket['issue']
        }


# Function definitions for OpenAI function calling
# These JSON schemas tell OpenAI what parameters each function expects

TOOL_DEFINITIONS = [
    {
        "type": "function",
        "function": {
            "name": "search_faq",
            "description": "Search the FAQ knowledge base for answers to common customer questions",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The customer's question to search for"
                    }
                },
                "required": ["query"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": "Look up the status of a customer's order using order ID",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "Order ID in format ORD-XXXXX (e.g., ORD-12345)"
                    }
                },
                "required": ["order_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_ticket",
            "description": "Create a support ticket for issues that need human agent escalation",
            "parameters": {
                "type": "object",
                "properties": {
                    "issue": {
                        "type": "string",
                        "description": "Description of the customer's issue"
                    },
                    "priority": {
                        "type": "string",
                        "enum": ["low", "medium", "high", "urgent"],
                        "description": "Priority level for the ticket"
                    }
                },
                "required": ["issue", "priority"]
            }
        }
    }
]
