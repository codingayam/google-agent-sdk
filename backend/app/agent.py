"""Google ADK Agent Implementation"""

import google.generativeai as genai
from typing import AsyncGenerator, Optional, Dict, Any, List
import json
import logging
from datetime import datetime

from app.config import settings
from app.models import Message, MessageRole, ChatRequest, ChatResponse
from app.tools.registry import ToolRegistry
from app.persistence.session_manager import SessionManager
from app.observability.logger import get_logger

logger = get_logger(__name__)


class GoogleAgent:
    """Main agent class using Google's Generative AI"""

    def __init__(
        self,
        tool_registry: ToolRegistry,
        session_manager: SessionManager,
    ):
        """Initialize the agent

        Args:
            tool_registry: Tool registry instance
            session_manager: Session manager instance
        """
        # Configure Google AI
        genai.configure(api_key=settings.google_api_key)

        self.tool_registry = tool_registry
        self.session_manager = session_manager
        self.default_model = settings.default_model
        self.fallback_model = settings.fallback_model

        logger.info(f"Agent initialized with model: {self.default_model}")

    def _get_model(self, model_name: Optional[str] = None) -> genai.GenerativeModel:
        """Get the generative model

        Args:
            model_name: Optional model name override

        Returns:
            GenerativeModel instance
        """
        model = model_name or self.default_model

        # Configure generation settings
        generation_config = {
            "temperature": settings.temperature,
            "max_output_tokens": settings.max_tokens,
        }

        # Create model with or without tools
        tools = None
        if settings.enable_code_execution:
            # Get available tools from registry
            tool_declarations = self.tool_registry.get_tool_declarations()
            if tool_declarations:
                tools = tool_declarations

        try:
            return genai.GenerativeModel(
                model_name=model,
                generation_config=generation_config,
                tools=tools if tools else None,
            )
        except Exception as e:
            logger.error(f"Error creating model {model}: {e}")
            # Fallback to simpler model
            logger.info(f"Falling back to {self.fallback_model}")
            return genai.GenerativeModel(
                model_name=self.fallback_model,
                generation_config=generation_config,
            )

    async def chat(
        self,
        request: ChatRequest,
    ) -> ChatResponse:
        """Process a chat request (non-streaming)

        Args:
            request: Chat request

        Returns:
            Chat response
        """
        # Get or create session
        session = await self.session_manager.get_or_create_session(request.session_id)
        session_id = session["session_id"]

        # Add user message to session
        await self.session_manager.add_message(
            session_id,
            Message(role=MessageRole.USER, content=request.message)
        )

        # Get conversation history
        history = await self.session_manager.get_history(session_id)

        # Get model
        model = self._get_model(request.model)

        # Start chat with history
        chat = model.start_chat(history=[
            {
                "role": "user" if msg.role == MessageRole.USER else "model",
                "parts": [msg.content]
            }
            for msg in history[:-1]  # Exclude the last message we just added
        ])

        # Send message
        try:
            response = await chat.send_message_async(request.message)
            response_text = response.text

            # Extract tool calls if any
            tool_calls = None
            if hasattr(response, 'candidates') and response.candidates:
                candidate = response.candidates[0]
                if hasattr(candidate, 'function_calls') and candidate.function_calls:
                    tool_calls = [
                        {
                            "name": fc.name,
                            "arguments": dict(fc.args)
                        }
                        for fc in candidate.function_calls
                    ]

            # Add assistant response to session
            await self.session_manager.add_message(
                session_id,
                Message(
                    role=MessageRole.ASSISTANT,
                    content=response_text,
                    metadata={"tool_calls": tool_calls} if tool_calls else None
                )
            )

            # Extract usage information
            usage = None
            if hasattr(response, 'usage_metadata'):
                usage = {
                    "prompt_tokens": response.usage_metadata.prompt_token_count,
                    "completion_tokens": response.usage_metadata.candidates_token_count,
                    "total_tokens": response.usage_metadata.total_token_count,
                }

            return ChatResponse(
                message=response_text,
                session_id=session_id,
                model=request.model or self.default_model,
                usage=usage,
                tool_calls=tool_calls,
                metadata={
                    "timestamp": datetime.utcnow().isoformat()
                }
            )

        except Exception as e:
            logger.error(f"Error processing chat: {e}")
            # Save error to session
            await self.session_manager.add_message(
                session_id,
                Message(
                    role=MessageRole.ASSISTANT,
                    content=f"I apologize, but I encountered an error: {str(e)}",
                    metadata={"error": True}
                )
            )
            raise

    async def chat_stream(
        self,
        request: ChatRequest,
    ) -> AsyncGenerator[str, None]:
        """Process a chat request with streaming

        Args:
            request: Chat request

        Yields:
            Server-sent events with response chunks
        """
        # Get or create session
        session = await self.session_manager.get_or_create_session(request.session_id)
        session_id = session["session_id"]

        # Add user message to session
        await self.session_manager.add_message(
            session_id,
            Message(role=MessageRole.USER, content=request.message)
        )

        # Get conversation history
        history = await self.session_manager.get_history(session_id)

        # Get model
        model = self._get_model(request.model)

        # Start chat with history
        chat = model.start_chat(history=[
            {
                "role": "user" if msg.role == MessageRole.USER else "model",
                "parts": [msg.content]
            }
            for msg in history[:-1]
        ])

        # Send message with streaming
        full_response = ""

        try:
            # Yield session ID first
            yield f"data: {json.dumps({'type': 'session', 'session_id': session_id})}\n\n"

            response = await chat.send_message_async(request.message, stream=True)

            async for chunk in response:
                if chunk.text:
                    full_response += chunk.text
                    yield f"data: {json.dumps({'type': 'content', 'content': chunk.text})}\n\n"

            # Add complete response to session
            await self.session_manager.add_message(
                session_id,
                Message(role=MessageRole.ASSISTANT, content=full_response)
            )

            # Send completion event
            yield f"data: {json.dumps({'type': 'done', 'message': full_response})}\n\n"

        except Exception as e:
            logger.error(f"Error in streaming chat: {e}")
            error_msg = f"Error: {str(e)}"
            yield f"data: {json.dumps({'type': 'error', 'error': error_msg})}\n\n"

            # Save error to session
            await self.session_manager.add_message(
                session_id,
                Message(
                    role=MessageRole.ASSISTANT,
                    content=error_msg,
                    metadata={"error": True}
                )
            )
