"""Main FastAPI application"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from contextlib import asynccontextmanager
import uvicorn

from app.config import settings
from app.models import ChatRequest, ChatResponse, SessionCreate, SessionResponse
from app.agent import GoogleAgent
from app.tools.registry import ToolRegistry
from app.tools.search_tool import web_search
from app.tools.code_execution_tool import execute_code
from app.persistence.session_manager import SessionManager
from app.observability.logger import setup_logging, get_logger

# Setup logging
setup_logging(settings.log_level)
logger = get_logger(__name__)

# Initialize components
tool_registry = ToolRegistry()
session_manager = SessionManager()
agent = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global agent

    # Startup
    logger.info("Starting Google Agent Development Kit...")

    # Register tools
    tool_registry.register_tool(
        name="web_search",
        description="Search the web for information",
        parameters={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query"},
                "num_results": {"type": "integer", "description": "Number of results", "default": 5}
            },
            "required": ["query"]
        },
        function=web_search,
        enabled=True
    )

    tool_registry.register_tool(
        name="execute_code",
        description="Execute Python code safely",
        parameters={
            "type": "object",
            "properties": {
                "code": {"type": "string", "description": "Python code to execute"},
                "timeout": {"type": "integer", "description": "Timeout in seconds"}
            },
            "required": ["code"]
        },
        function=execute_code,
        enabled=settings.enable_code_execution
    )

    # Initialize agent
    agent = GoogleAgent(
        tool_registry=tool_registry,
        session_manager=session_manager,
    )

    logger.info("Application started successfully")

    yield

    # Shutdown
    logger.info("Shutting down...")


# Create FastAPI app
app = FastAPI(
    title="Google Agent Development Kit",
    description="Production-grade ADK application with streaming chat",
    version="1.0.0",
    lifespan=lifespan,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "Google Agent Development Kit",
        "version": "1.0.0",
        "status": "running"
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy"}


@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """Chat endpoint (non-streaming)

    Args:
        request: Chat request

    Returns:
        Chat response
    """
    try:
        if request.stream:
            raise HTTPException(
                status_code=400,
                detail="Use /chat/stream for streaming responses"
            )

        response = await agent.chat(request)
        return response

    except Exception as e:
        logger.error(f"Error in chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat/stream")
async def chat_stream(request: ChatRequest):
    """Chat endpoint with streaming

    Args:
        request: Chat request

    Returns:
        Server-sent events stream
    """
    try:
        return StreamingResponse(
            agent.chat_stream(request),
            media_type="text/event-stream",
        )

    except Exception as e:
        logger.error(f"Error in streaming chat endpoint: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/sessions", response_model=SessionResponse)
async def create_session(request: SessionCreate):
    """Create a new session

    Args:
        request: Session creation request

    Returns:
        Session data
    """
    try:
        session = await session_manager.create_session(
            user_id=request.user_id,
            metadata=request.metadata
        )
        return SessionResponse(
            session_id=session["session_id"],
            created_at=session["created_at"],
            updated_at=session["updated_at"],
            message_count=session["message_count"],
            metadata=session.get("metadata")
        )

    except Exception as e:
        logger.error(f"Error creating session: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/sessions/{session_id}", response_model=SessionResponse)
async def get_session(session_id: str):
    """Get session by ID

    Args:
        session_id: Session ID

    Returns:
        Session data
    """
    session = await session_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    return SessionResponse(
        session_id=session["session_id"],
        created_at=session["created_at"],
        updated_at=session["updated_at"],
        message_count=session["message_count"],
        metadata=session.get("metadata")
    )


@app.delete("/sessions/{session_id}")
async def delete_session(session_id: str):
    """Delete a session

    Args:
        session_id: Session ID

    Returns:
        Success message
    """
    await session_manager.delete_session(session_id)
    return {"message": "Session deleted successfully"}


@app.get("/tools")
async def list_tools():
    """List available tools

    Returns:
        List of tools
    """
    return {
        "tools": tool_registry.list_tools(),
        "declarations": tool_registry.get_tool_declarations()
    }


if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.environment == "development",
    )
