"""Pydantic models for API requests."""
from typing import List, Optional

from pydantic import BaseModel, Field


class GenerateStructureRequest(BaseModel):
    """Request for /generate-structure endpoint."""
    topic_text: Optional[str] = Field(None, description="Topic text or pasted notes")
    ocr_text: Optional[str] = Field(None, description="Extracted OCR text from files")
    language: Optional[str] = Field("auto", description="Target language: 'auto', 'en', 'hi', etc.")
    
    # Content Quality & Subject Depth
    subject: Optional[str] = Field("General", description="Subject")
    grade: Optional[str] = Field("Generic", description="Grade/Level")
    subtopic: Optional[str] = Field(None, description="Subtopic")
    depth_level: Optional[int] = Field(3, ge=1, le=5, description="Depth level 1-5")
    difficulty: Optional[str] = Field("Medium", description="Target difficulty")
    bloom: Optional[str] = Field("Understand", description="Bloom emphasis")
    tone: Optional[str] = Field("Conversational", description="Tone")
    
    # Curiosity Model
    curiosity_on: Optional[bool] = Field(False, description="Enable Curiosity Mode")
    curiosity_level: Optional[int] = Field(3, ge=1, le=5, description="Curiosity level 1-5")
    max_chars_per_slide: Optional[int] = Field(400, description="Max characters per slide")
    add_extras: Optional[bool] = Field(True, description="Include Extras (glossary, FAQs, examples)")
    curiosity_questions: Optional[str] = Field(None, description="Specific questions or angles")
    
    # Learning goals
    learning_objectives: Optional[str] = Field(None, description="Learning objectives")
    constraints: Optional[str] = Field(None, description="Constraints")
    
    # Variation
    vary_images: Optional[bool] = Field(True, description="Always vary images")
    
    # Dynamic slides
    num_slides: Optional[int] = Field(6, ge=1, le=20, description="Number of slides to generate (1-20)")


class GenerateImagesRequest(BaseModel):
    """Request for /generate-images endpoint."""
    story_json: dict = Field(..., description="Structured JSON from /generate-structure")
    vary_images: Optional[bool] = Field(True, description="Always vary images")


class GenerateSEORequest(BaseModel):
    """Request for /generate-seo endpoint."""
    story_json: dict = Field(..., description="Story JSON with title and slides")
    language: Optional[str] = Field("auto", description="Language code for SEO metadata")


class GenerateTTSRequest(BaseModel):
    """Request for /generate-tts endpoint."""
    story_json: dict = Field(..., description="Story JSON")
    voice_override: Optional[str] = Field(None, description="Preferred Azure voice")
    ssml_rate: Optional[int] = Field(100, ge=60, le=140, description="SSML rate (%)")
    ssml_pitch: Optional[int] = Field(0, ge=-6, le=6, description="SSML pitch (semitones)")
    ssml_break: Optional[int] = Field(150, ge=0, le=600, description="Trailing pause (ms)")
    style: Optional[str] = Field("general", description="Speaking style")
    style_degree: Optional[float] = Field(1.2, ge=0.8, le=2.0, description="Style strength")
    sentence_pause_ms: Optional[int] = Field(140, ge=60, le=400, description="Pause between sentences (ms)")
    comma_pause_ms: Optional[int] = Field(90, ge=30, le=250, description="Pause after commas (ms)")
    generate_ssml: Optional[bool] = Field(True, description="Generate SSML")
    synthesize_audio: Optional[bool] = Field(True, description="Synthesize and upload audio")


class FillTemplateRequest(BaseModel):
    """Request for /fill-template endpoint."""
    story_json: dict = Field(..., description="Final merged story JSON")
    html_templates: Optional[List[str]] = Field(None, description="HTML template strings with {{placeholders}} (use this OR html_template_urls)")
    html_template_urls: Optional[List[str]] = Field(None, description="URLs to HTML template files (use this OR html_templates)")
    inject_publisher: Optional[bool] = Field(True, description="Inject Publisher metadata")
    site_name: Optional[str] = Field("Suvichaar Stories", description="Site/Brand name")
    canonical_base: Optional[str] = Field(None, description="Canonical base URL (no trailing slash)")
    publisher_name: Optional[str] = Field("Suvichaar", description="Publisher name")
    publisher_logo: Optional[str] = Field("", description="Publisher logo URL")
    author_name: Optional[str] = Field("Suvichaar Team", description="Author name")
    add_time_fields: Optional[bool] = Field(True, description="Add publishedtime and modifiedtime")


class OCRRequest(BaseModel):
    """Request for /ocr endpoint (files handled separately via FormData)."""
    pass
