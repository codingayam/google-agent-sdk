"""Multi-model routing configuration"""

from typing import Dict, Any, Optional, List
from enum import Enum
from pydantic import BaseModel

from app.observability.logger import get_logger

logger = get_logger(__name__)


class ModelProvider(str, Enum):
    """Supported model providers"""
    GOOGLE = "google"
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


class ModelConfig(BaseModel):
    """Model configuration"""
    name: str
    provider: ModelProvider
    max_tokens: int
    temperature: float
    supports_streaming: bool = True
    supports_tools: bool = True
    cost_per_1k_tokens: float = 0.0


class ModelRouter:
    """Route requests to appropriate models"""

    def __init__(self, default_model: str = "gemini-1.5-pro"):
        """Initialize model router

        Args:
            default_model: Default model to use
        """
        self.default_model = default_model
        self.models: Dict[str, ModelConfig] = {}

        # Register default models
        self._register_default_models()

        logger.info(f"Model router initialized with default: {default_model}")

    def _register_default_models(self) -> None:
        """Register default available models"""

        # Google Gemini models
        self.register_model(ModelConfig(
            name="gemini-1.5-pro",
            provider=ModelProvider.GOOGLE,
            max_tokens=8192,
            temperature=0.7,
            supports_streaming=True,
            supports_tools=True,
            cost_per_1k_tokens=0.0
        ))

        self.register_model(ModelConfig(
            name="gemini-1.5-flash",
            provider=ModelProvider.GOOGLE,
            max_tokens=8192,
            temperature=0.7,
            supports_streaming=True,
            supports_tools=True,
            cost_per_1k_tokens=0.0
        ))

        self.register_model(ModelConfig(
            name="gemini-pro",
            provider=ModelProvider.GOOGLE,
            max_tokens=2048,
            temperature=0.7,
            supports_streaming=True,
            supports_tools=False,
            cost_per_1k_tokens=0.0
        ))

    def register_model(self, config: ModelConfig) -> None:
        """Register a model

        Args:
            config: Model configuration
        """
        self.models[config.name] = config
        logger.info(f"Registered model: {config.name} ({config.provider})")

    def get_model(
        self,
        model_name: Optional[str] = None,
        require_streaming: bool = False,
        require_tools: bool = False
    ) -> ModelConfig:
        """Get model configuration

        Args:
            model_name: Optional model name
            require_streaming: Require streaming support
            require_tools: Require tool support

        Returns:
            Model configuration
        """
        # Use default if not specified
        name = model_name or self.default_model

        # Get model config
        config = self.models.get(name)

        if not config:
            logger.warning(f"Model {name} not found, using default")
            config = self.models[self.default_model]

        # Check requirements
        if require_streaming and not config.supports_streaming:
            logger.warning(f"Model {name} doesn't support streaming, finding alternative")
            # Find alternative that supports streaming
            for alt_config in self.models.values():
                if alt_config.supports_streaming and alt_config.provider == config.provider:
                    return alt_config

        if require_tools and not config.supports_tools:
            logger.warning(f"Model {name} doesn't support tools, finding alternative")
            # Find alternative that supports tools
            for alt_config in self.models.values():
                if alt_config.supports_tools and alt_config.provider == config.provider:
                    return alt_config

        return config

    def list_models(
        self,
        provider: Optional[ModelProvider] = None
    ) -> List[ModelConfig]:
        """List available models

        Args:
            provider: Optional filter by provider

        Returns:
            List of model configurations
        """
        models = list(self.models.values())

        if provider:
            models = [m for m in models if m.provider == provider]

        return models

    def get_best_model_for_task(
        self,
        task_type: str,
        max_cost: Optional[float] = None
    ) -> ModelConfig:
        """Get best model for a specific task

        Args:
            task_type: Type of task (chat, code, analysis, etc.)
            max_cost: Maximum cost per 1k tokens

        Returns:
            Best model configuration
        """
        # For MVP, return default
        # In production, implement sophisticated model selection based on task
        return self.get_model()
