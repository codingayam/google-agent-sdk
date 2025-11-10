"""Artifact storage for generated content"""

from typing import Dict, Any, List, Optional, Literal
import uuid
from datetime import datetime
from pathlib import Path
import json

from app.models import Artifact
from app.config import settings
from app.observability.logger import get_logger

logger = get_logger(__name__)


class ArtifactStore:
    """Store for managing artifacts (code, documents, images, data)"""

    def __init__(self):
        """Initialize artifact store"""
        # Use local storage for MVP
        # In production, use Google Cloud Storage
        self.storage_path = Path(settings.local_artifact_path)
        self.storage_path.mkdir(parents=True, exist_ok=True)

        # In-memory index for MVP
        self.artifacts: Dict[str, Artifact] = {}

        logger.info(f"Artifact store initialized at {self.storage_path}")

    async def create_artifact(
        self,
        session_id: str,
        artifact_type: Literal["code", "document", "image", "data"],
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Artifact:
        """Create and store an artifact

        Args:
            session_id: Session ID
            artifact_type: Type of artifact
            content: Artifact content
            metadata: Optional metadata

        Returns:
            Created artifact
        """
        artifact_id = str(uuid.uuid4())

        artifact = Artifact(
            artifact_id=artifact_id,
            session_id=session_id,
            artifact_type=artifact_type,
            content=content,
            metadata=metadata or {},
            created_at=datetime.utcnow()
        )

        # Store to disk
        artifact_file = self.storage_path / f"{artifact_id}.json"
        with open(artifact_file, 'w') as f:
            json.dump(artifact.dict(), f, default=str)

        # Store in memory
        self.artifacts[artifact_id] = artifact

        logger.info(f"Created artifact: {artifact_id} (type: {artifact_type})")

        return artifact

    async def get_artifact(self, artifact_id: str) -> Optional[Artifact]:
        """Get an artifact by ID

        Args:
            artifact_id: Artifact ID

        Returns:
            Artifact or None
        """
        # Check memory first
        if artifact_id in self.artifacts:
            return self.artifacts[artifact_id]

        # Load from disk
        artifact_file = self.storage_path / f"{artifact_id}.json"
        if artifact_file.exists():
            with open(artifact_file, 'r') as f:
                data = json.load(f)
                artifact = Artifact(**data)
                self.artifacts[artifact_id] = artifact
                return artifact

        return None

    async def list_artifacts(
        self,
        session_id: Optional[str] = None,
        artifact_type: Optional[str] = None
    ) -> List[Artifact]:
        """List artifacts with optional filtering

        Args:
            session_id: Filter by session ID
            artifact_type: Filter by artifact type

        Returns:
            List of artifacts
        """
        artifacts = list(self.artifacts.values())

        if session_id:
            artifacts = [a for a in artifacts if a.session_id == session_id]

        if artifact_type:
            artifacts = [a for a in artifacts if a.artifact_type == artifact_type]

        return artifacts

    async def delete_artifact(self, artifact_id: str) -> None:
        """Delete an artifact

        Args:
            artifact_id: Artifact ID
        """
        # Remove from disk
        artifact_file = self.storage_path / f"{artifact_id}.json"
        if artifact_file.exists():
            artifact_file.unlink()

        # Remove from memory
        if artifact_id in self.artifacts:
            del self.artifacts[artifact_id]

        logger.info(f"Deleted artifact: {artifact_id}")

    async def update_artifact(
        self,
        artifact_id: str,
        content: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Artifact]:
        """Update an artifact

        Args:
            artifact_id: Artifact ID
            content: New content
            metadata: New metadata

        Returns:
            Updated artifact or None
        """
        artifact = await self.get_artifact(artifact_id)
        if not artifact:
            return None

        if content is not None:
            artifact.content = content

        if metadata is not None:
            artifact.metadata.update(metadata)

        # Save to disk
        artifact_file = self.storage_path / f"{artifact_id}.json"
        with open(artifact_file, 'w') as f:
            json.dump(artifact.dict(), f, default=str)

        logger.info(f"Updated artifact: {artifact_id}")

        return artifact
