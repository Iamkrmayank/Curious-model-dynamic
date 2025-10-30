# Fix JSON Error

The error "Invalid \escape" is caused by malformed JSON in your request. 

## Problem

The `s0alt1` field contains invalid escape sequences:
```
"s0alt1": "Cover for the story titled \"The Green Energy Factory\" — Flat vector illustration of the slide'\''\'\'''\''\'\'''\'\'''\'''\''\'\'''\''s idea..."
```

The escaped quotes `'\''\'\'''\''` are not valid JSON.

## Solution

**Option 1: Fix the JSON before sending**

Remove the malformed escape sequences. The `s0alt1` should be:
```json
"s0alt1": "Cover for the story titled \"The Green Energy Factory\" — Flat vector illustration of the slide's idea; clean geometric shapes..."
```

**Option 2: Clean the data before calling API**

Before making the request, clean your story_json:

```python
import json

# Clean the story_json
cleaned_data = json.loads(json.dumps(story_json))  # This re-serializes and fixes escapes

# Then use cleaned_data in your request
```

**Option 3: Use the API response directly**

If you're getting `story_json` from `/generate-structure/`, it should already be valid JSON. Don't manually edit it or you might break escaping.

## Quick Test

Test with a minimal valid JSON first:

```json
{
  "story_json": {
    "storytitle": "Test",
    "s1paragraph1": "Test content"
  },
  "html_template_urls": ["https://cdn.suvichaar.org/template-update.html"]
}
```

If this works, then the issue is in your story_json data. Fix the escaping in the source data.
