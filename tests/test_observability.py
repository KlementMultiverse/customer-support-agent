"""
Tests for observability module
"""
import pytest
import json
import os
from observability import StructuredLogger, MetricsTracker


class TestStructuredLogger:
    """Test structured logging"""

    def test_logger_initialization(self, tmp_path):
        """Test logger initializes correctly"""
        log_file = tmp_path / "test.log"
        logger = StructuredLogger(str(log_file))

        assert logger.log_file == str(log_file)
        assert log_file.exists()

    def test_log_conversation_start(self, tmp_path):
        """Test logging conversation start"""
        log_file = tmp_path / "test.log"
        logger = StructuredLogger(str(log_file))

        logger.log_conversation_start("conv123", "Hello")

        # Read log file
        with open(log_file) as f:
            log_entry = json.loads(f.readline())

        assert log_entry['event_type'] == 'conversation_start'
        assert log_entry['conversation_id'] == 'conv123'
        assert log_entry['user_message'] == 'Hello'
        assert 'timestamp' in log_entry

    def test_log_tool_call(self, tmp_path):
        """Test logging tool calls"""
        log_file = tmp_path / "test.log"
        logger = StructuredLogger(str(log_file))

        logger.log_tool_call("conv123", "search_faq", {"query": "password"})

        with open(log_file) as f:
            log_entry = json.loads(f.readline())

        assert log_entry['event_type'] == 'tool_call'
        assert log_entry['function_name'] == 'search_faq'
        assert log_entry['arguments'] == {"query": "password"}

    def test_log_tool_result(self, tmp_path):
        """Test logging tool results"""
        log_file = tmp_path / "test.log"
        logger = StructuredLogger(str(log_file))

        logger.log_tool_result("conv123", "search_faq", {"answer": "Reset via email"}, True)

        with open(log_file) as f:
            log_entry = json.loads(f.readline())

        assert log_entry['event_type'] == 'tool_result'
        assert log_entry['success'] is True

    def test_log_response(self, tmp_path):
        """Test logging responses"""
        log_file = tmp_path / "test.log"
        logger = StructuredLogger(str(log_file))

        logger.log_response("conv123", "Here's your answer", 1500, 0.002)

        with open(log_file) as f:
            log_entry = json.loads(f.readline())

        assert log_entry['event_type'] == 'response'
        assert log_entry['tokens_used'] == 1500
        assert log_entry['cost_usd'] == 0.002

    def test_log_error(self, tmp_path):
        """Test logging errors"""
        log_file = tmp_path / "test.log"
        logger = StructuredLogger(str(log_file))

        logger.log_error("conv123", "validation_error", "Input too long")

        with open(log_file) as f:
            log_entry = json.loads(f.readline())

        assert log_entry['event_type'] == 'error'
        assert log_entry['error_type'] == 'validation_error'
        assert log_entry['error_message'] == 'Input too long'


class TestMetricsTracker:
    """Test metrics tracking"""

    def test_metrics_initialization(self):
        """Test metrics tracker initializes correctly"""
        metrics = MetricsTracker()

        assert metrics.metrics['total_conversations'] == 0
        assert metrics.metrics['total_input_tokens'] == 0
        assert metrics.metrics['total_output_tokens'] == 0
        assert metrics.metrics['total_cost_usd'] == 0.0

    def test_record_conversation(self):
        """Test recording conversation metrics"""
        metrics = MetricsTracker()

        metrics.record_conversation(
            input_tokens=1000,
            output_tokens=500,
            cost=0.002,
            tools_used=['search_faq'],
            response_time=1.5
        )

        assert metrics.metrics['total_conversations'] == 1
        assert metrics.metrics['total_input_tokens'] == 1000
        assert metrics.metrics['total_output_tokens'] == 500
        assert metrics.metrics['total_cost_usd'] == 0.002
        assert metrics.metrics['tool_usage']['search_faq'] == 1
        assert metrics.metrics['average_response_time'] == 1.5

    def test_record_multiple_conversations(self):
        """Test recording multiple conversations"""
        metrics = MetricsTracker()

        metrics.record_conversation(1000, 500, 0.002, ['search_faq'], 1.5)
        metrics.record_conversation(1200, 600, 0.003, ['get_order_status'], 2.0)

        assert metrics.metrics['total_conversations'] == 2
        assert metrics.metrics['total_input_tokens'] == 2200
        assert metrics.metrics['total_output_tokens'] == 1100
        assert round(metrics.metrics['total_cost_usd'], 3) == 0.005
        assert metrics.metrics['average_response_time'] == 1.75

    def test_record_error(self):
        """Test recording errors"""
        metrics = MetricsTracker()

        metrics.record_error()
        metrics.record_error()

        assert metrics.metrics['error_count'] == 2

    def test_get_summary(self):
        """Test getting metrics summary"""
        metrics = MetricsTracker()

        metrics.record_conversation(1000, 500, 0.002, ['search_faq'], 1.5)
        metrics.record_error()

        summary = metrics.get_summary()

        assert summary['total_conversations'] == 1
        assert summary['total_tokens'] == 1500
        assert summary['total_cost_usd'] == 0.002
        assert summary['average_cost_per_conversation'] == 0.002
        assert summary['tool_usage'] == {'search_faq': 1}
        assert summary['error_rate'] == 100.0  # 1 error, 1 conversation

    def test_get_dashboard(self):
        """Test dashboard generation"""
        metrics = MetricsTracker()

        metrics.record_conversation(1000, 500, 0.002, ['search_faq'], 1.5)

        dashboard = metrics.get_dashboard()

        assert 'AGENT OBSERVABILITY DASHBOARD' in dashboard
        assert '1' in dashboard  # conversation count
        assert '$0.002' in dashboard  # cost

    def test_save_report(self, tmp_path):
        """Test saving metrics report"""
        metrics = MetricsTracker()

        metrics.record_conversation(1000, 500, 0.002, ['search_faq'], 1.5)

        report_file = tmp_path / "report.json"
        metrics.save_report(str(report_file))

        assert report_file.exists()

        with open(report_file) as f:
            report = json.load(f)

        assert 'generated_at' in report
        assert 'summary' in report
        assert report['summary']['total_conversations'] == 1
