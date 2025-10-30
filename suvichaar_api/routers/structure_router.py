"""Structure generation router."""
from fastapi import APIRouter, HTTPException

from suvichaar_api.config import (
    AZURE_API_KEY,
    AZURE_API_VERSION,
    AZURE_DEPLOYMENT,
    AZURE_ENDPOINT,
)
from suvichaar_api.models.request_models import GenerateStructureRequest
from suvichaar_api.models.response_models import GenerateStructureResponse
from suvichaar_api.services.llm_service import call_azure_chat, repair_json_with_model
from suvichaar_api.services.utils import detect_hi_or_en, robust_parse_model_json

router = APIRouter(prefix="/generate-structure", tags=["structure"])


def _variation_token(k=8) -> str:
    import random
    import string
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=k))


def _variation_style() -> str:
    import random
    return random.choice([
        "exam-focused neutral tone",
        "student-friendly playful tone",
        "teacher's concise quiz tone",
        "competitive test-prep tone",
        "flashcard-style phrasing",
        "minimalist geometric look",
        "soft gradients and bokeh"
    ])


@router.post("/", response_model=GenerateStructureResponse)
async def generate_structure(request: GenerateStructureRequest):
    """
    Generate structured JSON from topic text and/or OCR text.
    
    Returns a structured JSON with:
    - storytitle
    - s1paragraph1..s6paragraph1 (slide texts)
    - s1alt1..s6alt1 (image prompts)
    - Optional extras: glossary, faqs, examples (if curiosity mode enabled)
    """
    # Build source text
    source_chunks = []
    raw_text = request.topic_text or ""
    
    if request.topic_text:
        source_chunks.append(f"[[TOPIC INPUT]]\n{request.topic_text.strip()}")
        if request.learning_objectives:
            source_chunks.append(f"[[LEARNING OBJECTIVES]]\n{request.learning_objectives.strip()}")
        if request.constraints:
            source_chunks.append(f"[[CONSTRAINTS]]\n{request.constraints.strip()}")
    
    if request.ocr_text:
        source_chunks.append(request.ocr_text)
    
    raw_text = "\n\n".join(source_chunks).strip()
    if not raw_text:
        raise HTTPException(status_code=400, detail="No usable input. Provide topic_text and/or ocr_text.")
    
    # Get number of slides (default to 6 if not provided)
    num_slides = request.num_slides or 6
    if num_slides < 1:
        num_slides = 6
    if num_slides > 20:
        num_slides = 20
    
    # Language detection
    if request.language == "English (en)" or request.language == "en":
        target_lang = "en"
    elif request.language == "Hindi (hi)" or request.language == "hi":
        target_lang = "hi"
    elif request.language == "auto":
        target_lang = detect_hi_or_en(raw_text)
    else:
        target_lang = request.language or detect_hi_or_en(raw_text)
    
    # Build quality addendum
    quality_addendum = f"""
Teaching context & quality controls:
- Subject: {request.subject}; Grade: {request.grade}; Subtopic: {request.subtopic or "N/A"}; Depth: {request.depth_level}/5
- Target difficulty: {request.difficulty}; Bloom emphasis: {request.bloom}; Tone: {request.tone}
- Curiosity mode: {"ON" if request.curiosity_on else "OFF"} (level={request.curiosity_level}/5)
- Specific questions/angles: {request.curiosity_questions or "N/A"}

Requirements:
- Ensure factual correctness and a single coherent storyline across slides.
- Adjust conceptual detail to depth {request.depth_level}/5 and difficulty '{request.difficulty}'.
- Keep each slide ≤ {request.max_chars_per_slide} characters, concise and unambiguous.
- If Curiosity mode is ON:
  * Increase conceptual density proportionally to level ({request.curiosity_level}/5).
  * Prefer short, information-rich sentences.
  * Add micro-examples or analogies inline when useful.
  * If Extras are requested, also produce compact 'glossary', 'faqs', and 'examples' fields.
""".strip()

    # Build slide fields list for the prompt
    slide_fields_list = []
    for i in range(1, num_slides + 1):
        slide_fields_list.append(f'  "s{i}paragraph1": "...",')
        slide_fields_list.append(f'  "s{i}alt1": "..."')
        if i < num_slides:
            slide_fields_list[-1] += ","
    slide_fields_str = "\n".join(slide_fields_list)
    
    system_prompt = f"""
You are a multilingual teaching assistant.

INPUT:
- You will receive either a topic and optional notes, and/or raw OCR text from files.

MANDATORY:
- Target language = "{target_lang}".
- Produce ALL text fields strictly in the Target language.

Your job:
1) Extract a short and catchy title → storytitle.
2) Summarise the content into {num_slides} slides (s1paragraph1..s{num_slides}paragraph1), each within the specified character limit.
3) For each paragraph (including slide 1), write a DALL·E prompt (s1alt1..s{num_slides}alt1) for a 1024x1024 flat vector illustration: bright colors, clean lines, no text/captions/logos.

Curiosity Mode behavior:
- When OFF: keep explanations compact and minimal while correct.
- When ON (level 1-5): increase conceptual depth proportionally.

SAFETY & POSITIVITY RULES:
- If input includes unsafe themes, reinterpret to safe, inclusive, family-friendly content; no slogans/flags/logos; no real-person likeness; no text in images.

Respond strictly in this JSON format (keys in English; values in Target language). Generate exactly {num_slides} slides. Omit extras keys if not requested:

{{
  "language": "{target_lang}",
  "storytitle": "...",
{slide_fields_str},
  "glossary": [ {{ "term": "...", "meaning": "..." }} ],
  "faqs":     [ {{ "q": "...", "a": "..." }} ],
  "examples": [ {{ "text": "..." }} ]
}}
""".strip()

    extras_flag = "INCLUDE" if (request.curiosity_on and request.add_extras) else "OMIT"
    system_prompt += f"""

Caller directives:
- Character limit per slide: {request.max_chars_per_slide}.
- Curiosity Mode: {"ON" if request.curiosity_on else "OFF"} (level={request.curiosity_level}).
- Extras (glossary/faqs/examples): {extras_flag}.
"""

    if request.vary_images:
        system_prompt += f"\n\nVariation hint: style='{_variation_style()}', code='{_variation_token()}'"

    messages = [
        {"role": "system", "content": system_prompt + "\n\n" + quality_addendum},
        {"role": "user", "content": f"SOURCE INPUT (topic/notes and/or OCR):\n{raw_text}\n\nReturn only the JSON object described above."}
    ]

    ok, content = call_azure_chat(
        messages,
        temperature=(0.3 if request.vary_images else 0.0),
        max_tokens=2200,
        force_json=True
    )
    if not ok:
        raise HTTPException(status_code=500, detail=f"Azure Chat failed: {content}")

    raw_model_reply = content
    result = robust_parse_model_json(content)
    fixed_result = None

    if not isinstance(result, dict):
        chat_headers = {"Content-Type": "application/json", "api-key": AZURE_API_KEY}
        chat_url = f"{AZURE_ENDPOINT.rstrip('/')}/openai/deployments/{AZURE_DEPLOYMENT}/chat/completions?api-version={AZURE_API_VERSION}"
        fixed = repair_json_with_model(content, chat_url, chat_headers)
        if isinstance(fixed, dict):
            fixed_result = fixed
            result = fixed

    if not isinstance(result, dict):
        raise HTTPException(status_code=500, detail=f"Model did not return valid JSON. Raw reply (truncated):\n{content[:800]}")

    # REQUIRED schema + backfills (dynamic based on num_slides)
    REQUIRED_PARAS = [f"s{i}paragraph1" for i in range(1, num_slides + 1)]
    REQUIRED_ALTS = [f"s{i}alt1" for i in range(1, num_slides + 1)]
    REQUIRED_CORE = ["storytitle", "language"]
    REQUIRED_ALL = REQUIRED_CORE + REQUIRED_PARAS + REQUIRED_ALTS

    for k in REQUIRED_ALL:
        result.setdefault(k, "")

    if not result["s1paragraph1"].strip():
        fallback_s1 = (result.get("storytitle") or "").strip() or (raw_text or "")[:180].strip()
        result["s1paragraph1"] = fallback_s1 or "Introduction"

    if not result["storytitle"].strip():
        tt = result["s1paragraph1"][:60].strip(" .,-")
        result["storytitle"] = tt or "Web Story"

    GENERIC_ALT = (
        "Flat vector illustration of the slide's idea; clean geometric shapes, "
        "smooth gradients, harmonious palette; inclusive, family-friendly; "
        "no text/logos/watermarks; no real-person likeness."
    )
    for i in range(1, num_slides + 1):
        if not result[f"s{i}alt1"].strip():
            seed = (result[f"s{i}paragraph1"] or result["storytitle"]).strip()
            result[f"s{i}alt1"] = f"{seed} — {GENERIC_ALT}"

    # Cover alt for s0image1 (not in schema): derive from title
    if not result.get("s0alt1", "").strip():
        title = (result.get("storytitle") or "Inspiring Learning").strip()
        result["s0alt1"] = f'Cover for the story titled "{title}" — {GENERIC_ALT}'

    # Enforce language + keep source
    result["language"] = target_lang
    result["ocr_text"] = raw_text

    return GenerateStructureResponse(
        success=True,
        story_json=result,
        detected_language=target_lang,
        message="Structured JSON created from input."
    )
