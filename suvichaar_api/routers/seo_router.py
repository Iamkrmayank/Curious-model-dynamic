"""SEO metadata generation router."""
from fastapi import APIRouter, HTTPException

from suvichaar_api.config import (
    AZURE_API_KEY,
    AZURE_API_VERSION,
    AZURE_DEPLOYMENT,
    AZURE_ENDPOINT,
)
from suvichaar_api.models.request_models import GenerateSEORequest
from suvichaar_api.models.response_models import GenerateSEOResponse
from suvichaar_api.services.seo_service import generate_seo_metadata

router = APIRouter(prefix="/generate-seo", tags=["seo"])


@router.post("/", response_model=GenerateSEOResponse)
async def generate_seo(request: GenerateSEORequest):
    """
    Generate SEO metadata (metadescription, metakeywords) for a story.
    
    Returns the story JSON with SEO fields added.
    """
    try:
        chat_headers = {"Content-Type": "application/json", "api-key": AZURE_API_KEY}
        chat_url = f"{AZURE_ENDPOINT.rstrip('/')}/openai/deployments/{AZURE_DEPLOYMENT}/chat/completions?api-version={AZURE_API_VERSION}"
        
        lang_code = request.language if request.language != "auto" else request.story_json.get("language", "en")
        meta_desc, meta_keywords = generate_seo_metadata(
            chat_url,
            chat_headers,
            request.story_json,
            lang_code
        )
        
        # Add glossary term to meta_desc if available
        if isinstance(request.story_json.get("glossary"), list) and request.story_json["glossary"]:
            g0 = request.story_json["glossary"][0]
            if isinstance(g0, dict) and g0.get("term") and g0.get("meaning"):
                meta_desc = f"{meta_desc} – Key term: {g0['term']}: {g0['meaning']}"
        
        result_json = dict(request.story_json)
        result_json["metadescription"] = meta_desc
        result_json["metakeywords"] = meta_keywords
        
        return GenerateSEOResponse(
            success=True,
            metadescription=meta_desc,
            metakeywords=meta_keywords,
            story_json=result_json,
            message="SEO metadata generated successfully"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"SEO generation failed: {e}")
