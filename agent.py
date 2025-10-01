"""
Customer Support Agent - ReAct Loop Implementation

This is the BRAIN of the system:
- Takes user messages
- Thinks about what to do (THOUGHT)
- Calls appropriate tools (ACTION)
- Processes results (OBSERVATION)
- Responds to user

ReAct = Reasoning + Acting
"""
import json
import os
from typing import List, Dict, Any, Optional
from openai import OpenAI
from tools import SupportTools, TOOL_DEFINITIONS
from config import OPENAI_API_KEY, MODEL, MAX_RESPONSE_TOKENS, INPUT_PRICE_PER_1M, OUTPUT_PRICE_PER_1M


class SupportAgent:
    """
    Customer Support Agent with ReAct loop

    Uses OpenAI function calling to decide which tools to use
    """

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize agent

        Args:
            api_key: OpenAI API key (uses config if not provided)
        """
        self.api_key = api_key or OPENAI_API_KEY
        if not self.api_key:
            raise ValueError("OpenAI API key required. Set OPENAI_API_KEY in .env file")

        self.client = OpenAI(api_key=self.api_key)
        self.tools = SupportTools()
        self.model = MODEL
        self.conversation_history = []

        # Tracking
        self.total_input_tokens = 0
        self.total_output_tokens = 0

    def chat(self, user_message: str) -> str:
        """
        Main chat interface - handles user message with ReAct loop

        Args:
            user_message: User's message

        Returns:
            Agent's response
        """
        # Add user message to history
        self.conversation_history.append({
            'role': 'user',
            'content': user_message
        })

        # ReAct loop - keep going until we have a final answer
        max_iterations = 2  # Limit to 2: 1 tool call + 1 response
        iteration = 0

        while iteration < max_iterations:
            iteration += 1

            # Get response from OpenAI
            response = self.client.chat.completions.create(
                model=self.model,
                messages=self._build_messages(),
                tools=TOOL_DEFINITIONS,
                tool_choice='auto',  # Let model decide if tool is needed
                max_tokens=MAX_RESPONSE_TOKENS
            )

            # Track token usage
            self.total_input_tokens += response.usage.prompt_tokens
            self.total_output_tokens += response.usage.completion_tokens

            message = response.choices[0].message

            # Check if model wants to call a function (ACTION phase)
            if message.tool_calls:
                # Model decided to call a tool
                tool_call = message.tool_calls[0]
                function_name = tool_call.function.name
                function_args = json.loads(tool_call.function.arguments)

                print(f"[AGENT THINKING] Calling {function_name} with {function_args}")

                # Execute the tool (ACTION phase)
                function_result = self._execute_tool(function_name, function_args)

                print(f"[TOOL RESULT] {function_result}")

                # Add tool call and result to conversation (OBSERVATION phase)
                self.conversation_history.append({
                    'role': 'assistant',
                    'content': None,
                    'tool_calls': [{
                        'id': tool_call.id,
                        'type': 'function',
                        'function': {
                            'name': function_name,
                            'arguments': tool_call.function.arguments
                        }
                    }]
                })

                self.conversation_history.append({
                    'role': 'tool',
                    'tool_call_id': tool_call.id,
                    'content': json.dumps(function_result)
                })

                # Continue loop - model will process the observation
                continue

            else:
                # No tool call needed - model has final answer
                final_answer = message.content
                self.conversation_history.append({
                    'role': 'assistant',
                    'content': final_answer
                })

                return final_answer

        # Max iterations reached (shouldn't happen)
        return "I apologize, but I'm having trouble processing your request. Could you try rephrasing?"

    def _build_messages(self) -> List[Dict[str, Any]]:
        """
        Build message list for OpenAI API

        Returns:
            List of messages with system prompt
        """
        system_prompt = """You are a helpful customer support agent for an e-commerce company.

Your responsibilities:
- Answer customer questions using the FAQ knowledge base
- Check order status using order IDs
- Create support tickets for complex issues that need human escalation

Guidelines:
- Be friendly and professional
- Use available tools to get accurate information
- Never make up order information or tracking numbers
- If you don't have information, create a ticket for escalation
- Always provide order IDs in the exact format you receive them

Available tools:
1. search_faq - Search FAQ knowledge base
2. get_order_status - Look up order by ID (format: ORD-XXXXX)
3. create_ticket - Create support ticket for human agent
"""

        messages = [{'role': 'system', 'content': system_prompt}]
        messages.extend(self.conversation_history[-10:])  # Keep last 10 messages
        return messages

    def _execute_tool(self, function_name: str, function_args: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a tool function

        Args:
            function_name: Name of function to call
            function_args: Arguments to pass to function

        Returns:
            Function result
        """
        # Map function names to actual methods
        function_map = {
            'search_faq': self.tools.search_faq,
            'get_order_status': self.tools.get_order_status,
            'create_ticket': self.tools.create_ticket
        }

        if function_name not in function_map:
            return {'error': f'Unknown function: {function_name}'}

        try:
            # Call the function with unpacked arguments
            result = function_map[function_name](**function_args)
            return result
        except Exception as e:
            return {'error': f'Function execution error: {str(e)}'}

    def get_stats(self) -> Dict[str, Any]:
        """
        Get usage statistics

        Returns:
            Dictionary with token usage and cost
        """
        input_cost = (self.total_input_tokens / 1_000_000) * INPUT_PRICE_PER_1M
        output_cost = (self.total_output_tokens / 1_000_000) * OUTPUT_PRICE_PER_1M
        total_cost = input_cost + output_cost

        return {
            'total_input_tokens': self.total_input_tokens,
            'total_output_tokens': self.total_output_tokens,
            'total_tokens': self.total_input_tokens + self.total_output_tokens,
            'input_cost_usd': input_cost,
            'output_cost_usd': output_cost,
            'total_cost_usd': total_cost,
            'messages_in_history': len(self.conversation_history)
        }

    def reset_conversation(self):
        """Reset conversation history"""
        self.conversation_history = []


def main():
    """Interactive CLI for testing the agent"""
    print("Customer Support Agent (ReAct)")
    print("=" * 50)
    print("Commands:")
    print("  /stats - Show usage statistics")
    print("  /reset - Reset conversation")
    print("  /quit  - Exit")
    print("=" * 50)
    print()

    # Initialize agent
    agent = SupportAgent()

    while True:
        try:
            # Get user input
            user_input = input("You: ").strip()

            if not user_input:
                continue

            # Handle commands
            if user_input == '/quit':
                print("\nGoodbye!")
                break

            elif user_input == '/reset':
                agent.reset_conversation()
                print("Conversation reset\n")
                continue

            elif user_input == '/stats':
                stats = agent.get_stats()
                print("\nUsage Statistics:")
                print(f"  Input tokens:  {stats['total_input_tokens']:,}")
                print(f"  Output tokens: {stats['total_output_tokens']:,}")
                print(f"  Total cost:    ${stats['total_cost_usd']:.6f}")
                print(f"  Messages:      {stats['messages_in_history']}\n")
                continue

            # Get response from agent
            response = agent.chat(user_input)
            print(f"\nAgent: {response}\n")

        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break
        except Exception as e:
            print(f"\nError: {e}\n")


if __name__ == '__main__':
    main()
