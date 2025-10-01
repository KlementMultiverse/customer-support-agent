"""Configuration settings for customer support agent"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# OpenAI settings
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = "gpt-4o-mini"

# Token limits
MAX_CONTEXT_TOKENS = 4000
MAX_RESPONSE_TOKENS = 500

# Conversation settings
MAX_CONVERSATION_HISTORY = 10

# Cost tracking (prices per 1M tokens)
INPUT_PRICE_PER_1M = 0.15  # $0.15 per 1M input tokens
OUTPUT_PRICE_PER_1M = 0.60  # $0.60 per 1M output tokens
