#!/bin/bash
set -e

gcloud services enable run.googleapis.com cloudbuild.googleapis.com artifactregistry.googleapis.com aiplatform.googleapis.com bigquery.googleapis.com

gcloud artifacts repositories create retail-ai \
  --repository-format=docker \
  --location=us-central1 || true

gcloud builds submit --config deployment/cloudbuild.yaml
