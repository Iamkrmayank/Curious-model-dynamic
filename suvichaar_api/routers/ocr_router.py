"""OCR router."""
from typing import List, Optional

from fastapi import APIRouter, File, HTTPException, UploadFile

from suvichaar_api.models.response_models import OCRResponse
from suvichaar_api.services.ocr_service import ocr_many

router = APIRouter(prefix="/ocr", tags=["ocr"])


@router.post("/", response_model=OCRResponse)
async def ocr_files(
    files: List[UploadFile] = File(...),
    num_slides: Optional[int] = None
):
    """
    Extract text from uploaded images/PDFs using Azure Document Intelligence.
    
    Accepts multiple files (images: jpg, jpeg, png, webp, tiff, or PDF).
    Returns extracted text with [[PAGE ...]] and [[FILE ...]] markers.
    
    Note: num_slides is accepted here for consistency but not used in OCR.
    It should be passed to /generate-from-input/ when generating structure.
    """
    if not files:
        raise HTTPException(status_code=400, detail="No files provided")
    
    file_contents = []
    for f in files:
        try:
            content = await f.read()
            if not content or len(content) == 0:
                raise HTTPException(status_code=400, detail=f"File {f.filename} is empty")
            file_contents.append((f.filename or f"file_{len(file_contents)}", content))
        except Exception as e:
            if isinstance(e, HTTPException):
                raise e
            raise HTTPException(status_code=400, detail=f"Error reading file {f.filename}: {e}")
    
    try:
        extracted_text, errors = ocr_many(file_contents)
        
        if not extracted_text and errors:
            # All files failed
            error_detail = "; ".join(errors)
            raise HTTPException(status_code=500, detail=f"OCR failed for all files: {error_detail}")
        
        message = f"Successfully processed {len(files)} file(s)"
        warnings_list = None
        if errors:
            message += f". Warnings: {len(errors)} file(s) had issues"
            warnings_list = errors
        
        return OCRResponse(
            success=True,
            extracted_text=extracted_text or "",
            file_count=len(files),
            message=message,
            warnings=warnings_list
        )
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR processing failed: {e}")
