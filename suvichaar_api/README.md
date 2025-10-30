# Suvichaar Builder API

FastAPI service for generating educational web stories with GPT, DALL·E, TTS, and template filling.

## Architecture

The API exposes 6 main endpoints that map to each stage of the pipeline:

1. **`/ocr/`** - Extract text from uploaded images/PDFs
2. **`/generate-structure/`** - Generate structured JSON from topic/OCR text
3. **`/generate-images/`** - Generate DALL·E images and upload to S3
4. **`/generate-seo/`** - Generate SEO metadata
5. **`/generate-tts/`** - Generate SSML and synthesize audio
6. **`/fill-template/`** - Fill HTML templates and upload to S3

## Setup

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Configure environment variables

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Required variables:
- Azure OpenAI credentials (GPT)
- Azure Document Intelligence credentials (OCR)
- Azure DALL·E credentials (Images)
- AWS S3 credentials (Storage)
- Azure Speech credentials (TTS)
- CDN base URLs

### 3. Run the server

```bash
uvicorn suvichaar_api.main:app --reload --host 0.0.0.0 --port 8000
```

Or in production:

```bash
uvicorn suvichaar_api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

## API Documentation

Once the server is running, visit:
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

## Usage Examples

### 1. Extract text from files (OCR)

```bash
curl -X POST "http://localhost:8000/ocr/" \
  -F "files=@image1.jpg" \
  -F "files=@document.pdf"
```

### 2. Generate structured JSON

```bash
curl -X POST "http://localhost:8000/generate-structure/" \
  -H "Content-Type: application/json" \
  -d '{
    "topic_text": "Photosynthesis basics for Class 10",
    "subject": "Biology",
    "grade": "9-10",
    "depth_level": 3,
    "language": "auto"
  }'
```

### 3. Generate images

```bash
curl -X POST "http://localhost:8000/generate-images/" \
  -H "Content-Type: application/json" \
  -d '{
    "story_json": { ... },
    "vary_images": true
  }'
```

### 4. Generate SEO metadata

```bash
curl -X POST "http://localhost:8000/generate-seo/" \
  -H "Content-Type: application/json" \
  -d '{
    "story_json": { ... },
    "language": "en"
  }'
```

### 5. Generate TTS/SSML

```bash
curl -X POST "http://localhost:8000/generate-tts/" \
  -H "Content-Type: application/json" \
  -d '{
    "story_json": { ... },
    "synthesize_audio": true,
    "generate_ssml": true
  }'
```

### 6. Fill templates

```bash
curl -X POST "http://localhost:8000/fill-template/" \
  -H "Content-Type: application/json" \
  -d '{
    "story_json": { ... },
    "html_templates": ["<html>...</html>"],
    "inject_publisher": true
  }'
```

## Complete Pipeline Example

```python
import requests

BASE_URL = "http://localhost:8000"

# 1. OCR (if you have files)
ocr_response = requests.post(
    f"{BASE_URL}/ocr/",
    files=[("files", open("notes.pdf", "rb"))]
)
ocr_text = ocr_response.json()["extracted_text"]

# 2. Generate structure
structure_response = requests.post(
    f"{BASE_URL}/generate-structure/",
    json={
        "topic_text": "Your topic here",
        "ocr_text": ocr_text,
        "subject": "Biology",
        "grade": "9-10",
        "depth_level": 3
    }
)
story_json = structure_response.json()["story_json"]

# 3. Generate images
images_response = requests.post(
    f"{BASE_URL}/generate-images/",
    json={"story_json": story_json}
)
story_json = images_response.json()["story_json"]

# 4. Generate SEO
seo_response = requests.post(
    f"{BASE_URL}/generate-seo/",
    json={"story_json": story_json}
)
story_json = seo_response.json()["story_json"]

# 5. Generate TTS
tts_response = requests.post(
    f"{BASE_URL}/generate-tts/",
    json={
        "story_json": story_json,
        "synthesize_audio": True
    }
)
story_json = tts_response.json()["story_json"]

# 6. Fill template
with open("template.html", "r") as f:
    html_template = f.read()

template_response = requests.post(
    f"{BASE_URL}/fill-template/",
    json={
        "story_json": story_json,
        "html_templates": [html_template]
    }
)

filled_html = template_response.json()["filled_htmls"][0]
cdn_url = template_response.json()["cdn_urls"][0]

print(f"Story published at: {cdn_url}")
```

## Directory Structure

```
suvichaar_api/
├── main.py                 # FastAPI app
├── config.py              # Environment config
├── models/
│   ├── request_models.py  # Pydantic request schemas
│   └── response_models.py # Pydantic response schemas
├── services/
│   ├── ocr_service.py     # OCR functionality
│   ├── llm_service.py     # GPT calls
│   ├── image_service.py   # DALL·E image generation
│   ├── seo_service.py    # SEO metadata
│   ├── ssml_tts_service.py # SSML/TTS
│   ├── template_service.py # Template filling
│   ├── s3_service.py      # S3 uploads
│   └── utils.py           # Utilities
├── routers/
│   ├── ocr_router.py
│   ├── structure_router.py
│   ├── image_router.py
│   ├── seo_router.py
│   ├── tts_router.py
│   └── template_router.py
└── requirements.txt
```

## Differences from Streamlit App

1. **Modular endpoints** - Each step is a separate endpoint that can be called independently
2. **Composable** - Chain endpoints together as needed
3. **No UI dependencies** - Pure API, can be called from any client
4. **Easier to test** - Each service can be unit tested
5. **Scalable** - Can run multiple workers, queue heavy operations
6. **Integrable** - Easy to integrate with n8n, batch jobs, cron, etc.

## Notes

- All HTML/JSON uploads go to S3 bucket root (hard-locked)
- Images go to `{S3_PREFIX}/{slug}/slide{i}.jpg`
- Audio goes to `{S3_PREFIX}/audio/{filename}.mp3`
- CDN URLs are automatically generated based on your `CDN_HTML_BASE` and `CDN_PREFIX_MEDIA`
- The API validates template placeholders against recommended keys

## Production Considerations

1. **CORS**: Update `allow_origins` in `main.py` for your frontend domain
2. **Authentication**: Add API key authentication middleware
3. **Rate limiting**: Add rate limiting middleware
4. **Error handling**: Enhance error responses with more context
5. **Logging**: Add structured logging (e.g., with `structlog`)
6. **Monitoring**: Add health checks and metrics endpoints
7. **Background tasks**: Use Celery or similar for heavy operations (image gen, TTS)
8. **Caching**: Cache OCR results, structure generation if needed
