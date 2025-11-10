"""Session resume functionality for handling interruptions"""

from typing import Dict, Any, Optional
from datetime import datetime, timedelta

from app.observability.logger import get_logger

logger = get_logger(__name__)


class SessionResume:
    """Handle session resumption after interruptions"""

    def __init__(self, session_manager):
        """Initialize session resume handler

        Args:
            session_manager: Session manager instance
        """
        self.session_manager = session_manager
        self.checkpoints: Dict[str, Dict[str, Any]] = {}
        logger.info("Session resume handler initialized")

    async def create_checkpoint(
        self,
        session_id: str,
        state: Dict[str, Any]
    ) -> str:
        """Create a checkpoint for resuming later

        Args:
            session_id: Session ID
            state: Current state to save

        Returns:
            Checkpoint ID
        """
        checkpoint_id = f"{session_id}_{datetime.utcnow().timestamp()}"

        # Get current session history
        history = await self.session_manager.get_history(session_id)

        checkpoint_data = {
            "session_id": session_id,
            "checkpoint_id": checkpoint_id,
            "created_at": datetime.utcnow(),
            "message_count": len(history),
            "state": state,
            "history": [msg.dict() for msg in history]
        }

        self.checkpoints[checkpoint_id] = checkpoint_data

        logger.info(f"Created checkpoint: {checkpoint_id}")

        return checkpoint_id

    async def resume_from_checkpoint(
        self,
        checkpoint_id: str
    ) -> Dict[str, Any]:
        """Resume a session from a checkpoint

        Args:
            checkpoint_id: Checkpoint ID

        Returns:
            Restored session data
        """
        checkpoint = self.checkpoints.get(checkpoint_id)

        if not checkpoint:
            raise ValueError(f"Checkpoint not found: {checkpoint_id}")

        logger.info(f"Resuming from checkpoint: {checkpoint_id}")

        # Restore session
        session_id = checkpoint["session_id"]
        session = await self.session_manager.get_session(session_id)

        if not session:
            # Create new session if it doesn't exist
            session = await self.session_manager.create_session()
            session_id = session["session_id"]

        return {
            "session_id": session_id,
            "checkpoint_id": checkpoint_id,
            "state": checkpoint["state"],
            "message_count": checkpoint["message_count"],
            "resumed_at": datetime.utcnow(),
            "can_continue": True
        }

    async def get_resumable_sessions(
        self,
        max_age_hours: int = 24
    ) -> list:
        """Get sessions that can be resumed

        Args:
            max_age_hours: Maximum age in hours for resumable sessions

        Returns:
            List of resumable session info
        """
        cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)

        resumable = []
        for checkpoint_id, checkpoint in self.checkpoints.items():
            if checkpoint["created_at"] > cutoff_time:
                resumable.append({
                    "checkpoint_id": checkpoint_id,
                    "session_id": checkpoint["session_id"],
                    "created_at": checkpoint["created_at"],
                    "message_count": checkpoint["message_count"]
                })

        return resumable

    async def delete_checkpoint(self, checkpoint_id: str) -> None:
        """Delete a checkpoint

        Args:
            checkpoint_id: Checkpoint ID
        """
        if checkpoint_id in self.checkpoints:
            del self.checkpoints[checkpoint_id]
            logger.info(f"Deleted checkpoint: {checkpoint_id}")

    async def auto_checkpoint(
        self,
        session_id: str,
        interval_messages: int = 10
    ) -> Optional[str]:
        """Automatically create checkpoints at intervals

        Args:
            session_id: Session ID
            interval_messages: Create checkpoint every N messages

        Returns:
            Checkpoint ID if created, None otherwise
        """
        session = await self.session_manager.get_session(session_id)

        if not session:
            return None

        message_count = session["message_count"]

        # Check if we should create a checkpoint
        if message_count > 0 and message_count % interval_messages == 0:
            state = {
                "auto_checkpoint": True,
                "message_count": message_count
            }
            return await self.create_checkpoint(session_id, state)

        return None
