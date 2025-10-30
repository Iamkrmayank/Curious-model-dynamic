# Correct JSON Format for /fill-template/

## Issues in Your JSON

1. ❌ `html_template_urls` is missing `[` bracket - it's not an array
2. ❌ Still has malformed escape sequences in `s0alt1`
3. ❌ Has both `html_templates` and `html_template_urls` (remove one)
4. ❌ Trailing comma after `html_template_urls` value

## ✅ Correct Format

### Option 1: Using URL (recommended)

```json
{
  "story_json": {
    "storytitle": "The Green Energy Factory",
    "s1paragraph1": "Photosynthesis is how plants...",
    "s2paragraph1": "Chloroplasts in plant cells...",
    "s3paragraph1": "In the light-dependent stage...",
    "s4paragraph1": "The light-independent stage...",
    "s5paragraph1": "Photosynthesis not only feeds...",
    "s6paragraph1": "Factors like light intensity...",
    "s0image1": "https://media.suvichaar.org/...",
    "s1image1": "https://media.suvichaar.org/...",
    "s2image1": "https://media.suvichaar.org/...",
    "s3image1": "https://media.suvichaar.org/...",
    "s4image1": "https://media.suvichaar.org/...",
    "s5image1": "https://media.suvichaar.org/...",
    "s6image1": "https://media.suvichaar.org/...",
    "portraitcoverurl": "https://media.suvichaar.org/...",
    "s0ssml": "<speak>...</speak>",
    "s1ssml": "<speak>...</speak>",
    "s2ssml": "<speak>...</speak>",
    "s3ssml": "<speak>...</speak>",
    "s4ssml": "<speak>...</speak>",
    "s5ssml": "<speak>...</speak>",
    "s6ssml": "<speak>...</speak>",
    "s0audio_url": "https://cdn.suvichaar.org/...",
    "s1audio_url": "https://cdn.suvichaar.org/...",
    "s2audio_url": "https://cdn.suvichaar.org/...",
    "s3audio_url": "https://cdn.suvichaar.org/...",
    "s4audio_url": "https://cdn.suvichaar.org/...",
    "s5audio_url": "https://cdn.suvichaar.org/...",
    "s6audio_url": "https://cdn.suvichaar.org/...",
    "metadescription": "Discover how photosynthesis works...",
    "metakeywords": "photosynthesis, chloroplasts..."
  },
  "html_template_urls": [
    "https://cdn.suvichaar.org/template-update.html"
  ],
  "inject_publisher": true,
  "site_name": "Suvichaar Stories",
  "canonical_base": "https://stories.suvichaar.org",
  "publisher_name": "Suvichaar",
  "publisher_logo": "",
  "author_name": "Suvichaar Team",
  "add_time_fields": true
}
```

## Key Fixes

1. **Fixed `html_template_urls`**: Changed from string to array `["https://..."]`
2. **Removed `html_templates`**: Can't have both, choose one
3. **Fixed `s0alt1`**: The malformed escape sequences need to be cleaned (see below)
4. **Fixed trailing comma**: Removed comma after last array item

## Fix the s0alt1 Field

Your `s0alt1` has invalid escapes. Replace this:
```json
"s0alt1": "Cover for the story titled \"The Green Energy Factory\" — Flat vector illustration of the slide'\''\'\'''\''...s idea;"
```

With this:
```json
"s0alt1": "Cover for the story titled \"The Green Energy Factory\" — Flat vector illustration of the slide's idea; clean geometric shapes, smooth gradients, harmonious palette; inclusive, family-friendly; no text/logos/watermarks; no real-person likeness."
```

Or better yet, just don't include `s0alt1` in the JSON - it's not needed for template filling.

## Minimal Working Example

```json
{
  "story_json": {
    "storytitle": "Test Story",
    "s1paragraph1": "First slide content",
    "s1image1": "https://example.com/image1.jpg"
  },
  "html_template_urls": [
    "https://cdn.suvichaar.org/template-update.html"
  ]
}
```

## PowerShell Test Command

```powershell
$story = @{
  storytitle = "The Green Energy Factory"
  s1paragraph1 = "Photosynthesis is how plants make their own food..."
  s2paragraph1 = "Chloroplasts in plant cells..."
  # ... add other fields
} | ConvertTo-Json -Depth 10

$req = @{
  story_json = ($story | ConvertFrom-Json)
  html_template_urls = @("https://cdn.suvichaar.org/template-update.html")
  inject_publisher = $true
  site_name = "Suvichaar Stories"
  canonical_base = "https://stories.suvichaar.org"
} | ConvertTo-Json -Depth 10

Invoke-RestMethod -Method Post `
  -Uri http://localhost:8000/fill-template/ `
  -ContentType "application/json" `
  -Body $req | ConvertTo-Json -Depth 10
```
