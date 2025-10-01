"""
Database layer for customer support agent using SQLite

SQLite is perfect for this because:
- Zero setup (built into Python)
- Real SQL database
- File-based (support.db)
- Production-ready
- Fast for our needs
"""
import sqlite3
from typing import Optional, Dict, Any, List
from datetime import datetime
import os


class Database:
    """SQLite database manager for support agent"""

    def __init__(self, db_path: str = "support.db"):
        """
        Initialize database connection

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # Return rows as dictionaries
        self._create_tables()
        self._seed_data()

    def _create_tables(self):
        """Create database tables if they don't exist"""
        cursor = self.conn.cursor()

        # FAQs table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS faqs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                question TEXT NOT NULL,
                answer TEXT NOT NULL,
                keywords TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Orders table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                order_id TEXT PRIMARY KEY,
                status TEXT NOT NULL CHECK(status IN ('pending', 'processing', 'shipped', 'delivered')),
                tracking TEXT,
                eta DATE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # Tickets table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tickets (
                ticket_id TEXT PRIMARY KEY,
                issue TEXT NOT NULL,
                priority TEXT NOT NULL CHECK(priority IN ('low', 'medium', 'high', 'urgent')),
                status TEXT DEFAULT 'open' CHECK(status IN ('open', 'in_progress', 'resolved', 'closed')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        self.conn.commit()

    def _seed_data(self):
        """Add sample data if database is empty"""
        cursor = self.conn.cursor()

        # Check if data already exists
        cursor.execute("SELECT COUNT(*) FROM faqs")
        if cursor.fetchone()[0] == 0:
            # Seed FAQs
            faqs = [
                ("How do I reset my password?",
                 "Click 'Forgot Password' on login page, enter your email, and follow the reset link sent to you.",
                 "password,reset,forgot,login"),
                ("What is your return policy?",
                 "We offer 30-day returns for unused items in original packaging. Contact support@example.com to initiate.",
                 "return,refund,policy,exchange"),
                ("How long does shipping take?",
                 "Standard shipping: 5-7 business days. Express: 2-3 business days. Free shipping on orders over $50.",
                 "shipping,delivery,time,how long"),
                ("How do I track my order?",
                 "Use your order ID to check status. You'll receive tracking info via email once shipped.",
                 "track,tracking,order,status,where")
            ]
            cursor.executemany(
                "INSERT INTO faqs (question, answer, keywords) VALUES (?, ?, ?)",
                faqs
            )

            # Seed Orders
            orders = [
                ("ORD-12345", "shipped", "1Z999AA10123456784", "2025-10-05"),
                ("ORD-67890", "processing", None, "2025-10-08"),
                ("ORD-11111", "delivered", "1Z999AA10123456785", "2025-09-28")
            ]
            cursor.executemany(
                "INSERT INTO orders (order_id, status, tracking, eta) VALUES (?, ?, ?, ?)",
                orders
            )

            self.conn.commit()

    # ==================== FAQ OPERATIONS ====================

    def search_faqs(self, query: str) -> List[Dict[str, Any]]:
        """
        Search FAQs using keyword matching

        Args:
            query: Search query

        Returns:
            List of matching FAQs with relevance scores
        """
        cursor = self.conn.cursor()
        query_lower = query.lower()

        # Get all FAQs
        cursor.execute("SELECT * FROM faqs")
        faqs = cursor.fetchall()

        # Score each FAQ based on keyword matches
        results = []
        for faq in faqs:
            keywords = faq['keywords'].split(',')
            matches = sum(1 for keyword in keywords if keyword.strip() in query_lower)
            score = matches / len(keywords) if keywords else 0.0

            if score > 0:
                results.append({
                    'id': faq['id'],
                    'question': faq['question'],
                    'answer': faq['answer'],
                    'confidence': score
                })

        # Sort by confidence (highest first)
        results.sort(key=lambda x: x['confidence'], reverse=True)
        return results

    def get_faq_by_id(self, faq_id: int) -> Optional[Dict[str, Any]]:
        """Get specific FAQ by ID"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM faqs WHERE id = ?", (faq_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    # ==================== ORDER OPERATIONS ====================

    def get_order(self, order_id: str) -> Optional[Dict[str, Any]]:
        """
        Get order by ID

        Args:
            order_id: Order identifier

        Returns:
            Order details or None if not found
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM orders WHERE order_id = ?", (order_id,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def create_order(self, order_id: str, status: str, tracking: Optional[str] = None, eta: Optional[str] = None):
        """Create new order"""
        cursor = self.conn.cursor()
        cursor.execute(
            "INSERT INTO orders (order_id, status, tracking, eta) VALUES (?, ?, ?, ?)",
            (order_id, status, tracking, eta)
        )
        self.conn.commit()

    # ==================== TICKET OPERATIONS ====================

    def create_ticket(self, issue: str, priority: str) -> str:
        """
        Create support ticket

        Args:
            issue: Issue description
            priority: Ticket priority

        Returns:
            Generated ticket ID
        """
        cursor = self.conn.cursor()

        # Generate unique ticket ID
        cursor.execute("SELECT COUNT(*) FROM tickets")
        count = cursor.fetchone()[0]
        ticket_id = f"TKT-{1001 + count}"

        # Insert ticket
        cursor.execute(
            "INSERT INTO tickets (ticket_id, issue, priority) VALUES (?, ?, ?)",
            (ticket_id, issue, priority)
        )
        self.conn.commit()

        return ticket_id

    def get_ticket(self, ticket_id: str) -> Optional[Dict[str, Any]]:
        """Get ticket by ID"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM tickets WHERE ticket_id = ?", (ticket_id,))
        row = cursor.fetchone()
        if row:
            ticket = dict(row)
            # Format timestamp as ISO 8601 with T separator
            ticket['created_at'] = ticket['created_at'].replace(' ', 'T')
            return ticket
        return None

    def update_ticket_status(self, ticket_id: str, status: str):
        """Update ticket status"""
        cursor = self.conn.cursor()
        cursor.execute(
            "UPDATE tickets SET status = ? WHERE ticket_id = ?",
            (status, ticket_id)
        )
        self.conn.commit()

    # ==================== UTILITY ====================

    def close(self):
        """Close database connection"""
        self.conn.close()

    def reset_database(self):
        """Delete database file and recreate (for testing)"""
        self.close()
        if os.path.exists(self.db_path):
            os.remove(self.db_path)
        self.__init__(self.db_path)


# Singleton instance
_db_instance = None

def get_database() -> Database:
    """Get database singleton instance"""
    global _db_instance
    if _db_instance is None:
        _db_instance = Database()
    return _db_instance
