# Quick Start Guide

Get your Google Agent Development Kit up and running in minutes!

## Prerequisites

- Python 3.11+
- Node.js 18+
- Google AI API key ([Get one here](https://makersuite.google.com/app/apikey))
- Git

## 1. Clone and Setup

```bash
git clone <your-repo-url>
cd google-agent-sdk
```

## 2. Backend Setup (5 minutes)

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your GOOGLE_API_KEY

# Start the server
python -m app.main
```

The backend will be running at `http://localhost:8000`

### Verify Backend

Open `http://localhost:8000/docs` to see the interactive API documentation.

## 3. Frontend Setup (5 minutes)

Open a new terminal:

```bash
cd frontend

# Install dependencies
npm install

# Configure environment
cp .env.local.example .env.local
# Edit .env.local if needed (default points to localhost:8000)

# Start the development server
npm run dev
```

The frontend will be running at `http://localhost:3000`

## 4. Start Chatting!

1. Open your browser to `http://localhost:3000`
2. You'll see a beautiful chat interface
3. Type a message and press Enter
4. Watch the AI respond in real-time with streaming!

## Example Prompts to Try

- "Explain quantum computing in simple terms"
- "Write a Python function to calculate fibonacci numbers"
- "What are the benefits of serverless architecture?"
- "Create a plan for building a todo app"

## Features You Can Use

### Streaming Chat
All responses stream in real-time for a better user experience.

### Session Persistence
Your conversations are automatically saved. The session ID is shown in the header.

### Tool Integration
The agent can use tools like web search and code execution.

### Code Execution
Ask the agent to run Python code:
```
"Run this Python code: print('Hello from the agent!')"
```

## What's Next?

- [Architecture Overview](docs/architecture.md)
- [API Documentation](docs/api.md)
- [Adding Custom Tools](docs/tools.md)
- [Deploying to Cloud Run](docs/deployment.md)

## Troubleshooting

### Backend won't start
- Check your GOOGLE_API_KEY is set correctly in `.env`
- Ensure port 8000 is not in use
- Verify Python 3.11+ is installed: `python --version`

### Frontend won't connect
- Ensure backend is running on port 8000
- Check NEXT_PUBLIC_API_URL in `.env.local`
- Clear browser cache and reload

### API key errors
- Verify your Google AI API key is valid
- Check you have API access enabled
- Ensure no extra spaces in the `.env` file

## Getting Help

- Check the [FAQ](docs/faq.md)
- Read the [full documentation](README.md)
- Open an issue on GitHub

Happy building! 🚀
