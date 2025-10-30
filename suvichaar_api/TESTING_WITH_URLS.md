# Testing with HTML Template URLs

The `/fill-template/` endpoint now supports both:
- **Direct HTML content** (`html_templates`)
- **URLs to HTML files** (`html_template_urls`)

## Using URLs Instead of Content

### Example: Using a URL

```powershell
$fillReq = @{
  story_json = $story
  html_template_urls = @("https://stories.suvichaar.org/templates/template-update.html")
  inject_publisher = $true
  site_name = "Suvichaar Stories"
  canonical_base = "https://stories.suvichaar.org"
} | ConvertTo-Json -Depth 8

Invoke-RestMethod -Method Post -Uri http://localhost:8000/fill-template/ -ContentType "application/json" -Body $fillReq
```

### Example: Using Multiple URLs

```powershell
$fillReq = @{
  story_json = $story
  html_template_urls = @(
    "https://stories.suvichaar.org/templates/template1.html",
    "https://stories.suvichaar.org/templates/template2.html"
  )
  inject_publisher = $true
} | ConvertTo-Json -Depth 8

Invoke-RestMethod -Method Post -Uri http://localhost:8000/fill-template/ -ContentType "application/json" -Body $fillReq
```

### Example: Using Local File (via File Server)

If your HTML file is local, you can:
1. Serve it via a local web server, or
2. Use a file:// URL (not recommended - use a web server instead)

```powershell
# Option 1: Use Python's simple HTTP server
# Terminal 1: cd to directory with template-update.html
python -m http.server 8080

# Terminal 2: Use the local URL
$fillReq = @{
  story_json = $story
  html_template_urls = @("http://localhost:8080/template-update.html")
} | ConvertTo-Json -Depth 8
```

### Example: Using S3/CDN URLs

```powershell
$fillReq = @{
  story_json = $story
  html_template_urls = @("https://cdn.suvichaar.org/templates/base-template.html")
  inject_publisher = $true
} | ConvertTo-Json -Depth 8
```

## URL Requirements

- Must be publicly accessible (no authentication required)
- Must return valid HTML content
- Supports HTTP and HTTPS
- 30-second timeout per URL fetch
- UTF-8 encoding preferred (falls back to latin-1 if needed)

## Error Handling

If a URL fails to fetch, you'll get an error like:
```json
{
  "detail": "Failed to fetch HTML from URL https://example.com/template.html: Connection timeout"
}
```

## Backward Compatibility

You can still use the old method with direct HTML content:

```powershell
$html = "<html><head><title>{{storytitle}}</title></head><body><h1>{{storytitle}}</h1></body></html>"
$fillReq = @{
  story_json = $story
  html_templates = @($html)  # Still works!
} | ConvertTo-Json -Depth 8
```

**Note**: You must provide either `html_templates` OR `html_template_urls`, not both.
