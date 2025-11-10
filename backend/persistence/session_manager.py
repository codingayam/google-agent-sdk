"""Session management for maintaining conversation context"""

from typing import Dict, Any, List, Optional
import json
import uuid
from datetime import datetime
from collections import defaultdict

from app.models import Message, MessageRole
from app.observability.logger import get_logger

logger = get_logger(__name__)


class SessionManager:
    """Manages user sessions and conversation history"""

    def __init__(self):
        """Initialize session manager"""
        # In-memory storage for MVP
        # In production, use Redis or database
        self.sessions: Dict[str, Dict[str, Any]] = {}
        self.messages: Dict[str, List[Message]] = defaultdict(list)
        logger.info("Session manager initialized")

    async def create_session(
        self,
        user_id: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create a new session

        Args:
            user_id: Optional user ID
            metadata: Optional session metadata

        Returns:
            Session data
        """
        session_id = str(uuid.uuid4())
        session = {
            "session_id": session_id,
            "user_id": user_id,
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow(),
            "metadata": metadata or {},
            "message_count": 0,
        }
        self.sessions[session_id] = session
        logger.info(f"Created session: {session_id}")
        return session

    async def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session by ID

        Args:
            session_id: Session ID

        Returns:
            Session data or None
        """
        return self.sessions.get(session_id)

    async def get_or_create_session(
        self,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get existing session or create new one

        Args:
            session_id: Optional session ID

        Returns:
            Session data
        """
        if session_id and session_id in self.sessions:
            return self.sessions[session_id]
        return await self.create_session()

    async def update_session(
        self,
        session_id: str,
        metadata: Dict[str, Any]
    ) -> None:
        """Update session metadata

        Args:
            session_id: Session ID
            metadata: Metadata to update
        """
        if session_id in self.sessions:
            self.sessions[session_id]["metadata"].update(metadata)
            self.sessions[session_id]["updated_at"] = datetime.utcnow()
            logger.info(f"Updated session: {session_id}")

    async def add_message(
        self,
        session_id: str,
        message: Message
    ) -> None:
        """Add a message to session history

        Args:
            session_id: Session ID
            message: Message to add
        """
        self.messages[session_id].append(message)

        # Update session
        if session_id in self.sessions:
            self.sessions[session_id]["message_count"] += 1
            self.sessions[session_id]["updated_at"] = datetime.utcnow()

        logger.info(f"Added message to session {session_id}: {message.role}")

    async def get_history(
        self,
        session_id: str,
        limit: Optional[int] = None
    ) -> List[Message]:
        """Get conversation history for a session

        Args:
            session_id: Session ID
            limit: Optional limit on number of messages

        Returns:
            List of messages
        """
        messages = self.messages.get(session_id, [])
        if limit:
            messages = messages[-limit:]
        return messages

    async def clear_session(self, session_id: str) -> None:
        """Clear session history

        Args:
            session_id: Session ID
        """
        if session_id in self.messages:
            self.messages[session_id] = []
        if session_id in self.sessions:
            self.sessions[session_id]["message_count"] = 0
            self.sessions[session_id]["updated_at"] = datetime.utcnow()
        logger.info(f"Cleared session: {session_id}")

    async def delete_session(self, session_id: str) -> None:
        """Delete a session

        Args:
            session_id: Session ID
        """
        if session_id in self.sessions:
            del self.sessions[session_id]
        if session_id in self.messages:
            del self.messages[session_id]
        logger.info(f"Deleted session: {session_id}")

    async def list_sessions(
        self,
        user_id: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """List all sessions

        Args:
            user_id: Optional filter by user ID

        Returns:
            List of sessions
        """
        sessions = list(self.sessions.values())
        if user_id:
            sessions = [s for s in sessions if s.get("user_id") == user_id]
        return sessions
