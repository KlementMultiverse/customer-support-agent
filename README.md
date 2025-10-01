# AI Customer Support Agent

> **A beginner-friendly guide to building your first AI agent using OpenAI and the ReAct pattern**

An intelligent customer support agent that learns, reasons, and takes actions using real tools and a database.

![Tests](https://img.shields.io/badge/tests-69%20passing-brightgreen)
![Python](https://img.shields.io/badge/python-3.11%2B-blue)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o--mini-orange)
![Level](https://img.shields.io/badge/level-1.2-blue)

---

## What Does This Do?

This AI agent can:
- **Answer questions** from a knowledge base (FAQ)
- **Look up orders** in real-time from a database
- **Create support tickets** when human help is needed

**The magic:** The agent decides which tool to use based on your question!

---

## Quick Demo

```bash
You: How do I reset my password?
Agent: [Searches FAQ] → "Click 'Forgot Password' on the login page..."

You: Where is my order ORD-12345?
Agent: [Checks database] → "Your order has shipped! Tracking: 1Z999..."

You: My package arrived damaged
Agent: [Creates ticket] → "I've created ticket TKT-1001 for our team..."
```

---

## NEW: Level 1.2 - Observability & Guardrails

**Production-ready features added:**

### Observability
- **Structured JSON Logging** - Track every conversation, tool call, and error
- **Real-time Metrics** - Monitor conversations, costs, response times
- **Dashboard** - Beautiful CLI dashboard showing agent performance
- **Reports** - Export metrics to JSON for analysis

### Guardrails
- **Input Validation** - Length limits, profanity detection, SQL injection prevention
- **Output Filtering** - Automatic PII masking (emails, phones, SSNs, credit cards)
- **Rate Limiting** - Prevent abuse with per-user request limits
- **Cost Controls** - Per-user budget enforcement

**New CLI Commands:**
```bash
/dashboard  - Show observability dashboard
/status     - View your rate limits and budget
/report     - Save metrics report to JSON
```

**Try it:**
```bash
python agent.py
/dashboard  # See the magic!
```

---

## Why Build This?

**Learn By Doing:**
- Understand how AI agents actually work (not just theory)
- Build with real databases (SQLite)
- Write proper tests like professional developers
- Control costs (each conversation costs ~$0.002)

**Real-World Pattern:**
This uses the **ReAct pattern** - the same approach used by ChatGPT plugins, LangChain agents, and AutoGPT.

---

## Getting Started

### Prerequisites

- Python 3.11+ installed
- OpenAI API key ([Get one here](https://platform.openai.com/api-keys))
- Basic terminal/command line knowledge

**No prior AI or programming experience needed!** This guide explains everything.

### Installation (5 minutes)

**Step 1: Clone the repository**
```bash
git clone <your-repo-url>
cd customer-support-agent
```

**Step 2: Create virtual environment**
```bash
python -m venv venv

# On Mac/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

**Step 3: Install dependencies**
```bash
pip install -r requirements.txt
```

**Step 4: Add your OpenAI API key**
```bash
cp .env.example .env
nano .env  # Or use any text editor
# Add: OPENAI_API_KEY=sk-your-actual-key-here
```

**Step 5: Run the agent!**
```bash
python agent.py
```

---

## How to Use

### Basic Queries

Try these example conversations:

**FAQ Questions:**
```
You: How do I reset my password?
You: What is your return policy?
You: How long does shipping take?
```

**Order Lookups:**
```
You: Where is order ORD-12345?
You: Check status of ORD-67890
```

**Create Support Tickets:**
```
You: My item arrived damaged
You: I need help with a refund
You: Package is missing items
```

### Commands

- `/stats` - Show token usage and cost
- `/reset` - Start fresh conversation
- `/quit` - Exit the agent

---

## How It Works: The ReAct Pattern

```
┌─────────────────────────────────────┐
│ USER                                │
│ "Where is my order ORD-12345?"     │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ AGENT THINKS (Reasoning)            │
│ "User wants order status.           │
│  I should call get_order_status()"  │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ AGENT ACTS (Action)                 │
│ Calls: get_order_status("ORD-12345")│
│ Database → Returns order data       │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ AGENT OBSERVES (Observation)        │
│ Receives: {"status": "shipped",    │
│           "tracking": "1Z999..."}   │
└──────────────┬──────────────────────┘
               │
               ▼
┌─────────────────────────────────────┐
│ AGENT RESPONDS (Response)           │
│ "Your order has shipped!            │
│  Tracking number: 1Z999..."         │
└─────────────────────────────────────┘
```

**This is called ReAct:** Reasoning + Acting

---

## Project Structure

```
customer-support-agent/
├── agent.py              # 🧠 The agent's brain (ReAct loop)
├── tools.py              # 🔧 3 tools the agent can use
├── database.py           # 💾 SQLite database layer
├── config.py             # ⚙️  Settings & API key
├── tests/                # ✅ 31 tests to verify everything works
│   ├── test_agent.py
│   └── test_tools.py
├── requirements.txt      # 📦 Python packages needed
└── .env.example          # 🔑 Template for your API key
```

---

## The 3 Tools

### 1. `search_faq(query)`

Searches the FAQ knowledge base using keyword matching.

**Example:**
```python
query = "How do I reset my password?"
result = {
    'answer': "Click 'Forgot Password' on login page...",
    'confidence': 0.75,
    'source': 'FAQ #1'
}
```

### 2. `get_order_status(order_id)`

Looks up order information from the database.

**Example:**
```python
order_id = "ORD-12345"
result = {
    'status': 'shipped',
    'tracking': '1Z999AA10123456784',
    'eta': '2025-10-05'
}
```

### 3. `create_ticket(issue, priority)`

Creates a support ticket for human agents.

**Example:**
```python
issue = "Package arrived damaged"
priority = "high"
result = {
    'ticket_id': 'TKT-1001',
    'created_at': '2025-09-30T18:30:00'
}
```

---

## Database

This project uses **SQLite** - a real database that stores data permanently.

### View Your Database

```bash
sqlite3 support.db
```

**Useful commands:**
```sql
-- See all tables
.tables

-- View FAQs
SELECT * FROM faqs;

-- View orders
SELECT * FROM orders;

-- View recent tickets
SELECT * FROM tickets ORDER BY created_at DESC LIMIT 5;

-- Exit
.quit
```

### Database Schema

**faqs** - Knowledge base
- question, answer, keywords

**orders** - Customer orders
- order_id, status, tracking, eta

**tickets** - Support tickets
- ticket_id, issue, priority, status

---

## Testing

### Run All Tests

```bash
pytest tests/ -v
```

**Expected output:**
```
tests/test_agent.py ......... (17 tests)
tests/test_tools.py ......... (14 tests)

29 passed in 0.55s ✅
```

### What Gets Tested

- ✅ All 3 tools work correctly
- ✅ Agent makes proper decisions
- ✅ Conversation memory works
- ✅ Token tracking is accurate
- ✅ Errors are handled gracefully
- ✅ Safety limits prevent infinite loops

---

## Cost Breakdown

Using **GPT-4o-mini** (the cheapest OpenAI model):

**Per Conversation (10 messages):**
- Input tokens: ~5,000 = $0.00075
- Output tokens: ~2,000 = $0.00120
- **Total: ~$0.002** (less than a penny!)

**Scale:**
- 1,000 conversations = ~$2.00
- 10,000 conversations = ~$20.00

**Budget-friendly for learning and small projects!**

---

## Key Concepts Explained

### What is an AI Agent?

An **AI agent** is an AI that can:
1. **Think** - Decide what to do
2. **Act** - Use tools to get information
3. **Respond** - Give you an answer

**Different from regular chatbots:**
- Chatbot: Just responds with text
- Agent: Can search databases, call APIs, take actions

### What is the ReAct Pattern?

**ReAct = Reasoning + Acting**

1. **Reasoning:** "What should I do?"
2. **Acting:** Execute the action (call a tool)
3. **Observing:** See the result
4. **Responding:** Answer the user

This pattern makes AI agents more reliable because they use real data instead of guessing.

### What is Function Calling?

OpenAI's **function calling** lets the AI decide which function to run:

```python
# You tell OpenAI: "These are the functions you can use"
tools = [
    {
        "name": "get_order_status",
        "description": "Look up order by ID",
        "parameters": {"order_id": "string"}
    }
]

# OpenAI decides: "User wants order info, I should call get_order_status"
# Your code: Executes the function and returns result
```

**The AI automatically picks the right tool!**

### Why SQLite?

**SQLite** is a real database (used by browsers, phones, apps) but:
- No server needed (just a file)
- Built into Python
- Fast enough for thousands of records
- Perfect for learning

Later you can upgrade to PostgreSQL/MySQL for production.

---

## Safety Features

### Max Iterations Limit

The agent stops after **2 API calls** to prevent:
- Infinite loops (agent calling tools forever)
- Runaway costs (each call costs money)
- Stuck conversations

**Normal flow uses 2 iterations:**
1. OpenAI decides which tool to call
2. OpenAI generates response with tool result

### Input Validation

All tools validate inputs:
- Empty strings rejected
- Order IDs must match format (ORD-12345)
- Priority must be valid (low/medium/high/urgent)

### Error Handling

If something goes wrong:
- Tool returns error message (not crash)
- Agent tells user there's a problem
- Logs help you debug

---

## Common Questions

**Q: Do I need to know Python?**
A: Basic knowledge helps, but the code is well-commented with clear explanations.

**Q: How much does OpenAI cost?**
A: About $0.002 per conversation. You can start with $5 credit = 2,500 conversations.

**Q: Can I add more tools?**
A: Yes! Add new functions to `tools.py` and define their JSON schemas in `TOOL_DEFINITIONS`. The agent will automatically learn to use them.

**Q: Is this production-ready?**
A: For learning and small projects, yes! For high-traffic production, you'd add authentication, better logging, and a production database.

**Q: Can this work with other LLMs?**
A: This implementation uses OpenAI's function calling API. Other providers (Anthropic Claude, Google Gemini) have similar features but different APIs.

---

## Troubleshooting

### "OpenAI API key required"

**Problem:** Missing or invalid API key

**Solution:**
```bash
# Check your .env file exists
ls -la .env

# Check it has your key
cat .env

# Should show: OPENAI_API_KEY=sk-...
```

### "No module named 'openai'"

**Problem:** Dependencies not installed

**Solution:**
```bash
# Make sure virtual environment is activated
source venv/bin/activate  # Mac/Linux
venv\Scripts\activate     # Windows

# Install dependencies
pip install -r requirements.txt
```

### "Database is locked"

**Problem:** Another process is using the database

**Solution:**
```bash
# Close any sqlite3 sessions
# Then restart agent
python agent.py
```

### Tests failing

**Problem:** Database or code issue

**Solution:**
```bash
# Reset database
rm support.db

# Run tests again
pytest tests/ -v
```

---

## Next Steps

### Immediate
1. ✅ Run the agent and try all 3 tools
2. ✅ Check `/stats` to see token usage
3. ✅ Inspect the database with `sqlite3 support.db`
4. ✅ Read the code in `agent.py`, `tools.py`, and `database.py`

### Enhancements
- Add more FAQ questions to the database
- Create a web UI with Streamlit or Gradio
- Add semantic search with embeddings
- Integrate with real CRM (HubSpot, Salesforce)
- Add more tools (check inventory, process refunds, etc.)
- Deploy to production (Docker + cloud)

---

## Resources

**Documentation:**
- [OpenAI Function Calling Guide](https://platform.openai.com/docs/guides/function-calling)
- [ReAct Paper (Research)](https://arxiv.org/abs/2210.03629)
- [SQLite Tutorial](https://www.sqlitetutorial.net/)

**Community:**
- OpenAI Developer Forum
- r/LangChain subreddit
- LangChain Discord

---

## License

MIT License - Free to use for learning and projects

---

## Acknowledgments

- **OpenAI** - GPT-4o-mini model and function calling API
- **ReAct Pattern** - Reasoning + Acting approach from research
- **Test-Driven Development** - Professional coding practices

---

## Project Stats

- **Code:** ~700 lines (agent + tools + database)
- **Tests:** 31 tests (29 passing)
- **Development time:** ~6 hours
- **Cost per conversation:** ~$0.002
- **Database:** 4 FAQs, 3 sample orders, auto-generated tickets

---

**Ready to try your AI agent?**

```bash
python agent.py
```
