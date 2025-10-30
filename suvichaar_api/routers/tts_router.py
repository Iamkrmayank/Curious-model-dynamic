"""TTS and SSML generation router."""
from fastapi import APIRouter, HTTPException

from suvichaar_api.config import VOICE_NAME_DEFAULT
from suvichaar_api.models.request_models import GenerateTTSRequest
from suvichaar_api.models.response_models import GenerateTTSResponse
from suvichaar_api.services.ssml_tts_service import (
    _voice_to_lang_tag,
    build_ssml_enhanced,
    pick_voice_for_language,
    synth_and_upload,
)

router = APIRouter(prefix="/generate-tts", tags=["tts"])


@router.post("/", response_model=GenerateTTSResponse)
async def generate_tts(request: GenerateTTSRequest):
    """
    Generate SSML and optionally synthesize audio for a story.
    
    Returns the story JSON with:
    - s0ssml..s6ssml (SSML strings)
    - s0audio_url..s6audio_url, s0audio1..s6audio1 (audio CDN URLs if synthesized)
    """
    try:
        result_json = dict(request.story_json)
        detected_lang = result_json.get("language", "en")
        
        # Detect number of slides dynamically
        import re
        max_slide = 0
        for key in result_json.keys():
            match = re.match(r"s(\d+)paragraph1", key)
            if match:
                slide_num = int(match.group(1))
                max_slide = max(max_slide, slide_num)
        num_slides = max_slide if max_slide > 0 else 6
        
        chosen_voice = request.voice_override.strip() if request.voice_override else pick_voice_for_language(detected_lang, VOICE_NAME_DEFAULT)
        lang_tag = _voice_to_lang_tag(chosen_voice)
        
        # Adjust rate for language
        ssml_rate = request.ssml_rate
        if detected_lang.startswith("hi") and ssml_rate > 105:
            ssml_rate = 100
        elif detected_lang.startswith("en") and ssml_rate < 95:
            ssml_rate = 98

        audio_created = {}
        
        if request.generate_ssml:
            # s0 = cover: storytitle only
            result_json["s0ssml"] = build_ssml_enhanced(
                result_json.get("storytitle", ""),
                lang_tag,
                chosen_voice,
                rate_pct=ssml_rate,
                pitch_semi=request.ssml_pitch,
                sentence_pause_ms=request.sentence_pause_ms,
                comma_pause_ms=request.comma_pause_ms,
                style=request.style,
                style_degree=request.style_degree,
                add_trailing_break_ms=request.ssml_break,
            )

            # s1..s{num_slides} = slide texts
            for i in range(1, num_slides + 1):
                text = result_json.get(f"s{i}paragraph1") or ""
                result_json[f"s{i}ssml"] = build_ssml_enhanced(
                    text,
                    lang_tag,
                    chosen_voice,
                    rate_pct=ssml_rate,
                    pitch_semi=request.ssml_pitch,
                    sentence_pause_ms=request.sentence_pause_ms,
                    comma_pause_ms=request.comma_pause_ms,
                    style=request.style,
                    style_degree=request.style_degree,
                    add_trailing_break_ms=request.ssml_break,
                )
        else:
            for i in range(0, num_slides + 1):
                result_json.setdefault(f"s{i}ssml", "")

        if request.synthesize_audio:
            base_slug = re.sub(
                r"[^a-z0-9\-]+", "-",
                (result_json.get("storytitle") or "story").lower()
            ).strip("-")[:80] or "story"

            for i in range(0, num_slides + 1):
                result_json.setdefault(f"s{i}audio_url", "")
                result_json.setdefault(f"s{i}audio1", "")

            # Build tasks: cover (s0) + s1..s{num_slides}
            tasks = []
            tasks.append(("s0ssml", "s0audio_url", result_json.get("storytitle") or "", f"{base_slug}_s0"))
            for i in range(1, num_slides + 1):
                tasks.append((f"s{i}ssml", f"s{i}audio_url", result_json.get(f"s{i}paragraph1") or "", f"{base_slug}_s{i}"))

            for ssml_key, audio_key, fallback_text, out_base in tasks:
                ok_synth, val = synth_and_upload(
                    result_json.get(ssml_key, ""),
                    fallback_text,
                    out_base,
                    chosen_voice
                )
                if ok_synth:
                    result_json[audio_key] = val
                    result_json[audio_key.replace("_url", "1")] = val  # alias key
                    audio_created[ssml_key] = val

        return GenerateTTSResponse(
            success=True,
            story_json=result_json,
            audio_created=audio_created,
            message="SSML and audio generation completed"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"TTS generation failed: {e}")
