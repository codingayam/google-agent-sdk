# Tool Development Guide

Learn how to create custom tools for your Google Agent Development Kit.

## What are Tools?

Tools are functions that the agent can use to extend its capabilities beyond text generation:
- Web search
- Code execution
- File operations
- API calls
- Database queries
- Custom business logic

## Built-in Tools

### 1. Web Search
Search the web for information.

**Location**: `backend/tools/search_tool.py`

**Usage:**
```python
result = await web_search(
    query="latest AI news",
    num_results=5
)
```

### 2. Code Execution
Execute Python code safely.

**Location**: `backend/tools/code_execution_tool.py`

**Usage:**
```python
result = await execute_code(
    code="print('Hello, World!')",
    timeout=30
)
```

## Creating a Custom Tool

### Step 1: Create Tool File

Create a new file in `backend/tools/`:

```python
# backend/tools/my_custom_tool.py

from typing import Dict, Any
from app.observability.logger import get_logger

logger = get_logger(__name__)


class MyCustomTool:
    """My custom tool description"""

    def __init__(self):
        self.name = "my_tool"
        self.description = "What this tool does"
        self.parameters = {
            "type": "object",
            "properties": {
                "param1": {
                    "type": "string",
                    "description": "First parameter"
                },
                "param2": {
                    "type": "integer",
                    "description": "Second parameter",
                    "default": 10
                }
            },
            "required": ["param1"]
        }

    async def execute(
        self,
        param1: str,
        param2: int = 10
    ) -> Dict[str, Any]:
        """Execute the tool

        Args:
            param1: First parameter
            param2: Second parameter

        Returns:
            Tool result
        """
        logger.info(f"Executing my_tool with {param1}, {param2}")

        # Your tool logic here
        result = {
            "status": "success",
            "data": f"Processed {param1} with value {param2}"
        }

        return result


# Export function for registry
async def my_tool(param1: str, param2: int = 10) -> Dict[str, Any]:
    """Tool function wrapper"""
    tool = MyCustomTool()
    return await tool.execute(param1, param2)
```

### Step 2: Register the Tool

In `backend/app/main.py`:

```python
from app.tools.my_custom_tool import my_tool

# In the lifespan function
tool_registry.register_tool(
    name="my_tool",
    description="What this tool does",
    parameters={
        "type": "object",
        "properties": {
            "param1": {"type": "string", "description": "First parameter"},
            "param2": {"type": "integer", "description": "Second parameter"}
        },
        "required": ["param1"]
    },
    function=my_tool,
    enabled=True
)
```

### Step 3: Test the Tool

```python
# Test directly
from app.tools.my_custom_tool import my_tool

result = await my_tool(param1="test", param2=42)
print(result)
```

## Tool Best Practices

### 1. Error Handling

Always handle errors gracefully:

```python
async def execute(self, param: str) -> Dict[str, Any]:
    try:
        # Tool logic
        result = do_something(param)
        return {"status": "success", "result": result}
    except ValueError as e:
        logger.error(f"Invalid parameter: {e}")
        return {"status": "error", "error": str(e)}
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return {"status": "error", "error": "Internal tool error"}
```

### 2. Logging

Log important operations:

```python
logger.info(f"Tool started with params: {params}")
logger.debug(f"Intermediate result: {intermediate}")
logger.error(f"Tool failed: {error}")
```

### 3. Timeouts

Add timeouts for long operations:

```python
import asyncio

async def execute(self, param: str) -> Dict[str, Any]:
    try:
        result = await asyncio.wait_for(
            long_operation(param),
            timeout=30.0
        )
        return {"status": "success", "result": result}
    except asyncio.TimeoutError:
        return {"status": "error", "error": "Operation timed out"}
```

### 4. Parameter Validation

Validate inputs:

```python
from pydantic import BaseModel, validator

class ToolParams(BaseModel):
    url: str
    timeout: int = 30

    @validator('url')
    def validate_url(cls, v):
        if not v.startswith('http'):
            raise ValueError('URL must start with http')
        return v

    @validator('timeout')
    def validate_timeout(cls, v):
        if v < 1 or v > 300:
            raise ValueError('Timeout must be 1-300 seconds')
        return v
```

### 5. Return Format

Consistent return format:

```python
# Success
{
    "status": "success",
    "result": {...},
    "metadata": {...}
}

# Error
{
    "status": "error",
    "error": "Error message",
    "error_type": "ValueError"
}
```

## Advanced Tool Examples

### Database Query Tool

```python
from typing import Dict, Any, List
import asyncpg

class DatabaseQueryTool:
    def __init__(self, connection_string: str):
        self.connection_string = connection_string

    async def execute(
        self,
        query: str,
        params: List[Any] = None
    ) -> Dict[str, Any]:
        try:
            conn = await asyncpg.connect(self.connection_string)

            # Read-only check
            if not query.strip().upper().startswith('SELECT'):
                return {"status": "error", "error": "Only SELECT queries allowed"}

            rows = await conn.fetch(query, *(params or []))
            await conn.close()

            return {
                "status": "success",
                "rows": [dict(row) for row in rows],
                "count": len(rows)
            }
        except Exception as e:
            return {"status": "error", "error": str(e)}
```

### HTTP API Tool

```python
import httpx
from typing import Dict, Any, Optional

class APICallTool:
    async def execute(
        self,
        url: str,
        method: str = "GET",
        headers: Optional[Dict[str, str]] = None,
        body: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                response = await client.request(
                    method=method,
                    url=url,
                    headers=headers,
                    json=body
                )

                return {
                    "status": "success",
                    "status_code": response.status_code,
                    "body": response.json() if response.headers.get('content-type') == 'application/json' else response.text,
                    "headers": dict(response.headers)
                }
            except Exception as e:
                return {"status": "error", "error": str(e)}
```

### File Operations Tool

```python
from pathlib import Path
from typing import Dict, Any

class FileOperationsTool:
    def __init__(self, base_path: str):
        self.base_path = Path(base_path)

    async def execute(
        self,
        operation: str,
        file_path: str,
        content: Optional[str] = None
    ) -> Dict[str, Any]:
        full_path = self.base_path / file_path

        # Security: prevent path traversal
        if not str(full_path).startswith(str(self.base_path)):
            return {"status": "error", "error": "Invalid path"}

        try:
            if operation == "read":
                content = full_path.read_text()
                return {"status": "success", "content": content}

            elif operation == "write":
                full_path.write_text(content or "")
                return {"status": "success", "message": "File written"}

            elif operation == "list":
                files = [f.name for f in full_path.iterdir()]
                return {"status": "success", "files": files}

            else:
                return {"status": "error", "error": f"Unknown operation: {operation}"}

        except Exception as e:
            return {"status": "error", "error": str(e)}
```

## Tool Security

### Input Sanitization

```python
import re
from html import escape

def sanitize_input(value: str) -> str:
    """Sanitize user input"""
    # Remove potentially dangerous characters
    value = escape(value)
    # Remove SQL injection patterns
    value = re.sub(r"('|(--)|;|\/\*|\*\/)", "", value)
    return value
```

### Rate Limiting

```python
from collections import defaultdict
from datetime import datetime, timedelta

class RateLimiter:
    def __init__(self, max_calls: int, time_window: int):
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls = defaultdict(list)

    def is_allowed(self, user_id: str) -> bool:
        now = datetime.now()
        cutoff = now - timedelta(seconds=self.time_window)

        # Clean old calls
        self.calls[user_id] = [
            t for t in self.calls[user_id] if t > cutoff
        ]

        if len(self.calls[user_id]) >= self.max_calls:
            return False

        self.calls[user_id].append(now)
        return True
```

### Sandboxing

For code execution, use containers:

```python
import docker

async def execute_in_sandbox(code: str) -> Dict[str, Any]:
    client = docker.from_env()

    try:
        container = client.containers.run(
            "python:3.11-alpine",
            command=f"python -c '{code}'",
            mem_limit="128m",
            cpu_quota=50000,
            network_disabled=True,
            remove=True,
            stdout=True,
            stderr=True
        )

        return {"status": "success", "output": container.decode()}
    except Exception as e:
        return {"status": "error", "error": str(e)}
```

## Testing Tools

```python
import pytest
from app.tools.my_custom_tool import my_tool

@pytest.mark.asyncio
async def test_my_tool_success():
    result = await my_tool(param1="test", param2=10)
    assert result["status"] == "success"
    assert "data" in result

@pytest.mark.asyncio
async def test_my_tool_error():
    result = await my_tool(param1="", param2=-1)
    assert result["status"] == "error"
```

## Tool Monitoring

Track tool usage with metrics:

```python
from app.observability.metrics import metrics_collector

async def execute(self, param: str) -> Dict[str, Any]:
    start_time = time.time()

    try:
        result = await do_work(param)
        status = "success"
        return result
    except Exception as e:
        status = "error"
        raise
    finally:
        duration = time.time() - start_time
        metrics_collector.record_tool_execution(
            tool_name=self.name,
            status=status
        )
```

## Resources

- [Google AI Function Calling](https://ai.google.dev/docs/function_calling)
- [Tool Registry Code](../backend/tools/registry.py)
- [Example Tools](../backend/tools/)
