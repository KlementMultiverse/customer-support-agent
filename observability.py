"""
Observability Module - Structured Logging and Metrics

Provides:
- Structured JSON logging
- Metrics tracking (conversations, tokens, costs, tool usage)
- Dashboard/reporting
"""
import json
import logging
from datetime import datetime
from typing import Dict, Any, List
from pathlib import Path
from collections import defaultdict


class StructuredLogger:
    """
    Structured logger that outputs JSON logs
    """

    def __init__(self, log_file: str = "agent.log"):
        """
        Initialize structured logger

        Args:
            log_file: Path to log file
        """
        self.log_file = log_file

        # Create logs directory if it doesn't exist
        log_path = Path(log_file)
        log_path.parent.mkdir(parents=True, exist_ok=True)

        # Set up file logger
        self.logger = logging.getLogger("SupportAgent")
        self.logger.setLevel(logging.INFO)

        # File handler with JSON formatting
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(logging.Formatter('%(message)s'))
        self.logger.addHandler(file_handler)

        # Console handler for important messages
        console_handler = logging.StreamHandler()
        console_handler.setLevel(logging.WARNING)
        self.logger.addHandler(console_handler)

    def log_event(self, event_type: str, data: Dict[str, Any]):
        """
        Log structured event

        Args:
            event_type: Type of event (conversation_start, tool_call, etc.)
            data: Event data dictionary
        """
        log_entry = {
            'timestamp': datetime.utcnow().isoformat(),
            'event_type': event_type,
            **data
        }
        self.logger.info(json.dumps(log_entry))

    def log_conversation_start(self, conversation_id: str, user_message: str):
        """Log conversation start"""
        self.log_event('conversation_start', {
            'conversation_id': conversation_id,
            'user_message': user_message
        })

    def log_tool_call(self, conversation_id: str, function_name: str, arguments: Dict[str, Any]):
        """Log tool call"""
        self.log_event('tool_call', {
            'conversation_id': conversation_id,
            'function_name': function_name,
            'arguments': arguments
        })

    def log_tool_result(self, conversation_id: str, function_name: str, result: Any, success: bool):
        """Log tool result"""
        self.log_event('tool_result', {
            'conversation_id': conversation_id,
            'function_name': function_name,
            'success': success,
            'result': str(result)[:200]  # Truncate long results
        })

    def log_response(self, conversation_id: str, response: str, tokens_used: int, cost: float):
        """Log final response"""
        self.log_event('response', {
            'conversation_id': conversation_id,
            'response_length': len(response),
            'tokens_used': tokens_used,
            'cost_usd': cost
        })

    def log_error(self, conversation_id: str, error_type: str, error_message: str):
        """Log error"""
        self.log_event('error', {
            'conversation_id': conversation_id,
            'error_type': error_type,
            'error_message': error_message
        })


class MetricsTracker:
    """
    Tracks agent metrics for monitoring and analysis
    """

    def __init__(self):
        """Initialize metrics tracker"""
        self.metrics = {
            'total_conversations': 0,
            'total_input_tokens': 0,
            'total_output_tokens': 0,
            'total_cost_usd': 0.0,
            'tool_usage': defaultdict(int),  # Count per tool
            'error_count': 0,
            'average_response_time': 0.0,
            'conversations_by_hour': defaultdict(int)
        }
        self.conversation_times = []

    def record_conversation(self, input_tokens: int, output_tokens: int, cost: float,
                          tools_used: List[str], response_time: float):
        """
        Record conversation metrics

        Args:
            input_tokens: Input tokens used
            output_tokens: Output tokens used
            cost: Cost in USD
            tools_used: List of tool names used
            response_time: Response time in seconds
        """
        self.metrics['total_conversations'] += 1
        self.metrics['total_input_tokens'] += input_tokens
        self.metrics['total_output_tokens'] += output_tokens
        self.metrics['total_cost_usd'] += cost

        for tool in tools_used:
            self.metrics['tool_usage'][tool] += 1

        self.conversation_times.append(response_time)
        self.metrics['average_response_time'] = sum(self.conversation_times) / len(self.conversation_times)

        # Track by hour
        hour = datetime.utcnow().hour
        self.metrics['conversations_by_hour'][hour] += 1

    def record_error(self):
        """Record error occurrence"""
        self.metrics['error_count'] += 1

    def get_summary(self) -> Dict[str, Any]:
        """
        Get metrics summary

        Returns:
            Dictionary with all metrics
        """
        return {
            'total_conversations': self.metrics['total_conversations'],
            'total_tokens': self.metrics['total_input_tokens'] + self.metrics['total_output_tokens'],
            'total_cost_usd': round(self.metrics['total_cost_usd'], 4),
            'average_cost_per_conversation': round(
                self.metrics['total_cost_usd'] / max(self.metrics['total_conversations'], 1),
                4
            ),
            'tool_usage': dict(self.metrics['tool_usage']),
            'error_rate': round(
                self.metrics['error_count'] / max(self.metrics['total_conversations'], 1) * 100,
                2
            ),
            'average_response_time_seconds': round(self.metrics['average_response_time'], 2),
            'conversations_by_hour': dict(self.metrics['conversations_by_hour'])
        }

    def get_dashboard(self) -> str:
        """
        Get formatted dashboard string

        Returns:
            Pretty-printed dashboard
        """
        summary = self.get_summary()

        dashboard = f"""
╔══════════════════════════════════════════════════════════╗
║           AGENT OBSERVABILITY DASHBOARD                  ║
╠══════════════════════════════════════════════════════════╣
║                                                          ║
║  CONVERSATIONS                                           ║
║    Total: {summary['total_conversations']:<45} ║
║    Errors: {self.metrics['error_count']:<44} ║
║    Error Rate: {summary['error_rate']}%{' ' * (40 - len(str(summary['error_rate'])))} ║
║                                                          ║
║  PERFORMANCE                                             ║
║    Avg Response Time: {summary['average_response_time_seconds']}s{' ' * (35 - len(str(summary['average_response_time_seconds'])))} ║
║                                                          ║
║  COST ANALYSIS                                           ║
║    Total Tokens: {summary['total_tokens']:<39} ║
║    Total Cost: ${summary['total_cost_usd']:<38} ║
║    Avg Cost/Conversation: ${summary['average_cost_per_conversation']:<29} ║
║                                                          ║
║  TOOL USAGE                                              ║
"""

        for tool, count in summary['tool_usage'].items():
            dashboard += f"║    {tool}: {count}{' ' * (52 - len(tool) - len(str(count)))}║\n"

        dashboard += "║                                                          ║\n"
        dashboard += "╚══════════════════════════════════════════════════════════╝\n"

        return dashboard

    def save_report(self, filename: str = "metrics_report.json"):
        """
        Save metrics report to JSON file

        Args:
            filename: Output filename
        """
        report = {
            'generated_at': datetime.utcnow().isoformat(),
            'summary': self.get_summary(),
            'raw_metrics': {
                k: dict(v) if isinstance(v, defaultdict) else v
                for k, v in self.metrics.items()
            }
        }

        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)

        print(f"Metrics report saved to {filename}")
