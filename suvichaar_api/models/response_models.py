"""Pydantic models for API responses."""
from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class GenerateStructureResponse(BaseModel):
    """Response from /generate-structure endpoint."""
    success: bool
    story_json: dict = Field(..., description="Structured JSON with title, paragraphs, alt prompts, extras")
    detected_language: Optional[str] = Field(None, description="Auto-detected language code")
    message: Optional[str] = None


class GenerateImagesResponse(BaseModel):
    """Response from /generate-images endpoint."""
    success: bool
    story_json: dict = Field(..., description="Story JSON with image URLs added")
    message: Optional[str] = None


class GenerateSEOResponse(BaseModel):
    """Response from /generate-seo endpoint."""
    success: bool
    metadescription: str
    metakeywords: str
    story_json: dict = Field(..., description="Story JSON with SEO metadata added")
    message: Optional[str] = None


class GenerateTTSResponse(BaseModel):
    """Response from /generate-tts endpoint."""
    success: bool
    story_json: dict = Field(..., description="Story JSON with SSML and audio URLs added")
    audio_created: Dict[str, str] = Field(default_factory=dict, description="Map of ssml_key -> audio_url")
    message: Optional[str] = None


class FillTemplateResponse(BaseModel):
    """Response from /fill-template endpoint."""
    success: bool
    filled_htmls: List[str] = Field(..., description="List of filled HTML strings")
    filenames: List[str] = Field(..., description="Generated filenames for each HTML")
    cdn_urls: List[str] = Field(..., description="CDN URLs after S3 upload")
    s3_verification: List[Dict] = Field(default_factory=list, description="S3 upload verification results")
    message: Optional[str] = None
    placeholders_found: Optional[List[str]] = Field(None, description="Placeholders detected in templates")
    placeholders_unfilled: Optional[List[str]] = Field(None, description="Placeholders that weren't replaced")
    debug_info: Optional[Dict] = Field(None, description="Debug information about template processing")


class OCRResponse(BaseModel):
    """Response from /ocr endpoint."""
    success: bool
    extracted_text: str = Field(..., description="Extracted text with [[PAGE ...]] markers")
    file_count: int = Field(..., description="Number of files processed")
    message: Optional[str] = None
    warnings: Optional[List[str]] = Field(None, description="Any warnings or errors during processing")


class ErrorResponse(BaseModel):
    """Standard error response."""
    success: bool = False
    error: str = Field(..., description="Error message")
    detail: Optional[str] = None
