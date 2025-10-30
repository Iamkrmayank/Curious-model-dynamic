# Fix Your JSON Request

## The Problem

Your JSON has **invalid escape sequences** in the `s0alt1` field that cause JSON parsing to fail.

## Quick Fix - Remove s0alt1

**The easiest solution**: Just **remove the `s0alt1` field** from your JSON. It's not needed for template filling - it's only used for image generation.

## Your Current JSON (BROKEN):

```json
{
  "story_json": {
    "s0alt1": "Cover for the story titled \"The Green Energy Factory\" — Flat vector illustration of the slide'\''\'\'''\''\'\''\'\'''\'''\''\'\'''\''s idea; ..."
  }
}
```

The `'\''\'\'''\''\'\''` part is **invalid JSON**.

## Fixed JSON

### Option 1: Remove s0alt1 (RECOMMENDED)

```json
{
  "story_json": {
    "storytitle": "The Green Energy Factory",
    "s1paragraph1": "...",
    "s1image1": "https://...",
    // ... other fields
    // DON'T include s0alt1 at all
  },
  "html_template_urls": [
    "https://cdn.suvichaar.org/template-update.html"
  ]
}
```

### Option 2: Fix s0alt1 Properly

If you need `s0alt1`, fix it like this:

```json
"s0alt1": "Cover for the story titled \"The Green Energy Factory\" — Flat vector illustration of the slide's idea; clean geometric shapes, smooth gradients, harmonious palette; inclusive, family-friendly; no text/logos/watermarks; no real-person likeness."
```

## Also Fix These

1. ✅ **Remove `html_templates`** - You already have `html_template_urls`
2. ✅ **Fix `canonical_base`** - Change from `"string"` to actual URL like `"https://stories.suvichaar.org"`

## Complete Corrected Request

```json
{
  "story_json": {
    "language": "English",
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

## What I Fixed

1. ✅ Removed `s0alt1` with malformed escapes (not needed anyway)
2. ✅ Removed `html_templates` (you're using URLs)
3. ✅ Fixed `canonical_base` from `"string"` to actual URL

## Use This Instead

If you're getting this JSON from `/generate-structure/` → `/generate-images/` → `/generate-seo/` → `/generate-tts/`, **use the API response directly** - don't manually edit it or copy-paste with broken escapes.

The code now automatically tries to clean malformed JSON, but it's better to fix the source.
