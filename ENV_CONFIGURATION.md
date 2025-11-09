# Environment Configuration Guide

## Issue Resolved ✅

**Problem**: Backend server was failing with:
```
❌ Could not initialize Groq client: The api_key client option must be set either by passing api_key to the client or by setting the GROQ_API_KEY environment variable
```

**Solution**: Created `.env` file with required API keys

---

## Required Environment Variables

### Backend `.env` File Location
```
backend/.env
```

### Required Variables

```bash
# Groq AI API Key (Required for chat functionality)
GROQ_API_KEY=your_groq_api_key_here

# Optional: Groq Model Name (defaults to openai/gpt-oss-20b)
GROQ_MODEL_NAME=openai/gpt-oss-20b

# Supabase Configuration (if using)
SUPABASE_URL=your_supabase_url_here
SUPABASE_KEY=your_supabase_key_here
```

---

## Setup Instructions

### 1. Create `.env` File
```bash
cd backend
touch .env  # Linux/Mac
# or
New-Item .env  # Windows PowerShell
```

### 2. Add Your API Keys
Open `.env` and add:
```
GROQ_API_KEY=gsk_your_actual_api_key_here
```

### 3. Get Groq API Key
1. Visit https://console.groq.com/
2. Sign up or log in
3. Navigate to API Keys section
4. Generate new API key
5. Copy and paste into `.env` file

### 4. Restart Backend Server
```bash
uvicorn main:app --reload
```

---

## Verification

### Expected Startup Output (Success)
```
INFO:     Will watch for changes in these directories: ['C:\\Users\\...\\backend']
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
INFO:     Started reloader process [8032] using WatchFiles
INFO:     Started server process [26924]
INFO:     Waiting for application startup.
--- Starting up Application (Fast Version) ---
✅ Groq client initialized.  <-- This should appear!
[*] Loading screener model...
Device set to use cpu
✅ ONNX screener model loaded.
[*] Downloading NLTK models...
✅ NLTK models downloaded.
--- Startup complete ---
INFO:     Application startup complete.
```

### Test Chat Endpoint
```bash
# Test the chat endpoint
curl -X POST http://127.0.0.1:8000/chat/medical-guidance \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello, how can you help me?", "history": []}'
```

---

## Security Best Practices

### 1. Never Commit `.env` to Git
Ensure `.env` is in `.gitignore`:

```bash
# .gitignore
.env
.env.*
!.env.example
```

### 2. Create `.env.example` Template
```bash
# .env.example
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL_NAME=openai/gpt-oss-20b
SUPABASE_URL=your_supabase_url_here
SUPABASE_KEY=your_supabase_key_here
```

### 3. Use Environment-Specific Files
- `.env` - Local development
- `.env.production` - Production deployment
- `.env.test` - Testing environment

---

## Troubleshooting

### Issue: "API key not set"
**Solution**: 
1. Check `.env` file exists in `backend/` directory
2. Verify `GROQ_API_KEY` is set correctly
3. Restart the server after adding `.env`

### Issue: "AI service unavailable (503)"
**Causes**:
- Invalid or expired API key
- Network connectivity issues
- Groq API service down

**Solution**:
1. Verify API key is valid at https://console.groq.com/
2. Check internet connection
3. Try regenerating API key

### Issue: `.env` file not loading
**Solution**:
1. Ensure file is named exactly `.env` (no extension)
2. Place in `backend/` directory
3. Check file encoding is UTF-8
4. Restart server completely

---

## Environment Variables in Code

### How It's Loaded (main.py)
```python
from dotenv import load_dotenv
from pathlib import Path

# Load .env from backend directory
env_path = Path(__file__).parent / '.env'
load_dotenv(dotenv_path=env_path)

# Initialize Groq client
groq_client = Groq(api_key=os.environ.get("GROQ_API_KEY"))
```

### Accessing Variables
```python
import os

# Get API key
api_key = os.environ.get("GROQ_API_KEY")

# With default value
model_name = os.environ.get("GROQ_MODEL_NAME", "openai/gpt-oss-20b")
```

---

## Available Groq Models

You can change the model by setting `GROQ_MODEL_NAME`:

```bash
# Fast models
GROQ_MODEL_NAME=openai/gpt-oss-20b  # Default, balanced
GROQ_MODEL_NAME=llama-3.1-8b-instant  # Very fast

# More capable models
GROQ_MODEL_NAME=llama-3.1-70b-versatile  # Better quality
GROQ_MODEL_NAME=mixtral-8x7b-32768  # Long context
```

---

## Production Deployment

### Using Environment Variables (Recommended)
Instead of `.env` file, set environment variables directly:

```bash
# Linux/Mac
export GROQ_API_KEY=your_key_here

# Windows PowerShell
$env:GROQ_API_KEY="your_key_here"

# Docker
docker run -e GROQ_API_KEY=your_key_here ...
```

### Cloud Platforms

#### Heroku
```bash
heroku config:set GROQ_API_KEY=your_key_here
```

#### Vercel/Netlify
Add environment variables in dashboard under "Environment Variables" section

#### AWS/Azure/GCP
Use their respective secret management services:
- AWS: Secrets Manager
- Azure: Key Vault  
- GCP: Secret Manager

---

## Frontend Environment Variables

For the React frontend (`FrontBackXyn`), create `.env` in the root:

```bash
# FrontBackXyn/.env
VITE_API_BASE_URL=http://localhost:8000
VITE_SUPABASE_URL=your_supabase_url
VITE_SUPABASE_ANON_KEY=your_supabase_key
```

**Note**: Vite requires `VITE_` prefix for environment variables to be exposed to the client.

---

## Summary

✅ **Resolved**: API key configuration issue  
✅ **Location**: `backend/.env`  
✅ **Required**: `GROQ_API_KEY`  
✅ **Security**: Never commit `.env` to version control  
✅ **Testing**: Server starts with "✅ Groq client initialized."

---

## Quick Reference

### Start Backend
```bash
cd backend
uvicorn main:app --reload
```

### Check Logs
Look for:
- ✅ "Groq client initialized" - Success
- ❌ "Could not initialize Groq client" - Check .env

### Test Endpoint
```bash
# Chat endpoint
POST http://localhost:8000/chat/medical-guidance

# Health check
GET http://localhost:8000/
```

---

**Status**: ✅ Configuration Complete  
**Date**: November 8, 2025  
**Next Steps**: Continue development with working AI chat
