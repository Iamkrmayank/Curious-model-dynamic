"""Configuration management from environment variables."""
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv

# Load .env file from suvichaar_api directory or parent directory
env_path = Path(__file__).parent / ".env"
if not env_path.exists():
    env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path)


def get_env(key: str, default: Optional[str] = None) -> Optional[str]:
    """Get environment variable with optional default."""
    return os.getenv(key, default)


# Azure OpenAI (GPT)
AZURE_API_KEY = get_env("AZURE_API_KEY")
AZURE_ENDPOINT = get_env("AZURE_ENDPOINT")
AZURE_DEPLOYMENT = get_env("AZURE_DEPLOYMENT", "gpt-4o")
AZURE_API_VERSION = get_env("AZURE_API_VERSION", "2024-08-01-preview")

# Azure Document Intelligence (OCR)
AZURE_DI_ENDPOINT = get_env("AZURE_DI_ENDPOINT")
AZURE_DI_KEY = get_env("AZURE_DI_KEY")

# Azure DALL·E (Images)
DALE_ENDPOINT = get_env("DALE_ENDPOINT")
DAALE_KEY = get_env("DAALE_KEY")

# AWS S3
AWS_ACCESS_KEY = get_env("AWS_ACCESS_KEY")
AWS_SECRET_KEY = get_env("AWS_SECRET_KEY")
AWS_SESSION_TOKEN = get_env("AWS_SESSION_TOKEN")
AWS_REGION = get_env("AWS_REGION", "ap-south-1")
AWS_BUCKET = get_env("AWS_BUCKET", "suvichaarapp")
S3_PREFIX = get_env("S3_PREFIX", "media")

# HTML/JSON Upload (hard-locked to bucket root)
HTML_S3_PREFIX = get_env("HTML_S3_PREFIX", "")
CDN_HTML_BASE = get_env("CDN_HTML_BASE", "https://cdn.suvichaar.org/")

# CDN Configuration
CDN_PREFIX_MEDIA = get_env("CDN_PREFIX_MEDIA", "https://media.suvichaar.org/")
DEFAULT_ERROR_IMAGE = get_env("DEFAULT_ERROR_IMAGE", "https://media.suvichaar.org/default-error.jpg")

# Azure Speech (TTS)
AZURE_SPEECH_KEY = get_env("AZURE_SPEECH_KEY")
AZURE_SPEECH_REGION = get_env("AZURE_SPEECH_REGION", "eastus")
VOICE_NAME_DEFAULT = get_env("VOICE_NAME", "hi-IN-AaravNeural")

# CDN base for audio
CDN_BASE = get_env("CDN_BASE", "https://cdn.suvichaar.org/")

# Application settings
LOG_LEVEL = get_env("LOG_LEVEL", "INFO")
MAX_UPLOAD_SIZE = int(get_env("MAX_UPLOAD_SIZE", "52428800"))  # 50MB default
REQUEST_TIMEOUT = int(get_env("REQUEST_TIMEOUT", "600"))  # 10 minutes default
