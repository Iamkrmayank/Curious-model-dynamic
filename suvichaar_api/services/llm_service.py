"""LLM service for Azure OpenAI calls."""
import re
from typing import Dict, Optional, Tuple

import requests

from suvichaar_api.config import (
    AZURE_API_KEY,
    AZURE_API_VERSION,
    AZURE_DEPLOYMENT,
    AZURE_ENDPOINT,
)
from suvichaar_api.services.utils import robust_parse_model_json


def call_azure_chat(messages, *, temperature=0.2, max_tokens=2000, force_json=True) -> Tuple[bool, str]:
    """Call Azure Chat (JSON mode default). Returns (ok, content_or_err)."""
    chat_headers = {"Content-Type": "application/json", "api-key": AZURE_API_KEY}
    chat_url = f"{AZURE_ENDPOINT.rstrip('/')}/openai/deployments/{AZURE_DEPLOYMENT}/chat/completions"
    params = {"api-version": AZURE_API_VERSION}
    body = {"messages": messages, "temperature": temperature, "max_tokens": max_tokens}
    raw_model_reply = None
    if force_json:
        body["response_format"] = {"type": "json_object"}
    try:
        res = requests.post(chat_url, headers=chat_headers, params=params, json=body, timeout=150)
        raw_model_reply = res.text
    except Exception as e:
        return False, f"Azure request failed: {e}"
    if res.status_code == 200:
        return True, res.json()["choices"][0]["message"]["content"]
    if force_json:
        body.pop("response_format", None)
        try:
            res2 = requests.post(chat_url, headers=chat_headers, params=params, json=body, timeout=150)
            return (True, res2.json()["choices"][0]["message"]["content"]) if res2.status_code == 200 else (False, f"Azure Chat error: {res2.status_code} — {res2.text[:300]}")
        except Exception as e:
            return False, f"Azure retry failed: {e}"
    return False, f"Azure Chat error: {res.status_code} — {raw_model_reply[:300]}"


def repair_json_with_model(raw_reply: str, chat_url: str, headers: dict) -> Optional[Dict]:
    """Ask the model to fix its own output into valid JSON per schema; returns dict or None."""
    schema_hint = """
Keys (English), values in detected language. If any field is missing, use an empty string:
{
  "language": "hi|en|bn|ta|te|mr|gu|kn|pa|en-IN|...",
  "storytitle": "...",
  "s1paragraph1": "...",
  "s2paragraph1": "...",
  "s3paragraph1": "...",
  "s4paragraph1": "...",
  "s5paragraph1": "...",
  "s6paragraph1": "...",
  "s1alt1": "...",
  "s2alt1": "...",
  "s3alt1": "...",
  "s4alt1": "...",
  "s5alt1": "...",
  "s6alt1": "..."
}
Return ONLY valid JSON, no code fences, no commentary.
"""
    payload_fix = {
        "messages": [
            {"role": "system",
             "content": "You are a strict JSON formatter. You output ONLY valid minified JSON. No prose."},
            {"role": "user",
             "content": f"This text was intended to be JSON but is invalid/truncated. "
                        f"Repair it into valid JSON that matches the schema.\n\nSchema:\n{schema_hint}\n\nText:\n{raw_reply}"}
        ],
        "temperature": 0.0,
        "max_tokens": 1600,
        "response_format": {"type": "json_object"}
    }
    try:
        res = requests.post(chat_url, headers=headers, json=payload_fix, timeout=150)
        if res.status_code != 200:
            return None
        fixed = res.json()["choices"][0]["message"]["content"]
        return robust_parse_model_json(fixed)
    except Exception:
        return None


def enrich_alt_prompts_with_model(result_json: dict, language: str) -> dict:
    """Improves s1..s6 'alt1' prompts using Azure Chat."""
    if not (AZURE_API_KEY and AZURE_ENDPOINT and AZURE_DEPLOYMENT and AZURE_API_VERSION):
        return dict(result_json)

    headers = {"Content-Type": "application/json", "api-key": AZURE_API_KEY}
    chat_url = f"{AZURE_ENDPOINT.rstrip('/')}/openai/deployments/{AZURE_DEPLOYMENT}/chat/completions?api-version={AZURE_API_VERSION}"

    sys_msg = (
        "You are an art director who writes SINGLE, detailed prompts for image generation.\n"
        "Return ONLY valid JSON with one key 'alt'.\n"
        "The prompt must:\n"
        "- Be in the requested language when relevant.\n"
        "- Be a single paragraph (no lists), <= 1200 characters.\n"
        "- Specify: subject(s), setting, composition (foreground/mid/background), camera/perspective, "
        "lighting, color palette, mood/emotion, motion/action where relevant, style keywords.\n"
        "- Enforce style: flat vector illustration, clean shapes, smooth gradients, crisp edges, "
        "no text/captions/logos, no watermarks, no trademarks, no real-person likeness.\n"
        "- Keep it family-friendly, safe, inclusive; replace unsafe content with abstract, peaceful motifs.\n"
        "Output JSON ONLY: {\"alt\":\"...\"}"
    )

    improved = dict(result_json)
    
    # Detect number of slides dynamically
    max_slide = 0
    for key in result_json.keys():
        match = re.match(r"s(\d+)paragraph1", key)
        if match:
            slide_num = int(match.group(1))
            max_slide = max(max_slide, slide_num)
    num_slides = max_slide if max_slide > 0 else 6
    
    for i in range(1, num_slides + 1):
        base_alt = (result_json.get(f"s{i}alt1") or "").strip()
        slide_txt = (result_json.get(f"s{i}paragraph1") or "").strip()
        if not (base_alt or slide_txt):
            continue

        user_msg = (
            f"Language: {language}\n"
            f"Slide text (context): {slide_txt}\n"
            f"Existing short prompt: {base_alt}\n\n"
            "Write a SINGLE improved prompt in the JSON format described."
        )
        payload = {
            "messages": [
                {"role": "system", "content": sys_msg},
                {"role": "user", "content": user_msg}
            ],
            "temperature": 0.3,
            "max_tokens": 700,
            "response_format": {"type": "json_object"}
        }

        try:
            r = requests.post(chat_url, headers=headers, json=payload, timeout=90)
            if r.status_code == 200:
                content = r.json()["choices"][0]["message"]["content"]
                data = robust_parse_model_json(content)
                if isinstance(data, dict) and data.get("alt"):
                    improved[f"s{i}alt1"] = data["alt"]
                    continue
        except Exception:
            pass

        improved[f"s{i}alt1"] = (
            (base_alt or slide_txt) +
            " — flat vector illustration, clean geometric shapes, smooth gradients, harmonious palette, "
            "inclusive and family-friendly; no text, no logos, no watermarks, no real-person likeness."
        )

    return improved
