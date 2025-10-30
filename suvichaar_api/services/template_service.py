"""Template filling and validation service."""
import json
import re
from typing import Dict, List, Tuple

from suvichaar_api.config import CDN_HTML_BASE


def _get_recommended_keys_for_slides(num_slides: int = 6) -> list:
    """Generate recommended keys list for a given number of slides."""
    max_slides = max(num_slides, 20)  # Support up to 20 slides
    return [
        "storytitle",
        *[f"s{i}paragraph1" for i in range(1, max_slides + 1)],
        *[f"s{i}image1" for i in range(0, max_slides + 1)],
        *[f"s{i}ssml" for i in range(0, max_slides + 1)],
        *[f"s{i}audio_url" for i in range(0, max_slides + 1)],
        *[f"s{i}audio1" for i in range(0, max_slides + 1)],
        "metadescription", "metakeywords", "publishedtime", "modifiedtime",
        "portraitcoverurl", "potraitcoverurl"
    ]


RECOMMENDED_KEYS = _get_recommended_keys_for_slides(6)  # Default for backward compatibility


def fill_template_strict(template: str, data: dict) -> Tuple[str, set]:
    """Replace placeholders with values.

    Supports variants with whitespace and optional "|safe":
      - {{key}}
      - {{ key }}
      - {{ key|safe }}
    Returns the filled template and the set of placeholders detected.
    """
    pattern = re.compile(r"\{\{\s*([a-zA-Z0-9_\-]+)(?:\|\s*safe)?\s*\}\}")

    # Detect placeholders present in the template
    placeholders = set(m.group(1) for m in pattern.finditer(template))

    # Replace using a single pass regex with a repl function
    def repl(match: re.Match) -> str:
        key = match.group(1)
        if key in data:
            return str(data[key])
        # leave placeholder as-is if key not found
        return match.group(0)

    filled = pattern.sub(repl, template)
    return filled, placeholders


def detect_num_slides_from_data(data: dict) -> int:
    """Detect number of slides from story_json by counting sNparagraph1 keys."""
    max_slide = 0
    for key in data.keys():
        match = re.match(r"s(\d+)paragraph1", key)
        if match:
            slide_num = int(match.group(1))
            max_slide = max(max_slide, slide_num)
    return max_slide if max_slide > 0 else 6  # Default to 6 if not found


def generate_dynamic_slides_html(num_slides: int) -> str:
    """Generate HTML for dynamic slides based on slide count."""
    slides_html = []
    for i in range(1, num_slides + 1):
        # Template string - use format-style placeholders, then replace with {{}}
        slide_html = """      <amp-story-page id="slide-{SLIDE_NUM}" auto-advance-after="audio-slide-{SLIDE_NUM}">
        <amp-story-grid-layer template="fill">
          <amp-img src="{{{SLIDE_KEY}image1}}"
            width="720" height="1280" layout="responsive">
          </amp-img>
        </amp-story-grid-layer>
        <amp-story-grid-layer template="fill">
          <amp-video autoplay loop layout="fixed" width="1" height="1" poster="" id="audio-slide-{SLIDE_NUM}">
            <source type="audio/mpeg" src="{{{SLIDE_KEY}audio1}}">
          </amp-video>
        </amp-story-grid-layer>
        <amp-story-grid-layer template="vertical">
          <div class="centered-container">
            <div class="header">📘 Notes Chapter</div>
            <div class="text1">
              {{{SLIDE_KEY}paragraph1}}
            </div>
            <div class="footer"><p>&copy;ABC Classes</p></div>
          </div>
        </amp-story-grid-layer>
      </amp-story-page>
""".format(SLIDE_NUM=i, SLIDE_KEY=f"s{i}")
        slides_html.append(slide_html)
    return "\n".join(slides_html)


def insert_dynamic_slides(html_template: str, num_slides: int) -> str:
    """
    Insert dynamic slides into HTML template between //INSERT HERE // and //END INSERT SECTION // markers.
    
    If markers are not found, returns template as-is.
    """
    insert_start = "<!-- //INSERT HERE // -->"
    insert_end = "<!-- //END INSERT SECTION // -->"
    
    if insert_start not in html_template or insert_end not in html_template:
        # Markers not found, return as-is (backward compatibility)
        return html_template
    
    # Find the positions
    start_idx = html_template.find(insert_start)
    end_idx = html_template.find(insert_end)
    
    if start_idx >= end_idx:
        return html_template
    
    # Generate dynamic slides
    slides_html = generate_dynamic_slides_html(num_slides)
    
    # Replace everything between markers (including the markers and comments)
    before = html_template[:start_idx]
    after = html_template[end_idx + len(insert_end):]
    
    # Insert the slides
    result = before + slides_html + "\n\n      " + after
    
    return result


def validate_template_placeholders(html_text: str, num_slides: int = 6) -> Tuple[List[str], List[str], set]:
    """Validate template placeholders. Returns (missing_recommended, extras, all_found)."""
    found = set(re.findall(r"\{\{\s*([a-zA-Z0-9_\-]+)(?:\|safe)?\s*\}\}", html_text))
    recommended = _get_recommended_keys_for_slides(num_slides)
    missing = [k for k in recommended if k not in found]
    extras = [p for p in sorted(found) if p not in recommended]
    return missing, extras, found


def inject_publisher_meta(
    html: str,
    *,
    site_name: str,
    canonical_url: str,
    publisher_name: str,
    publisher_logo: str,
    author_name: str
) -> str:
    """Insert canonical + JSON-LD into <head>."""
    json_ld = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": site_name or "Web Story",
        "author": {"@type": "Person", "name": author_name} if author_name else None,
        "publisher": {
            "@type": "Organization",
            "name": publisher_name or site_name,
            "logo": {"@type": "ImageObject", "url": publisher_logo} if publisher_logo else None
        },
        "mainEntityOfPage": canonical_url,
        "url": canonical_url
    }
    def prune(d):
        if isinstance(d, dict):
            return {k: prune(v) for k, v in d.items() if v is not None}
        return d
    json_ld = prune(json_ld)
    head_inject = f"""
<link rel="canonical" href="{canonical_url}"/>
<meta property="og:url" content="{canonical_url}"/>
<meta property="og:site_name" content="{site_name}"/>
<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>
"""
    if "</head>" in html:
        return html.replace("</head>", head_inject + "\n</head>")
    return head_inject + html
