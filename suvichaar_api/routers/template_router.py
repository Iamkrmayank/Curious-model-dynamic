"""Template filling router."""
import asyncio
import re
from datetime import datetime
from typing import List

import requests
from fastapi import APIRouter, HTTPException

from suvichaar_api.config import AWS_BUCKET, CDN_HTML_BASE
from suvichaar_api.models.request_models import FillTemplateRequest
from suvichaar_api.models.response_models import FillTemplateResponse
from suvichaar_api.services.s3_service import s3_put_text_file
from suvichaar_api.services.template_service import (
    detect_num_slides_from_data,
    fill_template_strict,
    insert_dynamic_slides,
    inject_publisher_meta,
)
from suvichaar_api.services.utils import slugify_filename

router = APIRouter(prefix="/fill-template", tags=["template"])


def _s3_key(name: str) -> str:
    """Return S3 key for HTML uploads (bucket root)."""
    return name


def _cdn_url(name: str) -> str:
    """Return CDN URL for uploaded file."""
    return f"{CDN_HTML_BASE.rstrip('/')}/{name}"


def _fetch_html_sync(url: str) -> str:
    """Synchronous helper to fetch HTML content from a URL."""
    response = requests.get(url, timeout=30)
    response.raise_for_status()
    # Try to decode as UTF-8, fallback to latin-1 if needed
    try:
        return response.content.decode("utf-8")
    except UnicodeDecodeError:
        return response.content.decode("latin-1")


async def fetch_html_from_url(url: str) -> str:
    """Fetch HTML content from a URL (async wrapper)."""
    try:
        return await asyncio.to_thread(_fetch_html_sync, url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch HTML from URL {url}: {e}")


@router.post("/", response_model=FillTemplateResponse)
async def fill_template(request: FillTemplateRequest):
    """
    Fill HTML templates with story JSON data and optionally upload to S3.
    
    Accepts either:
    - html_templates: List of HTML strings with {{placeholders}}
    - html_template_urls: List of URLs to HTML template files
    
    Returns filled HTML strings, filenames, CDN URLs, and S3 verification results.
    """
    try:
        import json
        
        # Clean the story_json by re-serializing to fix malformed escapes
        try:
            # Re-serialize JSON to fix any escape sequence issues
            cleaned_json_str = json.dumps(request.story_json, ensure_ascii=False)
            cleaned_story_json = json.loads(cleaned_json_str)
        except Exception as e:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid JSON in story_json. Fix malformed escape sequences. Error: {str(e)}"
            )
        
        # Replace request.story_json with cleaned version
        request.story_json = cleaned_story_json
        
        # Validate that exactly one method is provided
        if not request.html_templates and not request.html_template_urls:
            raise HTTPException(status_code=400, detail="Must provide either html_templates or html_template_urls")
        if request.html_templates and request.html_template_urls:
            raise HTTPException(status_code=400, detail="Provide either html_templates OR html_template_urls, not both")

        # Fetch templates from URLs if needed
        if request.html_template_urls:
            html_templates_content = []
            for url in request.html_template_urls:
                html_content = await fetch_html_from_url(url)
                html_templates_content.append(html_content)
        else:
            html_templates_content = request.html_templates

        # Merge time fields if requested
        merged = dict(request.story_json)
        if request.add_time_fields:
            iso_now = datetime.utcnow().isoformat(timespec="seconds") + "Z"
            merged["publishedtime"] = iso_now
            merged["modifiedtime"] = iso_now

        # Detect number of slides before processing
        num_slides = detect_num_slides_from_data(merged)
        
        # Ensure defaults and map audio_url to audio1 for template compatibility
        # Templates use s0audio1, s1audio1, etc. but API returns s0audio_url, s1audio_url, etc.
        # Also handle common typo: s0audiol -> s0audio1
        for i in range(0, num_slides + 1):
            merged.setdefault(f"s{i}audio_url", "")
            merged.setdefault(f"s{i}ssml", "")
            
            # CRITICAL: Map audio_url to audio1 (templates use {{s0audio1}}, {{s1audio1}}, etc.)
            # Check ALL possible key variations to find the audio URL
            audio1_value = None
            
            # Check all possible keys in priority order
            keys_to_check = [
                f"s{i}audio1",      # Correct format (highest priority)
                f"s{i}audio_url",   # Standard API format
                f"s{i}audiol",       # Common typo: lowercase 'l' instead of '1'
            ]
            
            for key in keys_to_check:
                if key in merged:
                    val = merged.get(key)
                    # Convert to string and strip - check if it's not empty
                    if val is not None:
                        val_str = str(val).strip()
                        if val_str:  # Only use if non-empty
                            audio1_value = val_str
                            break  # Use first non-empty value found
            
            # ALWAYS set audio1 (even if empty) so placeholder replacement works
            merged[f"s{i}audio1"] = audio1_value if audio1_value else ""
            
            # Also ensure audio_url exists (for backward compatibility)
            if not merged.get(f"s{i}audio_url") and merged.get(f"s{i}audio1"):
                merged[f"s{i}audio_url"] = merged[f"s{i}audio1"]

        base_name = slugify_filename(merged.get("storytitle", "webstory"))
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")

        filled_htmls = []
        filenames = []
        cdn_urls = []
        verifications = []

        canonical_base = request.canonical_base or CDN_HTML_BASE.rstrip("/")
        
        # Detect number of slides from the story_json
        num_slides = detect_num_slides_from_data(merged)

        for idx, html_template in enumerate(html_templates_content, start=1):
            # Insert dynamic slides into template if markers are present
            html_template = insert_dynamic_slides(html_template, num_slides)
            
            # Detect placeholders
            _, placeholders = fill_template_strict(html_template, {})
            missing_in_data = sorted([p for p in placeholders if p not in merged])

            # Fill template - convert all values to strings, handle None
            clean_data = {}
            for k, v in merged.items():
                if v is None:
                    clean_data[k] = ""
                else:
                    clean_data[k] = str(v)
            
            # Debug: Print audio1 values to help troubleshoot
            import logging
            logger = logging.getLogger(__name__)
            for i in range(0, num_slides + 1):
                audio_key = f"s{i}audio1"
                if audio_key in clean_data:
                    logger.info(f"DEBUG Template Fill - {audio_key}: '{clean_data[audio_key][:60]}...' (len={len(clean_data[audio_key])})")
            
            filled, filled_placeholders = fill_template_strict(html_template, clean_data)
            
            # Debug: Check if any placeholders remain unfilled
            remaining_placeholders = set(re.findall(r"\{\{\s*([a-zA-Z0-9_\-]+)(?:\|\s*safe)?\s*\}\}", filled))

            template_count = len(html_templates_content)
            if request.inject_publisher:
                out_filename = f"{base_name}_{ts}.html" if template_count == 1 else f"{base_name}_{ts}_{idx}.html"
                canonical_url = f"{canonical_base.rstrip('/')}/{out_filename}"
                filled = inject_publisher_meta(
                    filled,
                    site_name=request.site_name or "Web Story",
                    canonical_url=canonical_url,
                    publisher_name=request.publisher_name or request.site_name,
                    publisher_logo=request.publisher_logo or "",
                    author_name=request.author_name or "",
                )
            else:
                out_filename = f"{base_name}_{ts}.html" if template_count == 1 else f"{base_name}_{ts}_{idx}.html"

            filled_htmls.append(filled)
            filenames.append(out_filename)

            # Upload to S3
            html_key = _s3_key(out_filename)
            res_html = s3_put_text_file(
                bucket=AWS_BUCKET,
                key=html_key,
                body=filled.encode("utf-8"),
                content_type="text/html; charset=utf-8"
            )
            if res_html["ok"]:
                html_cdn_url = _cdn_url(out_filename)
                cdn_urls.append(html_cdn_url)
            verifications.append({"file": out_filename, **res_html})

        # Collect debug info
        all_placeholders = set()
        all_unfilled = set()
        for idx in range(len(html_templates_content)):
            _, ph = fill_template_strict(html_templates_content[idx], {})
            all_placeholders.update(ph)
            # Check what's still in filled
            remaining = set(re.findall(r"\{\{\s*([a-zA-Z0-9_\-]+)(?:\|\s*safe)?\s*\}\}", filled_htmls[idx]))
            all_unfilled.update(remaining)
        
        debug_info = {
            "total_placeholders_detected": len(all_placeholders),
            "placeholders_found": sorted(list(all_placeholders)),
            "placeholders_unfilled": sorted(list(all_unfilled)),
            "data_keys_provided": sorted(list(merged.keys()))[:20]  # First 20 keys
        }
        
        return FillTemplateResponse(
            success=True,
            filled_htmls=filled_htmls,
            filenames=filenames,
            cdn_urls=cdn_urls,
            s3_verification=verifications,
            message=f"Successfully filled {len(filled_htmls)} template(s)",
            placeholders_found=sorted(list(all_placeholders)),
            placeholders_unfilled=sorted(list(all_unfilled)),
            debug_info=debug_info
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Template filling failed: {e}")