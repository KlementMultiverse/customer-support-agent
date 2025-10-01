"""
Customer Support Agent - ReAct Loop Implementation

This is the BRAIN of the system:
- Takes user messages
- Thinks about what to do (THOUGHT)
- Calls appropriate tools (ACTION)
- Processes results (OBSERVATION)
- Responds to user

ReAct = Reasoning + Acting

Level 1.2: Added Observability & Guardrails
- Structured logging
- Metrics tracking
- Input validation
- Output filtering
- Rate limiting
- Cost controls
"""
import json
import os
import time
import uuid
from typing import List, Dict, Any, Optional
from openai import OpenAI
from tools import SupportTools, TOOL_DEFINITIONS
from config import OPENAI_API_KEY, MODEL, MAX_RESPONSE_TOKENS, INPUT_PRICE_PER_1M, OUTPUT_PRICE_PER_1M
from observability import StructuredLogger, MetricsTracker
from guardrails import GuardrailsManager


class SupportAgent:
    """
    Customer Support Agent with ReAct loop

    Uses OpenAI function calling to decide which tools to use
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        enable_observability: bool = True,
        enable_guardrails: bool = True,
        user_id: str = "default_user"
    ):
        """
        Initialize agent

        Args:
            api_key: OpenAI API key (uses config if not provided)
            enable_observability: Enable logging and metrics
            enable_guardrails: Enable input/output validation and safety
            user_id: User identifier for rate limiting and cost tracking
        """
        self.api_key = api_key or OPENAI_API_KEY
        if not self.api_key:
            raise ValueError("OpenAI API key required. Set OPENAI_API_KEY in .env file")

        self.client = OpenAI(api_key=self.api_key)
        self.tools = SupportTools()
        self.model = MODEL
        self.conversation_history = []
        self.user_id = user_id

        # Tracking
        self.total_input_tokens = 0
        self.total_output_tokens = 0
        self.tools_used_in_conversation = []

        # Observability (Level 1.2)
        self.enable_observability = enable_observability
        if enable_observability:
            self.logger = StructuredLogger()
            self.metrics = MetricsTracker()
        else:
            self.logger = None
            self.metrics = None

        # Guardrails (Level 1.2)
        self.enable_guardrails = enable_guardrails
        if enable_guardrails:
            self.guardrails = GuardrailsManager(
                max_input_length=500,
                mask_pii=True,
                rate_limit_requests=10,
                rate_limit_window=60,
                max_cost_per_user=1.0
            )
        else:
            self.guardrails = None

    def chat(self, user_message: str) -> str:
        """
        Main chat interface - handles user message with ReAct loop

        Args:
            user_message: User's message

        Returns:
            Agent's response
        """
        # Generate unique conversation ID
        conversation_id = str(uuid.uuid4())[:8]
        start_time = time.time()
        tools_used = []

        # === GUARDRAILS: Input Validation ===
        if self.enable_guardrails:
            valid, error = self.guardrails.validate_input(
                self.user_id,
                user_message,
                estimated_cost=0.002
            )
            if not valid:
                if self.logger:
                    self.logger.log_error(conversation_id, "input_validation", error)
                return f"Error: {error}"

        # === OBSERVABILITY: Log conversation start ===
        if self.logger:
            self.logger.log_conversation_start(conversation_id, user_message)

        # Add user message to history
        self.conversation_history.append({
            'role': 'user',
            'content': user_message
        })

        # ReAct loop - keep going until we have a final answer
        max_iterations = 2  # Limit to 2: 1 tool call + 1 response
        iteration = 0

        try:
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

                    # === OBSERVABILITY: Log tool call ===
                    if self.logger:
                        self.logger.log_tool_call(conversation_id, function_name, function_args)

                    print(f"[AGENT THINKING] Calling {function_name} with {function_args}")

                    # Execute the tool (ACTION phase)
                    function_result = self._execute_tool(function_name, function_args)
                    tools_used.append(function_name)

                    # === OBSERVABILITY: Log tool result ===
                    if self.logger:
                        success = 'error' not in function_result
                        self.logger.log_tool_result(conversation_id, function_name, function_result, success)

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

                    # === GUARDRAILS: Filter output ===
                    if self.enable_guardrails:
                        final_answer = self.guardrails.filter_output(final_answer)

                    self.conversation_history.append({
                        'role': 'assistant',
                        'content': final_answer
                    })

                    # Calculate response time and cost
                    response_time = time.time() - start_time
                    cost = self._calculate_cost()

                    # === OBSERVABILITY: Log response ===
                    if self.logger:
                        self.logger.log_response(
                            conversation_id,
                            final_answer,
                            self.total_input_tokens + self.total_output_tokens,
                            cost
                        )

                    # === OBSERVABILITY: Record metrics ===
                    if self.metrics:
                        self.metrics.record_conversation(
                            self.total_input_tokens,
                            self.total_output_tokens,
                            cost,
                            tools_used,
                            response_time
                        )

                    # === GUARDRAILS: Record cost ===
                    if self.enable_guardrails:
                        self.guardrails.record_cost(self.user_id, cost)

                    return final_answer

            # Max iterations reached
            error_msg = "I apologize, but I'm having trouble processing your request. Could you try rephrasing?"
            if self.logger:
                self.logger.log_error(conversation_id, "max_iterations", "Max iterations reached")
            return error_msg

        except Exception as e:
            # Handle errors
            if self.logger:
                self.logger.log_error(conversation_id, "exception", str(e))
            if self.metrics:
                self.metrics.record_error()
            return f"I'm sorry, I encountered an error: {str(e)}"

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

    def _calculate_cost(self) -> float:
        """
        Calculate current session cost

        Returns:
            Cost in USD
        """
        input_cost = (self.total_input_tokens / 1_000_000) * INPUT_PRICE_PER_1M
        output_cost = (self.total_output_tokens / 1_000_000) * OUTPUT_PRICE_PER_1M
        return input_cost + output_cost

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

    def get_dashboard(self) -> str:
        """
        Get observability dashboard (Level 1.2)

        Returns:
            Formatted dashboard string
        """
        if not self.metrics:
            return "Observability not enabled"

        return self.metrics.get_dashboard()

    def get_user_status(self) -> Dict[str, Any]:
        """
        Get user status (guardrails) (Level 1.2)

        Returns:
            User status dictionary
        """
        if not self.guardrails:
            return {"message": "Guardrails not enabled"}

        return self.guardrails.get_user_status(self.user_id)

    def save_metrics_report(self, filename: str = "metrics_report.json"):
        """
        Save metrics report to file (Level 1.2)

        Args:
            filename: Output filename
        """
        if not self.metrics:
            print("Observability not enabled")
            return

        self.metrics.save_report(filename)

    def reset_conversation(self):
        """Reset conversation history"""
        self.conversation_history = []


def main():
    """Interactive CLI for testing the agent"""
    print("=" * 60)
    print("Customer Support Agent - Level 1.2")
    print("ReAct Pattern with Observability & Guardrails")
    print("=" * 60)
    print("\nCommands:")
    print("  /stats      - Show usage statistics")
    print("  /dashboard  - Show observability dashboard")
    print("  /status     - Show user status (rate limits, budget)")
    print("  /report     - Save metrics report to JSON")
    print("  /reset      - Reset conversation")
    print("  /quit       - Exit")
    print("=" * 60)
    print()

    # Initialize agent with observability and guardrails
    agent = SupportAgent(
        enable_observability=True,
        enable_guardrails=True,
        user_id="cli_user"
    )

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
                print("\n" + "=" * 60)
                print("USAGE STATISTICS")
                print("=" * 60)
                print(f"  Input tokens:  {stats['total_input_tokens']:,}")
                print(f"  Output tokens: {stats['total_output_tokens']:,}")
                print(f"  Total cost:    ${stats['total_cost_usd']:.6f}")
                print(f"  Messages:      {stats['messages_in_history']}")
                print("=" * 60 + "\n")
                continue

            elif user_input == '/dashboard':
                print(agent.get_dashboard())
                continue

            elif user_input == '/status':
                status = agent.get_user_status()
                print("\n" + "=" * 60)
                print("USER STATUS (GUARDRAILS)")
                print("=" * 60)
                print(f"  Remaining requests: {status.get('remaining_requests', 'N/A')}")
                spending = status.get('spending', {})
                print(f"  Budget spent: ${spending.get('spent_usd', 0):.4f}")
                print(f"  Budget remaining: ${spending.get('remaining_usd', 0):.4f}")
                print(f"  Budget used: {spending.get('budget_used_percent', 0)}%")
                print("=" * 60 + "\n")
                continue

            elif user_input == '/report':
                agent.save_metrics_report()
                print()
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
