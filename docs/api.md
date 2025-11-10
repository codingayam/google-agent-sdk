# API Reference

Complete API documentation for the Google Agent Development Kit backend.

## Base URL

- **Development**: `http://localhost:8000`
- **Production**: Your Cloud Run URL

## Authentication

Currently no authentication required (add as needed for production).

## Endpoints

### Health & Status

#### GET /
Root endpoint with service info.

**Response:**
```json
{
  "name": "Google Agent Development Kit",
  "version": "1.0.0",
  "status": "running"
}
```

#### GET /health
Health check endpoint.

**Response:**
```json
{
  "status": "healthy"
}
```

### Chat

#### POST /chat
Non-streaming chat endpoint.

**Request Body:**
```json
{
  "message": "Hello, how are you?",
  "session_id": "optional-session-id",
  "model": "gemini-1.5-pro",
  "temperature": 0.7,
  "max_tokens": 8192,
  "stream": false,
  "tools_enabled": true,
  "memory_enabled": true
}
```

**Response:**
```json
{
  "message": "I'm doing well, thank you! How can I help you today?",
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "model": "gemini-1.5-pro",
  "usage": {
    "prompt_tokens": 12,
    "completion_tokens": 15,
    "total_tokens": 27
  },
  "tool_calls": null,
  "metadata": {
    "timestamp": "2024-01-15T10:30:00Z"
  }
}
```

#### POST /chat/stream
Streaming chat endpoint with Server-Sent Events.

**Request Body:** Same as `/chat`

**Response:** Text/event-stream

Events:
```
data: {"type": "session", "session_id": "550e8400-e29b-41d4-a716-446655440000"}

data: {"type": "content", "content": "Hello"}

data: {"type": "content", "content": " there!"}

data: {"type": "done", "message": "Hello there!"}
```

Error event:
```
data: {"type": "error", "error": "Error message"}
```

### Sessions

#### POST /sessions
Create a new session.

**Request Body:**
```json
{
  "user_id": "optional-user-id",
  "metadata": {
    "custom": "data"
  }
}
```

**Response:**
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "created_at": "2024-01-15T10:00:00Z",
  "updated_at": "2024-01-15T10:00:00Z",
  "message_count": 0,
  "metadata": {
    "custom": "data"
  }
}
```

#### GET /sessions/{session_id}
Get session details.

**Response:**
```json
{
  "session_id": "550e8400-e29b-41d4-a716-446655440000",
  "created_at": "2024-01-15T10:00:00Z",
  "updated_at": "2024-01-15T10:30:00Z",
  "message_count": 10,
  "metadata": {}
}
```

#### DELETE /sessions/{session_id}
Delete a session.

**Response:**
```json
{
  "message": "Session deleted successfully"
}
```

### Tools

#### GET /tools
List available tools.

**Response:**
```json
{
  "tools": ["web_search", "execute_code"],
  "declarations": [
    {
      "name": "web_search",
      "description": "Search the web for information",
      "parameters": {
        "type": "object",
        "properties": {
          "query": {
            "type": "string",
            "description": "Search query"
          }
        }
      }
    }
  ]
}
```

### Metrics (Prometheus)

#### GET /metrics
Prometheus metrics endpoint.

**Response:** Prometheus text format

```
# HELP chat_requests_total Total number of chat requests
# TYPE chat_requests_total counter
chat_requests_total{model="gemini-1.5-pro",stream="true"} 42.0
```

## Error Responses

All errors follow this format:

```json
{
  "detail": "Error message describing what went wrong"
}
```

### Status Codes

- `200` - Success
- `400` - Bad Request (invalid input)
- `404` - Not Found
- `500` - Internal Server Error

## Rate Limits

Default: No rate limiting (add as needed)

## WebSocket Support

Not currently implemented. Use SSE for streaming.

## CORS

Configured origins:
- `http://localhost:3000` (development)
- `http://localhost:3001`
- Your production domain

## Examples

### cURL Examples

**Simple chat:**
```bash
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What is 2+2?",
    "stream": false
  }'
```

**Streaming chat:**
```bash
curl -N -X POST http://localhost:8000/chat/stream \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Tell me a story",
    "stream": true
  }'
```

**Create session:**
```bash
curl -X POST http://localhost:8000/sessions \
  -H "Content-Type: application/json" \
  -d '{
    "metadata": {"source": "web"}
  }'
```

### Python Examples

```python
import requests
import json

# Non-streaming chat
response = requests.post(
    "http://localhost:8000/chat",
    json={
        "message": "Hello!",
        "stream": False
    }
)
print(response.json())

# Streaming chat
response = requests.post(
    "http://localhost:8000/chat/stream",
    json={
        "message": "Tell me a joke",
        "stream": True
    },
    stream=True
)

for line in response.iter_lines():
    if line:
        line = line.decode('utf-8')
        if line.startswith('data: '):
            data = json.loads(line[6:])
            if data['type'] == 'content':
                print(data['content'], end='', flush=True)
```

### JavaScript Examples

```javascript
// Non-streaming
const response = await fetch('http://localhost:8000/chat', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
  },
  body: JSON.stringify({
    message: 'Hello!',
    stream: false,
  }),
});
const data = await response.json();
console.log(data.message);

// Streaming with EventSource
const eventSource = new EventSource(
  'http://localhost:8000/chat/stream',
  {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      message: 'Tell me a story',
      stream: true,
    }),
  }
);

eventSource.onmessage = (event) => {
  const data = JSON.parse(event.data);
  if (data.type === 'content') {
    console.log(data.content);
  }
};
```

## OpenAPI Documentation

Interactive API documentation available at:
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`
- **OpenAPI JSON**: `http://localhost:8000/openapi.json`
