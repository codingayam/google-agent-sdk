"""Data models for the application"""

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any, Literal
from datetime import datetime
from enum import Enum


class MessageRole(str, Enum):
    """Message role enumeration"""
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
    TOOL = "tool"


class Message(BaseModel):
    """Chat message model"""
    role: MessageRole
    content: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[Dict[str, Any]] = None


class ChatRequest(BaseModel):
    """Request model for chat endpoint"""
    message: str
    session_id: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[float] = None
    max_tokens: Optional[int] = None
    stream: bool = True
    tools_enabled: bool = True
    memory_enabled: bool = True


class ChatResponse(BaseModel):
    """Response model for chat endpoint"""
    message: str
    session_id: str
    model: str
    usage: Optional[Dict[str, int]] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    metadata: Optional[Dict[str, Any]] = None


class SessionCreate(BaseModel):
    """Session creation request"""
    user_id: Optional[str] = None
    metadata: Optional[Dict[str, Any]] = None


class SessionResponse(BaseModel):
    """Session response model"""
    session_id: str
    created_at: datetime
    updated_at: datetime
    message_count: int
    metadata: Optional[Dict[str, Any]] = None


class ToolDefinition(BaseModel):
    """Tool definition model"""
    name: str
    description: str
    parameters: Dict[str, Any]
    enabled: bool = True


class WorkflowStep(BaseModel):
    """Workflow step definition"""
    step_id: str
    name: str
    tool: str
    parameters: Dict[str, Any]
    dependencies: List[str] = []


class WorkflowDefinition(BaseModel):
    """Workflow definition model"""
    workflow_id: str
    name: str
    description: str
    steps: List[WorkflowStep]
    enabled: bool = True


class EvalResult(BaseModel):
    """Evaluation result model"""
    eval_id: str
    test_name: str
    passed: bool
    score: Optional[float] = None
    expected: Any
    actual: Any
    timestamp: datetime = Field(default_factory=datetime.utcnow)


class Artifact(BaseModel):
    """Artifact model for storing generated content"""
    artifact_id: str
    session_id: str
    artifact_type: Literal["code", "document", "image", "data"]
    content: str
    metadata: Optional[Dict[str, Any]] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)


class PlanStep(BaseModel):
    """Planning step model"""
    step_number: int
    description: str
    action: str
    parameters: Dict[str, Any]
    estimated_duration: Optional[int] = None
    dependencies: List[int] = []


class Plan(BaseModel):
    """Plan model for multi-step tasks"""
    plan_id: str
    goal: str
    steps: List[PlanStep]
    status: Literal["pending", "in_progress", "completed", "failed"]
    current_step: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
