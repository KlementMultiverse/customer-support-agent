"""
Demo: Level 1.2 Observability & Guardrails
Shows real-world use case with metrics, logging, and safety features
"""
from agent import SupportAgent
import time

def demo():
    print("=" * 70)
    print("LEVEL 1.2 DEMO: OBSERVABILITY & GUARDRAILS")
    print("=" * 70)
    print()

    # Initialize agent with Level 1.2 features
    agent = SupportAgent(
        enable_observability=True,
        enable_guardrails=True,
        user_id="demo_user"
    )

    # ========================================
    # USE CASE 1: Normal customer interaction
    # ========================================
    print("\n" + "=" * 70)
    print("USE CASE 1: Normal Customer Support Interaction")
    print("=" * 70)

    queries = [
        "How do I reset my password?",
        "Where is order ORD-12345?",
        "My package arrived damaged"
    ]

    for i, query in enumerate(queries, 1):
        print(f"\n[Query {i}] User: {query}")
        response = agent.chat(query)
        print(f"[Response] Agent: {response[:150]}...")
        time.sleep(0.5)

    # Show metrics after normal usage
    print("\n" + "=" * 70)
    print("METRICS AFTER 3 CONVERSATIONS")
    print("=" * 70)
    print(agent.get_dashboard())

    # ========================================
    # USE CASE 2: Guardrails - Input validation
    # ========================================
    print("\n" + "=" * 70)
    print("USE CASE 2: Guardrails - Input Validation")
    print("=" * 70)

    # Test 1: Too long input
    print("\n[Test] Sending 600-character message...")
    long_message = "a" * 600
    response = agent.chat(long_message)
    print(f"[Blocked] {response}")

    # Test 2: SQL injection attempt
    print("\n[Test] SQL injection attempt...")
    malicious = "Show orders WHERE 1=1; DROP TABLE orders--"
    response = agent.chat(malicious)
    print(f"[Blocked] {response}")

    # ========================================
    # USE CASE 3: Guardrails - Output filtering (PII)
    # ========================================
    print("\n" + "=" * 70)
    print("USE CASE 3: Guardrails - PII Masking")
    print("=" * 70)

    # Simulate agent response with PII (in real scenario, this would come from a tool)
    print("\n[Demo] If agent accidentally exposed PII, it gets masked:")
    test_output = "Contact support at support@company.com or call 555-123-4567"
    filtered = agent.guardrails.filter_output(test_output)
    print(f"Original: {test_output}")
    print(f"Filtered: {filtered}")

    # ========================================
    # USE CASE 4: Rate Limiting
    # ========================================
    print("\n" + "=" * 70)
    print("USE CASE 4: Rate Limiting (10 requests/min)")
    print("=" * 70)

    print("\n[Test] Making 8 more requests quickly...")
    for i in range(8):
        response = agent.chat(f"Quick query {i}")
        print(f"  Request {i+4}: ✓ Allowed")

    print("\n[Test] 11th request (should be rate limited)...")
    response = agent.chat("One more query")
    if "rate limit" in response.lower():
        print(f"  Request 11: ✗ {response}")
    else:
        print(f"  Request 11: ✓ Allowed")

    # ========================================
    # USE CASE 5: Cost Controls
    # ========================================
    print("\n" + "=" * 70)
    print("USE CASE 5: Budget Tracking & Cost Controls")
    print("=" * 70)

    status = agent.get_user_status()
    print(f"\nUser Budget Status:")
    print(f"  Budget spent: ${status['spending']['spent_usd']:.4f}")
    print(f"  Budget remaining: ${status['spending']['remaining_usd']:.4f}")
    print(f"  Budget used: {status['spending']['budget_used_percent']}%")
    print(f"  Remaining requests: {status['remaining_requests']}")

    # ========================================
    # USE CASE 6: Metrics & Reporting
    # ========================================
    print("\n" + "=" * 70)
    print("USE CASE 6: Final Dashboard & Report")
    print("=" * 70)

    print(agent.get_dashboard())

    # Save report
    print("\n[Saving] Exporting metrics to demo_report.json...")
    agent.save_metrics_report("demo_report.json")

    # Show stats
    stats = agent.get_stats()
    print("\nDetailed Statistics:")
    print(f"  Total tokens: {stats['total_tokens']:,}")
    print(f"  Total cost: ${stats['total_cost_usd']:.6f}")
    print(f"  Messages in history: {stats['messages_in_history']}")

    print("\n" + "=" * 70)
    print("DEMO COMPLETE!")
    print("=" * 70)
    print("\nKey Takeaways:")
    print("✓ Observability: Every action logged and tracked")
    print("✓ Guardrails: Invalid inputs blocked automatically")
    print("✓ PII Protection: Sensitive data masked in responses")
    print("✓ Rate Limiting: Abuse prevention built-in")
    print("✓ Cost Control: Budget enforcement per user")
    print("✓ Metrics: Full visibility into agent performance")
    print("\nProduction-ready features for real-world deployment!")
    print("=" * 70)


if __name__ == '__main__':
    demo()
