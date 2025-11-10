#!/bin/bash

# Deployment script for Google Cloud Run

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}Google Agent Development Kit - Cloud Run Deployment${NC}"
echo "========================================================"

# Check if gcloud is installed
if ! command -v gcloud &> /dev/null; then
    echo -e "${RED}Error: gcloud CLI is not installed${NC}"
    echo "Install it from: https://cloud.google.com/sdk/docs/install"
    exit 1
fi

# Get project ID
PROJECT_ID=$(gcloud config get-value project)
if [ -z "$PROJECT_ID" ]; then
    echo -e "${RED}Error: No GCP project set${NC}"
    echo "Run: gcloud config set project YOUR_PROJECT_ID"
    exit 1
fi

echo -e "${YELLOW}Using project: $PROJECT_ID${NC}"

# Enable required APIs
echo -e "\n${YELLOW}Enabling required APIs...${NC}"
gcloud services enable \
    cloudbuild.googleapis.com \
    run.googleapis.com \
    containerregistry.googleapis.com \
    aiplatform.googleapis.com

# Build and deploy using Cloud Build
echo -e "\n${YELLOW}Starting Cloud Build...${NC}"
gcloud builds submit --config=cloudbuild.yaml

# Get service URLs
echo -e "\n${GREEN}Deployment complete!${NC}"
echo -e "\n${YELLOW}Service URLs:${NC}"

BACKEND_URL=$(gcloud run services describe google-agent-backend --region=us-central1 --format='value(status.url)')
FRONTEND_URL=$(gcloud run services describe google-agent-frontend --region=us-central1 --format='value(status.url)')

echo -e "Backend:  ${GREEN}$BACKEND_URL${NC}"
echo -e "Frontend: ${GREEN}$FRONTEND_URL${NC}"

echo -e "\n${YELLOW}Next steps:${NC}"
echo "1. Update frontend environment variable NEXT_PUBLIC_API_URL to point to backend URL"
echo "2. Set up secrets for GOOGLE_API_KEY using Secret Manager"
echo "3. Configure custom domain (optional)"
echo "4. Set up monitoring and alerts"

echo -e "\n${GREEN}Deployment successful!${NC}"
