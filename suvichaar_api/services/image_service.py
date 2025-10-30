"""Image generation and upload service."""
import random
import string
import time
from io import BytesIO
from typing import Dict

import requests
from PIL import Image

from suvichaar_api.config import (
    AWS_BUCKET,
    DAALE_KEY,
    DALE_ENDPOINT,
    DEFAULT_ERROR_IMAGE,
    S3_PREFIX,
)
from suvichaar_api.services.llm_service import call_azure_chat
from suvichaar_api.services.s3_service import build_resized_cdn_url, get_s3_client
from suvichaar_api.services.utils import robust_parse_model_json


SAFE_FALLBACK = (
    "A joyful, abstract geometric illustration symbolizing unity and learning — "
    "soft shapes, harmonious gradients, friendly silhouettes; "
    "flat vector style, bright colors; family-friendly; "
    "no text, no logos, no watermarks, no real-person likeness."
)


def _variation_token(k=8) -> str:
    return ''.join(random.choices(string.ascii_lowercase + string.digits, k=k))


def _variation_style() -> str:
    return random.choice([
        "exam-focused neutral tone",
        "student-friendly playful tone",
        "teacher's concise quiz tone",
        "competitive test-prep tone",
        "flashcard-style phrasing",
        "minimalist geometric look",
        "soft gradients and bokeh"
    ])


def sanitize_prompt(chat_url: str, headers: dict, original_prompt: str) -> str:
    """Rewrite any risky prompt into a safe, positive, family-friendly version using Azure Chat."""
    sanitize_payload = {
        "messages": [
            {"role": "system", "content": (
                "Rewrite image prompts to be safe, positive, inclusive, and family-friendly. "
                "Remove any hate/harassment/violence/adult/illegal/extremist content, slogans, logos, "
                "or real-person likenesses. Keep the core educational idea and flat vector art style. "
                "Return ONLY the rewritten prompt text."
            )},
            {"role": "user", "content": f"Original prompt:\n{original_prompt}\n\nRewritten safe prompt:"}
        ],
        "temperature": 0.2,
        "max_tokens": 300
    }
    try:
        sr = requests.post(chat_url, headers=headers, json=sanitize_payload, timeout=60)
        if sr.status_code == 200:
            return sr.json()["choices"][0]["message"]["content"].strip()
    except Exception:
        pass

    return (
        original_prompt +
        " — flat vector illustration, clean geometric shapes, smooth gradients, harmonious palette, "
        "inclusive and family-friendly; no text, no logos, no watermarks, no real-person likeness."
    )


def generate_and_upload_images(result_json: dict, *, vary_images: bool = True) -> dict:
    """Generate DALL·E images, upload originals to S3, return CDN resized URLs in JSON."""
    from suvichaar_api.config import (
        AZURE_API_KEY,
        AZURE_API_VERSION,
        AZURE_DEPLOYMENT,
        AZURE_ENDPOINT,
    )

    s3 = get_s3_client()

    slug = (
        (result_json.get("storytitle") or "story")
        .lower()
        .replace(" ", "-")
        .replace(":", "")
        .replace(".", "")
    )
    out = {k: result_json[k] for k in result_json}
    first_slide_key = None  # we set this from slide 0 (cover)

    headers_dalle = {"Content-Type": "application/json", "api-key": DAALE_KEY}
    
    # Detect number of slides from story_json
    max_slide = 0
    for key in result_json.keys():
        import re
        match = re.match(r"s(\d+)paragraph1", key)
        if match:
            slide_num = int(match.group(1))
            max_slide = max(max_slide, slide_num)
    num_slides = max_slide if max_slide > 0 else 6  # Default to 6 if not found
    # Include slide 0 (cover)
    max_slide_index = num_slides  # We'll process 0 to max_slide_index (inclusive of cover)

    for i in range(0, max_slide_index + 1):
        raw_prompt = (result_json.get(f"s{i}alt1") or "").strip()
        if i == 0 and not raw_prompt:
            # sensible cover default
            title = (result_json.get("storytitle") or "Inspiring Learning").strip()
            raw_prompt = f'Cover for the story titled "{title}": welcoming, abstract, educational motif — '
            raw_prompt += "flat vector illustration, clean geometric shapes, smooth gradients, inclusive and family-friendly; no text/logos/watermarks; no real-person likeness."

        chat_headers = {"Content-Type": "application/json", "api-key": AZURE_API_KEY}
        chat_url = f"{AZURE_ENDPOINT.rstrip('/')}/openai/deployments/{AZURE_DEPLOYMENT}/chat/completions?api-version={AZURE_API_VERSION}"
        safe_prompt = sanitize_prompt(chat_url, chat_headers, raw_prompt)

        if vary_images:
            safe_prompt = (
                f"{safe_prompt}\n\n"
                f"Creative variation code: {_variation_token()}.\n"
                f"Substyle: {_variation_style()}."
            )

        payload = {"prompt": safe_prompt, "n": 1, "size": "1024x1024"}
        image_url = None

        for attempt in range(3):
            r = requests.post(DALE_ENDPOINT, headers=headers_dalle, json=payload, timeout=120)
            if r.status_code == 200:
                try:
                    image_url = r.json()["data"][0]["url"]
                    break
                except Exception as e:
                    break
            elif r.status_code in (400, 403):
                payload = {"prompt": SAFE_FALLBACK, "n": 1, "size": "1024x1024"}
                continue
            elif r.status_code == 429:
                time.sleep(10)
            else:
                break

        if image_url:
            try:
                img_data = requests.get(image_url, timeout=120).content
                buffer = BytesIO(img_data)
                key = f"{S3_PREFIX.rstrip('/')}/{slug}/slide{i}.jpg"
                extra_args = {"ContentType": "image/jpeg"}
                s3.upload_fileobj(buffer, AWS_BUCKET, key, ExtraArgs=extra_args)
                if i == 0:
                    first_slide_key = key  # portrait cover from cover (slide 0)
                final_url = build_resized_cdn_url(AWS_BUCKET, key, 720, 1200)
                out[f"s{i}image1"] = final_url
            except Exception as e:
                out[f"s{i}image1"] = DEFAULT_ERROR_IMAGE
        else:
            out[f"s{i}image1"] = DEFAULT_ERROR_IMAGE

    # portrait cover from slide 0 via CDN (640x853)
    try:
        if first_slide_key:
            cover = build_resized_cdn_url(AWS_BUCKET, first_slide_key, 640, 853)
            out["portraitcoverurl"] = cover
            out["potraitcoverurl"] = cover  # backward-compat
            out["potraightcoverurl"] = cover
        else:
            out["portraitcoverurl"] = DEFAULT_ERROR_IMAGE
            out["potraitcoverurl"] = DEFAULT_ERROR_IMAGE
            out["potraightcoverurl"] = DEFAULT_ERROR_IMAGE
    except Exception:
        pass
    return out
