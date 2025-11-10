# Deployment Guide

Complete guide to deploying your Google Agent Development Kit to production.

## Cloud Run Deployment (Recommended)

### Prerequisites

1. **Google Cloud Account** with billing enabled
2. **gcloud CLI** installed and configured
3. **Docker** installed locally (for testing)
4. **Google AI API Key**

### Quick Deploy

The easiest way to deploy:

```bash
./deploy.sh
```

This script will:
- Enable required GCP APIs
- Build Docker images
- Deploy to Cloud Run
- Output service URLs

### Manual Deployment

If you prefer manual control:

#### 1. Setup GCP Project

```bash
# Set project
export PROJECT_ID=your-project-id
gcloud config set project $PROJECT_ID

# Enable APIs
gcloud services enable \
  cloudbuild.googleapis.com \
  run.googleapis.com \
  containerregistry.googleapis.com \
  aiplatform.googleapis.com \
  secretmanager.googleapis.com
```

#### 2. Create Secrets

```bash
# Create secret for Google API key
echo -n "your-google-api-key" | \
  gcloud secrets create google-api-key --data-file=-

# Grant access to Cloud Run
gcloud secrets add-iam-policy-binding google-api-key \
  --member="serviceAccount:$PROJECT_ID@appspot.gserviceaccount.com" \
  --role="roles/secretmanager.secretAccessor"
```

#### 3. Build Images

```bash
# Build backend
cd backend
gcloud builds submit --tag gcr.io/$PROJECT_ID/google-agent-backend

# Build frontend
cd ../frontend
gcloud builds submit --tag gcr.io/$PROJECT_ID/google-agent-frontend
```

#### 4. Deploy Backend

```bash
gcloud run deploy google-agent-backend \
  --image gcr.io/$PROJECT_ID/google-agent-backend \
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated \
  --memory 2Gi \
  --cpu 2 \
  --max-instances 10 \
  --set-secrets GOOGLE_API_KEY=google-api-key:latest \
  --set-env-vars ENVIRONMENT=production
```

#### 5. Deploy Frontend

Get the backend URL first:

```bash
export BACKEND_URL=$(gcloud run services describe google-agent-backend \
  --region us-central1 --format 'value(status.url)')
```

Deploy frontend:

```bash
gcloud run deploy google-agent-frontend \
  --image gcr.io/$PROJECT_ID/google-agent-frontend \
  --region us-central1 \
  --platform managed \
  --allow-unauthenticated \
  --memory 1Gi \
  --cpu 1 \
  --max-instances 5 \
  --set-env-vars NEXT_PUBLIC_API_URL=$BACKEND_URL
```

### 6. Verify Deployment

```bash
# Get frontend URL
gcloud run services describe google-agent-frontend \
  --region us-central1 --format 'value(status.url)'

# Visit the URL in your browser
```

## Production Optimizations

### 1. Custom Domain

```bash
# Map custom domain
gcloud run domain-mappings create \
  --service google-agent-frontend \
  --domain your-domain.com \
  --region us-central1
```

### 2. CDN Configuration

```bash
# Enable Cloud CDN
gcloud compute backend-services update google-agent-frontend \
  --enable-cdn \
  --global
```

### 3. Database Setup

For production persistence, use Cloud SQL:

```bash
# Create PostgreSQL instance
gcloud sql instances create agent-db \
  --database-version=POSTGRES_14 \
  --tier=db-f1-micro \
  --region=us-central1

# Create database
gcloud sql databases create agent_data \
  --instance=agent-db

# Update backend with connection
gcloud run services update google-agent-backend \
  --add-cloudsql-instances $PROJECT_ID:us-central1:agent-db \
  --set-env-vars DATABASE_URL=postgresql://user:pass@/agent_data?host=/cloudsql/$PROJECT_ID:us-central1:agent-db
```

### 4. Redis for Sessions

```bash
# Create Redis instance
gcloud redis instances create agent-sessions \
  --size=1 \
  --region=us-central1 \
  --tier=basic

# Get Redis IP
export REDIS_IP=$(gcloud redis instances describe agent-sessions \
  --region=us-central1 --format 'value(host)')

# Update backend
gcloud run services update google-agent-backend \
  --set-env-vars REDIS_URL=redis://$REDIS_IP:6379
```

### 5. Monitoring Setup

```bash
# Create uptime check
gcloud monitoring uptime create google-agent-health \
  --resource-type=uptime-url \
  --host=your-domain.com \
  --path=/health

# Create alert policy
gcloud alpha monitoring policies create \
  --notification-channels=your-channel-id \
  --display-name="Agent Downtime Alert" \
  --condition-display-name="Agent Unreachable"
```

## Alternative Deployments

### Docker Compose (Development)

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - GOOGLE_API_KEY=${GOOGLE_API_KEY}
      - DATABASE_URL=postgresql://postgres:postgres@db:5432/agent_db
      - REDIS_URL=redis://redis:6379
    depends_on:
      - db
      - redis

  frontend:
    build: ./frontend
    ports:
      - "3000:3000"
    environment:
      - NEXT_PUBLIC_API_URL=http://localhost:8000
    depends_on:
      - backend

  db:
    image: postgres:14
    environment:
      - POSTGRES_DB=agent_db
      - POSTGRES_PASSWORD=postgres
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7-alpine
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  redis_data:
```

Run:

```bash
docker-compose up -d
```

### Kubernetes (Advanced)

See `k8s/` directory for Kubernetes manifests.

Basic deployment:

```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/backend-deployment.yaml
kubectl apply -f k8s/frontend-deployment.yaml
kubectl apply -f k8s/ingress.yaml
```

## Environment Variables

### Backend

Required:
- `GOOGLE_API_KEY` - Your Google AI API key
- `DATABASE_URL` - Database connection string
- `REDIS_URL` - Redis connection string

Optional:
- `DEFAULT_MODEL` - Default model (gemini-1.5-pro)
- `MAX_TOKENS` - Max response tokens (8192)
- `TEMPERATURE` - Model temperature (0.7)
- `LOG_LEVEL` - Logging level (INFO)
- `ENABLE_CODE_EXECUTION` - Enable code tool (true)

### Frontend

Required:
- `NEXT_PUBLIC_API_URL` - Backend API URL

## Scaling Configuration

### Auto-scaling

```bash
# Configure auto-scaling
gcloud run services update google-agent-backend \
  --min-instances=1 \
  --max-instances=100 \
  --cpu-throttling \
  --concurrency=80
```

### Resource Limits

Recommended settings:

| Component | Memory | CPU | Instances |
|-----------|--------|-----|-----------|
| Backend   | 2Gi    | 2   | 1-100     |
| Frontend  | 1Gi    | 1   | 1-50      |

## Security Checklist

- [ ] API keys stored in Secret Manager
- [ ] HTTPS enforced (Cloud Run default)
- [ ] CORS configured correctly
- [ ] Rate limiting enabled
- [ ] Authentication implemented (if needed)
- [ ] Database encrypted at rest
- [ ] Regular security updates
- [ ] Audit logging enabled

## Cost Optimization

### Tips to Reduce Costs

1. **Use minimum instances = 0** (cold starts acceptable)
2. **Enable CPU throttling** when not serving requests
3. **Use Gemini Flash** for simple queries
4. **Implement caching** for common queries
5. **Set request timeouts**
6. **Monitor and alert** on unusual usage

### Estimated Costs (Monthly)

*Based on moderate usage (10K requests/month):*

- Cloud Run: $10-30
- Cloud SQL: $10-50
- Redis: $20-40
- Storage: $1-5
- API calls: Variable (Google AI is free tier available)

**Total**: ~$50-150/month

## Monitoring

### Key Metrics to Track

- Request latency (p50, p95, p99)
- Error rate
- Active sessions
- Token usage
- Tool execution time
- Database connections
- Memory usage
- CPU usage

### Dashboards

Create in Cloud Monitoring:
1. Request volume over time
2. Error rates by endpoint
3. Response latency distribution
4. Resource utilization
5. Cost tracking

## Troubleshooting

### Common Issues

**Backend won't start:**
- Check Secret Manager permissions
- Verify API key is valid
- Review Cloud Run logs

**High latency:**
- Increase CPU/memory
- Enable caching
- Use faster model (gemini-flash)

**Out of memory:**
- Increase memory allocation
- Check for memory leaks
- Reduce concurrent requests

**Cold starts:**
- Set min-instances > 0
- Optimize container size
- Use smaller base image

## Rollback

If deployment fails:

```bash
# List revisions
gcloud run revisions list --service google-agent-backend

# Rollback to previous
gcloud run services update-traffic google-agent-backend \
  --to-revisions=PREVIOUS_REVISION=100
```

## Health Checks

Cloud Run automatically monitors `/health` endpoint.

Custom health check:

```bash
curl https://your-backend-url.run.app/health
```

Expected response:
```json
{"status": "healthy"}
```

## Backup and Recovery

### Database Backups

```bash
# Create backup
gcloud sql backups create \
  --instance=agent-db \
  --description="Manual backup"

# List backups
gcloud sql backups list --instance=agent-db

# Restore from backup
gcloud sql backups restore BACKUP_ID \
  --backup-instance=agent-db \
  --instance=agent-db
```

### Artifact Backups

Use Cloud Storage lifecycle policies to archive old artifacts.

## Support

For deployment issues:
- Check [Cloud Run docs](https://cloud.google.com/run/docs)
- Review [troubleshooting guide](docs/troubleshooting.md)
- Open a GitHub issue
