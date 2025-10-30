# How to Run the FastAPI Server

## ✅ Correct Way (From Parent Directory)

```powershell
# Terminal 1: Start FastAPI server
cd D:\Curious-Model
uvicorn suvichaar_api.main:app --reload --host 0.0.0.0 --port 8000
```

**Then open:** http://localhost:8000/docs

---

## ❌ Wrong Way (From Inside Directory)

```powershell
# DON'T DO THIS:
cd D:\Curious-Model\suvichaar_api
uvicorn main:app --reload  # ❌ This will fail with "ModuleNotFoundError"
```

---

## Quick Start Scripts

### Option 1: Use the batch file
```cmd
# Double-click or run:
D:\Curious-Model\suvichaar_api\START_SERVER.bat
```

### Option 2: Use PowerShell script
```powershell
.\suvichaar_api\START_SERVER.ps1
```

---

## Important Notes

1. **Always run from `D:\Curious-Model`** (the parent directory)
2. **Use `suvichaar_api.main:app`** (with package prefix)
3. **Create `.env` file** first in `suvichaar_api/` directory with your credentials

---

## Verify It's Working

After starting, check:
- Health: http://localhost:8000/health
- Docs: http://localhost:8000/docs
- Root: http://localhost:8000/
