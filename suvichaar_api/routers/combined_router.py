"""Combined router for topic + file upload in one request."""
from typing import List, Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from suvichaar_api.models.request_models import GenerateStructureRequest
from suvichaar_api.models.response_models import GenerateStructureResponse
from suvichaar_api.routers.structure_router import generate_structure as _generate_structure_internal
from suvichaar_api.services.ocr_service import ocr_many

router = APIRouter(prefix="/generate-from-input", tags=["combined"])


@router.post("/", response_model=GenerateStructureResponse)
async def generate_from_input(
    topic_text: Optional[str] = Form(None, description="Topic text (optional if files provided)"),
    files: Optional[List[UploadFile]] = File(None, description="Files to OCR (optional if topic_text provided)"),
    # All the same parameters as GenerateStructureRequest
    language: Optional[str] = Form("auto", description="Target language"),
    subject: Optional[str] = Form("General", description="Subject"),
    grade: Optional[str] = Form("Generic", description="Grade/Level"),
    subtopic: Optional[str] = Form(None, description="Subtopic"),
    depth_level: Optional[int] = Form(3, description="Depth level 1-5"),
    difficulty: Optional[str] = Form("Medium", description="Target difficulty"),
    bloom: Optional[str] = Form("Understand", description="Bloom emphasis"),
    tone: Optional[str] = Form("Conversational", description="Tone"),
    curiosity_on: Optional[bool] = Form(False, description="Enable Curiosity Mode"),
    curiosity_level: Optional[int] = Form(3, description="Curiosity level 1-5"),
    max_chars_per_slide: Optional[int] = Form(400, description="Max characters per slide"),
    add_extras: Optional[bool] = Form(True, description="Include Extras"),
    curiosity_questions: Optional[str] = Form(None, description="Specific questions"),
    learning_objectives: Optional[str] = Form(None, description="Learning objectives"),
    constraints: Optional[str] = Form(None, description="Constraints"),
    vary_images: Optional[bool] = Form(True, description="Always vary images"),
    num_slides: Optional[int] = Form(6, ge=1, le=20, description="Number of slides to generate (1-20)"),
):
    """
    Combined endpoint: Accept topic text AND/OR file uploads in one request.
    
    This endpoint:
    1. Extracts text from uploaded files (if any) using OCR
    2. Combines it with topic_text (if provided)
    3. Generates structured JSON story
    
    At least one of topic_text or files must be provided.
    """
    # Step 1: Process files if provided
    ocr_text = None
    if files and len(files) > 0:
        file_contents = []
        for f in files:
            try:
                content = await f.read()
                if not content or len(content) == 0:
                    continue
                file_contents.append((f.filename or f"file_{len(file_contents)}", content))
            except Exception as e:
                raise HTTPException(status_code=400, detail=f"Error reading file {f.filename}: {e}")
        
        if file_contents:
            extracted_text, errors = ocr_many(file_contents)
            if extracted_text:
                ocr_text = extracted_text
            elif errors:
                # If all files failed but we have topic_text, continue with warning
                if not topic_text:
                    error_detail = "; ".join(errors)
                    raise HTTPException(
                        status_code=500,
                        detail=f"OCR failed for all files and no topic_text provided: {error_detail}"
                    )
    
    # Step 2: Validate we have some input
    if not topic_text and not ocr_text:
        raise HTTPException(
            status_code=400,
            detail="Must provide at least one of: topic_text or files"
        )
    
    # Step 3: Build the structure request
    request = GenerateStructureRequest(
        topic_text=topic_text or "",
        ocr_text=ocr_text,
        language=language,
        subject=subject,
        grade=grade,
        subtopic=subtopic,
        depth_level=depth_level,
        difficulty=difficulty,
        bloom=bloom,
        tone=tone,
        curiosity_on=curiosity_on,
        curiosity_level=curiosity_level,
        max_chars_per_slide=max_chars_per_slide,
        add_extras=add_extras,
        curiosity_questions=curiosity_questions,
        learning_objectives=learning_objectives,
        constraints=constraints,
        vary_images=vary_images,
        num_slides=num_slides,
    )
    
    # Step 4: Generate structure (reuse the internal function)
    return await _generate_structure_internal(request)
