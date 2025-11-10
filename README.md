# Google Agent Development Kit - Production Application

A production-grade implementation of Google's Agent Development Kit (ADK) with a beautiful Next.js chat UI.

## Features

- **Streaming Chat Agent**: Real-time streaming responses using Google's Gemini models
- **Multi-Model Routing**: Support for multiple models with Gemini as default
- **Tools Integration**: Search, code execution, file operations, and custom tools
- **Workflows & Callbacks**: Complex multi-step workflows with event handling
- **Persistence**: Session management, state persistence, memory, and artifacts storage
- **Planning & Code Execution**: Autonomous planning with safe code execution
- **Observability**: Comprehensive logging, tracing, and metrics
- **Evaluation Framework**: Built-in evals for quality assurance
- **Resume Capability**: Continue interrupted sessions seamlessly
- **Cloud Run Ready**: Production deployment to Google Cloud Run

## Architecture

```
google-agent-sdk/
├── backend/              # Python FastAPI backend with Google ADK
│   ├── app/             # Main application code
│   ├── tools/           # Tool implementations
│   ├── workflows/       # Workflow definitions
│   ├── persistence/     # Database and storage
│   ├── planning/        # Planning and code execution
│   └── evals/           # Evaluation framework
├── frontend/            # Next.js 14+ chat UI
└── deployment/          # Cloud Run configuration
```

## Quick Start

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env with your credentials
python -m app.main
```

### Frontend Setup

```bash
cd frontend
npm install
cp .env.local.example .env.local
# Edit .env.local with your backend URL
npm run dev
```

Visit `http://localhost:3000` for the chat UI.

## Environment Variables

### Backend (.env)
- `GOOGLE_API_KEY`: Google AI API key for Gemini
- `GOOGLE_CLOUD_PROJECT`: GCP project ID
- `DATABASE_URL`: PostgreSQL connection string
- `REDIS_URL`: Redis URL for session management

### Frontend (.env.local)
- `NEXT_PUBLIC_API_URL`: Backend API URL

## Deployment

Deploy to Google Cloud Run:

```bash
gcloud run deploy google-agent-backend --source ./backend
gcloud run deploy google-agent-frontend --source ./frontend
```

## Documentation

- [Architecture Guide](docs/architecture.md)
- [API Reference](docs/api.md)
- [Tool Development](docs/tools.md)
- [Workflow Guide](docs/workflows.md)

## License

MIT
