# How to Start Both Servers

You need **TWO separate terminals** running:

## Terminal 1: FastAPI Server (Port 8000)

```powershell
cd D:\Curious-Model\suvichaar_api
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

**This gives you:**
- API docs at: http://localhost:8000/docs
- API endpoints at: http://localhost:8000/...
- Health check: http://localhost:8000/health

## Terminal 2: Static File Server (Port 8080)

```powershell
cd D:\Curious-Model
python -m http.server 8080
```

**This gives you:**
- Your template file at: http://localhost:8080/template-update.html
- (Needed for the `html_template_urls` feature)

## Quick Verification

### Check FastAPI is running:
```powershell
Invoke-RestMethod -Uri http://localhost:8000/health
# Should return: {"status":"healthy"}
```

### Check File Server is running:
```powershell
Invoke-WebRequest -Uri http://localhost:8080/template-update.html
# Should return HTML content
```

### Access Swagger UI:
Open browser: **http://localhost:8000/docs**

---

## All-in-One Test Command

Once both servers are running, test the complete flow:

```powershell
# 1. Create test story
$story = @{
  storytitle = "Test Story"
  s1paragraph1 = "Test content"
  language = "en"
} | ConvertTo-Json

# 2. Call fill-template with URL
$req = @{
  story_json = ($story | ConvertFrom-Json)
  html_template_urls = @("http://localhost:8080/template-update.html")
} | ConvertTo-Json -Depth 10

# 3. Send request
Invoke-RestMethod -Method Post `
  -Uri http://localhost:8000/fill-template/ `
  -ContentType "application/json" `
  -Body $req | ConvertTo-Json -Depth 10
```

## Troubleshooting

**Problem:** "Cannot connect to port 8000"
- **Solution:** Make sure FastAPI server is running in Terminal 1

**Problem:** "Failed to fetch HTML from URL"
- **Solution:** Make sure file server is running in Terminal 2 on port 8080

**Problem:** "Port already in use"
- **Solution:** Change ports:
  - FastAPI: `--port 8001`
  - File server: `python -m http.server 8081`
  - Then update URLs accordingly
