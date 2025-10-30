"""SEO metadata generation service."""
import requests
from typing import Tuple

from suvichaar_api.config import (
    AZURE_API_KEY,
    AZURE_API_VERSION,
    AZURE_DEPLOYMENT,
    AZURE_ENDPOINT,
)
from suvichaar_api.services.utils import robust_parse_model_json


def generate_seo_metadata(chat_url: str, headers: dict, result_json: dict, lang_code: str) -> Tuple[str, str]:
    """Ask the model for SEO metadata in the detected language."""
    lang_code = (lang_code or "").strip() or "auto"
    
    # Detect number of slides
    import re
    max_slide = 0
    for key in result_json.keys():
        match = re.match(r"s(\d+)paragraph1", key)
        if match:
            slide_num = int(match.group(1))
            max_slide = max(max_slide, slide_num)
    num_slides = max_slide if max_slide > 0 else 6
    
    # Build slide list
    slide_list = "\n".join([f"- {result_json.get(f's{i}paragraph1', '')}" for i in range(1, num_slides + 1)])
    seo_prompt = f"""
Generate SEO metadata for a web story. Write ALL outputs in this language: {lang_code}

Title: {result_json.get("storytitle","")}
Slides:
{slide_list}


Respond strictly in this JSON format:
{{
  "metadescription": "...",
  "metakeywords": "keyword1, keyword2, ..."
}}
"""
    payload_seo = {
        "messages": [
            {"role": "system", "content": "You are an expert SEO assistant. Answer ONLY with valid JSON."},
            {"role": "user", "content": seo_prompt}
        ],
        "temperature": 0.5,
        "max_tokens": 400,
        "response_format": {"type": "json_object"}
    }
    try:
        r = requests.post(chat_url, headers=headers, json=payload_seo, timeout=90)
        if r.status_code != 200:
            return "Explore this insightful story.", "web story, inspiration"
        content = r.json()["choices"][0]["message"]["content"]
        data = robust_parse_model_json(content) or {}
        return data.get("metadescription", "Explore this insightful story."), \
               data.get("metakeywords", "web story, inspiration")
    except Exception:
        return "Explore this insightful story.", "web story, inspiration"
