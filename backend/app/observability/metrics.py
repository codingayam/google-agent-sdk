"""Metrics collection for observability"""

from prometheus_client import Counter, Histogram, Gauge, generate_latest
from typing import Dict, Any
import time

from app.observability.logger import get_logger

logger = get_logger(__name__)


# Define metrics
chat_requests_total = Counter(
    'chat_requests_total',
    'Total number of chat requests',
    ['model', 'stream']
)

chat_request_duration = Histogram(
    'chat_request_duration_seconds',
    'Chat request duration in seconds',
    ['model']
)

tool_executions_total = Counter(
    'tool_executions_total',
    'Total number of tool executions',
    ['tool_name', 'status']
)

active_sessions = Gauge(
    'active_sessions',
    'Number of active sessions'
)

tokens_used_total = Counter(
    'tokens_used_total',
    'Total tokens used',
    ['model', 'type']
)

errors_total = Counter(
    'errors_total',
    'Total number of errors',
    ['error_type']
)


class MetricsCollector:
    """Collect and expose metrics"""

    def __init__(self):
        """Initialize metrics collector"""
        logger.info("Metrics collector initialized")

    def record_chat_request(
        self,
        model: str,
        stream: bool,
        duration: float
    ) -> None:
        """Record a chat request

        Args:
            model: Model name
            stream: Whether streaming was used
            duration: Request duration in seconds
        """
        chat_requests_total.labels(
            model=model,
            stream=str(stream)
        ).inc()

        chat_request_duration.labels(
            model=model
        ).observe(duration)

    def record_tool_execution(
        self,
        tool_name: str,
        status: str
    ) -> None:
        """Record a tool execution

        Args:
            tool_name: Name of the tool
            status: Execution status (success/error)
        """
        tool_executions_total.labels(
            tool_name=tool_name,
            status=status
        ).inc()

    def set_active_sessions(self, count: int) -> None:
        """Set active sessions count

        Args:
            count: Number of active sessions
        """
        active_sessions.set(count)

    def record_tokens(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int
    ) -> None:
        """Record token usage

        Args:
            model: Model name
            prompt_tokens: Number of prompt tokens
            completion_tokens: Number of completion tokens
        """
        tokens_used_total.labels(
            model=model,
            type='prompt'
        ).inc(prompt_tokens)

        tokens_used_total.labels(
            model=model,
            type='completion'
        ).inc(completion_tokens)

    def record_error(self, error_type: str) -> None:
        """Record an error

        Args:
            error_type: Type of error
        """
        errors_total.labels(
            error_type=error_type
        ).inc()

    def get_metrics(self) -> bytes:
        """Get metrics in Prometheus format

        Returns:
            Metrics data
        """
        return generate_latest()


# Global metrics collector instance
metrics_collector = MetricsCollector()
