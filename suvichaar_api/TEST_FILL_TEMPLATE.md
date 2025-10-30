# Testing /fill-template/ with URLs

## Quick Test Guide

### Prerequisites
1. FastAPI server running: `uvicorn suvichaar_api.main:app --reload --port 8000`
2. A sample story JSON (from `/generate-structure/`)
3. An HTML template file (or URL to one)

---

## Method 1: Test with Local File (Easiest)

### Step 1: Start a local file server

**Terminal 1 - Start HTTP server:**
```powershell
cd D:\Curious-Model
python -m http.server 8080
```

**Terminal 2 - Test the endpoint:**
```powershell
# First, get a story JSON (quick example)
$story = @{
  storytitle = "Test Story"
  s1paragraph1 = "This is slide 1 content"
  s2paragraph1 = "This is slide 2 content"
  language = "en"
  # ... add other required fields
}

# Test with URL
$fillReq = @{
  story_json = $story
  html_template_urls = @("http://localhost:8080/template-update.html")
  inject_publisher = $true
  site_name = "Test Site"
  canonical_base = "https://stories.suvichaar.org"
} | ConvertTo-Json -Depth 10

$response = Invoke-RestMethod -Method Post -Uri http://localhost:8000/fill-template/ -ContentType "application/json" -Body $fillReq
$response | ConvertTo-Json -Depth 10
```

### Expected Response:
```json
{
  "success": true,
  "filled_htmls": ["<html>...filled content...</html>"],
  "filenames": ["test_story_20250101_120000.html"],
  "cdn_urls": ["https://stories.suvichaar.org/test_story_20250101_120000.html"],
  "s3_verification": [...],
  "message": "Successfully filled 1 template(s)"
}
```

---

## Method 2: Complete Pipeline Test (Full Example)

### Step 1: Generate a story structure
```powershell
$structureReq = @{
  topic_text = "Photosynthesis basics"
  subject = "Biology"
  grade = "9-10"
  depth_level = 3
  language = "en"
} | ConvertTo-Json

$storyResp = Invoke-RestMethod -Method Post -Uri http://localhost:8000/generate-structure/ -ContentType "application/json" -Body $structureReq
$story = $storyResp.story_json
Write-Host "Story generated: $($story.storytitle)"
```

### Step 2: Serve your template file
```powershell
# In a new terminal
cd D:\Curious-Model
python -m http.server 8080
```

### Step 3: Fill template using URL
```powershell
$fillReq = @{
  story_json = $story
  html_template_urls = @("http://localhost:8080/template-update.html")
  inject_publisher = $true
  site_name = "Suvichaar Stories"
  canonical_base = "https://stories.suvichaar.org"
  publisher_name = "Suvichaar"
  author_name = "Suvichaar Team"
  add_time_fields = $true
} | ConvertTo-Json -Depth 10

$fillResp = Invoke-RestMethod -Method Post -Uri http://localhost:8000/fill-template/ -ContentType "application/json" -Body $fillReq

# View results
Write-Host "Success: $($fillResp.success)"
Write-Host "CDN URLs:"
$fillResp.cdn_urls | ForEach-Object { Write-Host "  $_" }
Write-Host "`nFilenames:"
$fillResp.filenames | ForEach-Object { Write-Host "  $_" }
```

---

## Method 3: Using Swagger UI (Visual Testing)

1. **Open Swagger UI:** http://localhost:8000/docs
2. **Find `/fill-template/` endpoint**
3. **Click "Try it out"**
4. **Paste example JSON:**
```json
{
  "story_json": {
    "storytitle": "Test Story",
    "s1paragraph1": "First slide content",
    "s2paragraph1": "Second slide content",
    "language": "en"
  },
  "html_template_urls": [
    "http://localhost:8080/template-update.html"
  ],
  "inject_publisher": true,
  "site_name": "Test Site"
}
```
5. **Click "Execute"**
6. **See the response with filled HTML and CDN URLs**

---

## Method 4: Test with Remote URL (CDN/S3)

If you have templates already uploaded:

```powershell
$fillReq = @{
  story_json = $story
  html_template_urls = @("https://cdn.suvichaar.org/templates/base-template.html")
  inject_publisher = $true
} | ConvertTo-Json -Depth 10

Invoke-RestMethod -Method Post -Uri http://localhost:8000/fill-template/ -ContentType "application/json" -Body $fillReq
```

---

## Method 5: Test Error Cases

### Test 1: Missing both html_templates and html_template_urls
```powershell
$badReq = @{
  story_json = $story
  # Missing html_templates AND html_template_urls
} | ConvertTo-Json -Depth 10

try {
  Invoke-RestMethod -Method Post -Uri http://localhost:8000/fill-template/ -ContentType "application/json" -Body $badReq
} catch {
  Write-Host "Expected error: $($_.Exception.Message)"
}
# Should return: "Must provide either html_templates or html_template_urls"
```

### Test 2: Invalid URL
```powershell
$badReq = @{
  story_json = $story
  html_template_urls = @("https://invalid-url-that-does-not-exist.com/template.html")
} | ConvertTo-Json -Depth 10

try {
  Invoke-RestMethod -Method Post -Uri http://localhost:8000/fill-template/ -ContentType "application/json" -Body $badReq
} catch {
  Write-Host "Expected error: $($_.Exception.Message)"
}
# Should return error about failed fetch
```

### Test 3: Multiple URLs
```powershell
$fillReq = @{
  story_json = $story
  html_template_urls = @(
    "http://localhost:8080/template-update.html",
    "http://localhost:8080/template2.html"  # If you have a second template
  )
} | ConvertTo-Json -Depth 10

$response = Invoke-RestMethod -Method Post -Uri http://localhost:8000/fill-template/ -ContentType "application/json" -Body $fillReq
Write-Host "Filled $($response.filled_htmls.Count) templates"
Write-Host "CDN URLs: $($response.cdn_urls -join ', ')"
```

---

## Method 6: Compare URL vs Direct Content

### Test with URL:
```powershell
$story = @{ storytitle = "Test"; s1paragraph1 = "Content"; language = "en" }

$req1 = @{
  story_json = $story
  html_template_urls = @("http://localhost:8080/template-update.html")
} | ConvertTo-Json -Depth 10

$resp1 = Invoke-RestMethod -Method Post -Uri http://localhost:8000/fill-template/ -ContentType "application/json" -Body $req1
```

### Test with Direct Content:
```powershell
$htmlContent = Get-Content "D:\Curious-Model\template-update.html" -Raw

$req2 = @{
  story_json = $story
  html_templates = @($htmlContent)
} | ConvertTo-Json -Depth 10

$resp2 = Invoke-RestMethod -Method Post -Uri http://localhost:8000/fill-template/ -ContentType "application/json" -Body $req2
```

### Compare Results:
```powershell
Write-Host "URL method filled: $($resp1.filled_htmls[0].Length) chars"
Write-Host "Direct method filled: $($resp2.filled_htmls[0].Length) chars"
# Should be the same!
```

---

## Verification Checklist

After testing, verify:
- [ ] Response has `success: true`
- [ ] `filled_htmls` contains HTML with placeholders replaced
- [ ] `cdn_urls` contains valid URLs
- [ ] `filenames` are generated correctly
- [ ] S3 verification shows `ok: true`
- [ ] If publisher metadata enabled, canonical URLs are correct
- [ ] Time fields (`publishedtime`, `modifiedtime`) are added if requested

---

## Troubleshooting

### Problem: "Failed to fetch HTML from URL"
- **Solution:** Make sure your local server (port 8080) is running
- **Check:** Try accessing the URL directly in browser: `http://localhost:8080/template-update.html`

### Problem: "Must provide either html_templates or html_template_urls"
- **Solution:** You're passing both or neither. Use exactly one.

### Problem: Template placeholders not replaced
- **Check:** Verify your template has `{{storytitle}}`, `{{s1paragraph1}}`, etc.
- **Check:** Verify your `story_json` has matching keys

### Problem: S3 upload fails
- **Check:** AWS credentials in `.env` are correct
- **Check:** S3 bucket exists and has write permissions

---

## Quick One-Liner Test (Copy-Paste Ready)

```powershell
# Full test in one go (assumes server on :8080 and API on :8000)
$story = @{
  storytitle = "Quick Test"
  s1paragraph1 = "Test content"
  language = "en"
}; $req = @{ story_json = $story; html_template_urls = @("http://localhost:8080/template-update.html") } | ConvertTo-Json -Depth 10; Invoke-RestMethod -Method Post -Uri http://localhost:8000/fill-template/ -ContentType "application/json" -Body $req | ConvertTo-Json -Depth 10
```
