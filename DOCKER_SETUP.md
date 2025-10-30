# Docker Setup Guide

## Prerequisites
- Docker installed on your system
- Docker Compose (optional, but recommended)

## Quick Start

### 1. Build the Docker Image

```bash
docker build -t suvichaar-api:latest .
```

### 2. Run with Docker

#### Option A: Using Docker Run (with environment variables)

```bash
docker run -d \
  --name suvichaar-api \
  -p 8000:8000 \
  --env-file suvichaar_api/.env \
  suvichaar-api:latest
```

#### Option B: Using Docker Compose (Recommended)

```bash
# Make sure suvichaar_api/.env exists with all required variables
docker-compose up -d
```

### 3. Check if it's running

```bash
# Check logs
docker logs suvichaar-api

# Check health
curl http://localhost:8000/health
```

### 4. Access the API

- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- OpenAPI: http://localhost:8000/openapi.json

## Environment Variables

The application requires a `.env` file in the `suvichaar_api/` directory with all the necessary API keys:

```
AZURE_API_KEY=...
AZURE_ENDPOINT=...
AZURE_DI_ENDPOINT=...
# ... etc (see CREATE_ENV.txt)
```

## Docker Commands

### View logs
```bash
docker logs -f suvichaar-api
```

### Stop container
```bash
docker stop suvichaar-api
```

### Start container
```bash
docker start suvichaar-api
```

### Remove container
```bash
docker rm suvichaar-api
```

### Rebuild after code changes
```bash
docker-compose build --no-cache
docker-compose up -d
```

## Troubleshooting

### Container exits immediately
Check logs: `docker logs suvichaar-api`

### Environment variables not loading
- Ensure `.env` file exists in `suvichaar_api/.env`
- Check file permissions
- Verify `.env` file format (no spaces around `=`)

### Port already in use
Change port mapping in `docker-compose.yml`:
```yaml
ports:
  - "8001:8000"  # Use port 8001 instead
```

### Health check failing
The health check might fail if the app takes longer to start. You can:
1. Wait a bit longer
2. Remove health check from docker-compose.yml
3. Increase `start_period` in healthcheck config

## Production Deployment

For production, consider:
1. Using a reverse proxy (nginx) in front of the API
2. Setting up proper SSL/TLS
3. Using secrets management (Docker secrets, AWS Secrets Manager, etc.)
4. Setting resource limits in docker-compose.yml
5. Using multi-stage builds for smaller images
6. Setting up proper logging and monitoring

