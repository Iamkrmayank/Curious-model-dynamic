# Quick Start Guide

## 1. Setup Environment

Create a `.env` file in the `suvichaar_api/` directory with your credentials:

```bash
# Copy this template and fill in your actual values

# Azure OpenAI (GPT)
AZURE_API_KEY=your_key_here
AZURE_ENDPOINT=https://your-resource.openai.azure.com
AZURE_DEPLOYMENT=gpt-5-chat
AZURE_API_VERSION=2025-01-01-preview

# Azure Document Intelligence (OCR)
AZURE_DI_ENDPOINT=https://your-resource.cognitiveservices.azure.com/
AZURE_DI_KEY=your_key_here

# Azure DALL·E (Images)
DALE_ENDPOINT=https://your-resource.cognitiveservices.azure.com/openai/deployments/dall-e-3/images/generations?api-version=2024-02-01
DAALE_KEY=your_key_here

# AWS S3
AWS_ACCESS_KEY=your_key_here
AWS_SECRET_KEY=your_secret_here
AWS_SESSION_TOKEN=  # Optional
AWS_REGION=ap-south-1
AWS_BUCKET=suvichaarapp
S3_PREFIX=media

# CDN Configuration
CDN_HTML_BASE=https://stories.suvichaar.org/
CDN_PREFIX_MEDIA=https://media.suvichaar.org/
DEFAULT_ERROR_IMAGE=https://media.suvichaar.org/default-error.jpg

# Azure Speech (TTS)
AZURE_SPEECH_KEY=your_key_here
AZURE_SPEECH_REGION=eastus
VOICE_NAME=hi-IN-AaravNeural

# CDN base for audio
CDN_BASE=https://cdn.suvichaar.org/
```

## 2. Install Dependencies

```bash
cd suvichaar_api
pip install -r requirements.txt
```

## 3. Run the Server

```bash
# Development mode (with auto-reload)
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Production mode
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
```

## 4. Test the API

Visit `http://localhost:8000/docs` to see the interactive API documentation.

Or test with curl:

```bash
# Health check
curl http://localhost:8000/health

# Root endpoint
curl http://localhost:8000/
```

## 5. Example: Complete Pipeline

See `README.md` for detailed examples of each endpoint.

## Troubleshooting

1. **Import errors**: Make sure you're running from the `suvichaar_api/` directory or have it in your PYTHONPATH
2. **Environment variables not loading**: Make sure `.env` is in the `suvichaar_api/` directory
3. **Azure/AWS errors**: Check your credentials and endpoints are correct
4. **Port already in use**: Change the port with `--port 8001`

## Next Steps

- Review the API docs at `/docs`
- Try the complete pipeline example in `README.md`
- Integrate with your frontend or automation tool (n8n, etc.)
