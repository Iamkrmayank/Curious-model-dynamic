"""SSML and TTS service."""
import os
import re
from datetime import datetime
from typing import Dict, Optional, Tuple

from suvichaar_api.config import (
    AZURE_SPEECH_KEY,
    AZURE_SPEECH_REGION,
    AWS_BUCKET,
    CDN_BASE,
    S3_PREFIX,
    VOICE_NAME_DEFAULT,
)
from suvichaar_api.services.s3_service import get_s3_client


def pick_voice_for_language(lang_code: str, default_voice: str) -> str:
    """Map detected language → Azure voice name."""
    if not lang_code:
        return default_voice
    l = lang_code.lower()
    if l.startswith("hi"):
        return "hi-IN-AaravNeural"
    if l.startswith("en-in"):
        return "en-IN-NeerjaNeural"
    if l.startswith("en"):
        return "en-IN-AaravNeural"
    if l.startswith("bn"):
        return "bn-IN-BashkarNeural"
    if l.startswith("ta"):
        return "ta-IN-PallaviNeural"
    if l.startswith("te"):
        return "te-IN-ShrutiNeural"
    if l.startswith("mr"):
        return "mr-IN-AarohiNeural"
    if l.startswith("gu"):
        return "gu-IN-DhwaniNeural"
    if l.startswith("kn"):
        return "kn-IN-SapnaNeural"
    if l.startswith("pa"):
        return "pa-IN-GeetikaNeural"
    return default_voice


def _voice_to_lang_tag(voice_name: str) -> str:
    """Infer SSML lang tag from Azure voice name."""
    try:
        parts = voice_name.split("-")
        return "-".join(parts[0:2]) if len(parts) >= 2 else "en-US"
    except Exception:
        return "en-US"


def build_ssml_enhanced(
    text: str,
    lang_tag: str,
    voice: str,
    *,
    rate_pct: int = 100,
    pitch_semi: int = 0,
    sentence_pause_ms: int = 140,
    comma_pause_ms: int = 90,
    style: str = "general",
    style_degree: float = 1.2,
    add_trailing_break_ms: int = 150
) -> str:
    """Natural SSML for Azure Speech."""
    def esc(s):
        return (s or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    raw = re.sub(r"\s+", " ", (text or "").strip())
    if not raw:
        raw = " "
    chunks = re.split(r"(?<=[\.!?])\s+", raw)

    def postprocess_sentence(s: str) -> str:
        s = esc(s)
        s = s.replace(",", f",<break time=\"{comma_pause_ms}ms\"/>")
        s = re.sub(r"\b(\d+)(st|nd|rd|th)\b", r'<say-as interpret-as="ordinal">\1</say-as>', s)
        s = re.sub(r"\b(\d{3,})\b", r'<say-as interpret-as="cardinal">\1</say-as>', s)
        return s

    ssml_sentences = []
    for sent in chunks:
        if not sent:
            continue
        ssml_sentences.append(
            f'<s>{postprocess_sentence(sent)}</s><break time="{sentence_pause_ms}ms"/>'
        )
    prosody = f'rate="{rate_pct}%" pitch="{pitch_semi}st"'
    trailing_break = f'<break time="{add_trailing_break_ms}ms"/>' if add_trailing_break_ms > 0 else ""
    ssml = f'''<speak version="1.0"
    xmlns="http://www.w3.org/2001/10/synthesis"
    xmlns:mstts="https://www.w3.org/2001/mstts"
    xml:lang="{lang_tag}">
  <voice name="{voice}">
    <mstts:silence type="Sentenceboundary" value="{sentence_pause_ms}ms"/>
    <mstts:express-as style="{style}" styledegree="{style_degree}">
      <prosody {prosody}>
        <p>
          {''.join(ssml_sentences)}
        </p>
        {trailing_break}
      </prosody>
    </mstts:express-as>
  </voice>
</speak>'''
    return ssml


def synth_and_upload(ssml_text: str, fallback_text: str, out_basename: str, chosen_voice: str) -> Tuple[bool, str]:
    """Try SSML synth, then fallback to plain text synth. Return (ok, url_or_err)."""
    try:
        import azure.cognitiveservices.speech as speechsdk
    except Exception as e:
        return False, f"azure-cognitiveservices-speech not installed: {e}"

    ts_local = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    fname = f"{out_basename}_{ts_local}.mp3"
    temp_path = f"__tmp_{fname}"

    speech_config = speechsdk.SpeechConfig(subscription=AZURE_SPEECH_KEY, region=AZURE_SPEECH_REGION)
    speech_config.speech_synthesis_voice_name = chosen_voice
    speech_config.set_speech_synthesis_output_format(
        speechsdk.SpeechSynthesisOutputFormat.Audio48Khz192KBitRateMonoMp3
    )

    try:
        audio_config = speechsdk.audio.AudioOutputConfig(filename=temp_path)
        synthesizer = speechsdk.SpeechSynthesizer(speech_config=speech_config, audio_config=audio_config)
        if ssml_text:
            result_tts = synthesizer.speak_ssml_async(ssml_text).get()
        else:
            result_tts = synthesizer.speak_text_async(fallback_text or "").get()

        from azure.cognitiveservices.speech import ResultReason
        if result_tts.reason == ResultReason.SynthesizingAudioCompleted:
            s3 = get_s3_client()
            s3_key = f"{S3_PREFIX.rstrip('/')}/audio/{fname}"
            extra_args = {"ContentType": "audio/mpeg"}
            s3.upload_file(temp_path, AWS_BUCKET, s3_key, ExtraArgs=extra_args)
            url = f"{CDN_BASE.rstrip('/')}/{s3_key}"
            return True, url

        if ssml_text and fallback_text:
            result2 = synthesizer.speak_text_async(fallback_text).get()
            if result2.reason == ResultReason.SynthesizingAudioCompleted:
                s3 = get_s3_client()
                s3_key = f"{S3_PREFIX.rstrip('/')}/audio/{fname}"
                extra_args = {"ContentType": "audio/mpeg"}
                s3.upload_file(temp_path, AWS_BUCKET, s3_key, ExtraArgs=extra_args)
                url = f"{CDN_BASE.rstrip('/')}/{s3_key}"
                return True, url
        return False, "synthesis failed"

    except Exception as e:
        return False, f"TTS error: {e}"
    finally:
        try:
            os.remove(temp_path)
        except Exception:
            pass
