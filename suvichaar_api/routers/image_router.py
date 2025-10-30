"""Image generation router."""
from fastapi import APIRouter, HTTPException

from suvichaar_api.models.request_models import GenerateImagesRequest
from suvichaar_api.models.response_models import GenerateImagesResponse
from suvichaar_api.services.image_service import generate_and_upload_images

router = APIRouter(prefix="/generate-images", tags=["images"])


@router.post("/", response_model=GenerateImagesResponse)
async def generate_images(request: GenerateImagesRequest):
    """
    Generate DALL·E images from structured JSON and upload to S3.
    
    Returns the same JSON but with image URLs added:
    - s0image1..s6image1 (CDN URLs for resized images)
    - portraitcoverurl, potraitcoverurl, potraightcoverurl
    """
    try:
        result_json = generate_and_upload_images(
            request.story_json,
            vary_images=request.vary_images
        )
        return GenerateImagesResponse(
            success=True,
            story_json=result_json,
            message="Images generated and uploaded successfully"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Image generation failed: {e}")
