# CTT Enterprise — Deployment Guide

## ⚡ Fastest: Railway (Free, 10 minutes)

[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/new/template?repo=https://github.com/AkarshYash/EchoBridge)

---

## Step 1 — Get a Free Database (Neon)

1. Go to **https://neon.tech** → Sign Up (free, no credit card)
2. Create a project → name it `ctt`
3. Copy the **Connection String** (looks like `postgresql://user:pass@ep-xxx.neon.tech/neondb`)
4. Change `postgresql://` → **`postgresql+asyncpg://`**

That's your `DATABASE_URL` ✅

---

## Step 2 — Get Free Storage (Cloudflare R2)

1. Go to **https://cloudflare.com** → Sign Up (free)
2. Left sidebar → **R2 Storage** → Create bucket → name: `ctt-recordings`
3. **Manage R2 API Tokens** → Create Token → give it **Object Read & Write**
4. Copy:
   - **Account ID** (from R2 overview page)
   - **Access Key ID**
   - **Secret Access Key**

Your S3 values:
```
S3_ENDPOINT  = https://YOUR_ACCOUNT_ID.r2.cloudflarestorage.com
S3_BUCKET    = ctt-recordings
S3_REGION    = auto
S3_ACCESS_KEY = your Access Key ID
S3_SECRET_KEY = your Secret Access Key
```
✅

---

## Step 3 — Generate JWT Secret

Run this command locally:
```bash
python -c "import secrets; print(secrets.token_hex(32))"
```
Copy the output → that's your `JWT_SECRET_KEY` ✅

---

## Step 4 — Deploy to Railway

1. Go to **https://railway.app** → Sign up with GitHub
2. Click **New Project** → **Deploy from GitHub repo**
3. Select **AkarshYash/EchoBridge**
4. Railway auto-detects the config from `railway.json`
5. Click **Variables** tab → Add these:

```
JWT_SECRET_KEY    =  <output from Step 3>
DATABASE_URL      =  <postgresql+asyncpg://... from Step 1>
S3_ENDPOINT       =  https://YOUR_ACCOUNT_ID.r2.cloudflarestorage.com
S3_BUCKET         =  ctt-recordings
S3_REGION         =  auto
S3_ACCESS_KEY     =  <from Step 2>
S3_SECRET_KEY     =  <from Step 2>
ENVIRONMENT       =  production
DEBUG             =  false
```

6. Click **Deploy** → wait ~2 minutes → ✅ Live!

---

## Step 5 — Create First Admin

Replace `YOUR-APP.railway.app` with your actual Railway URL:

```bash
curl -X POST https://YOUR-APP.railway.app/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "organization_name": "My Company",
    "organization_slug": "mycompany",
    "admin_email": "admin@mycompany.com",
    "admin_password": "SecurePass123!",
    "admin_full_name": "Admin User"
  }'
```

Then open **https://YOUR-APP.railway.app/api/docs** to explore the full API ✅

---

## Step 6 — Deploy Dashboard (Optional — Vercel Free)

1. Go to **https://vercel.com** → Sign up with GitHub
2. Import **AkarshYash/EchoBridge**
3. Set **Root Directory** = `dashboard`
4. Add environment variable:
   ```
   VITE_API_URL = https://YOUR-APP.railway.app/api/v1
   ```
5. Deploy → Dashboard live at `https://your-project.vercel.app` ✅

---

## All Free Services Summary

| Service | Purpose | Free Tier | Link |
|---|---|---|---|
| **Railway** | Backend hosting | Hobby plan free | https://railway.app |
| **Neon** | PostgreSQL | 3 GB free | https://neon.tech |
| **Cloudflare R2** | File storage | 10 GB free, 0 egress | https://cloudflare.com/r2 |
| **Vercel** | Dashboard hosting | Unlimited free | https://vercel.com |

**Total monthly cost: $0** for small to medium usage ✅

---

## Full Environment Variables Reference

| Variable | Required | Dev Default | Production Value |
|---|---|---|---|
| `JWT_SECRET_KEY` | ✅ | dev key | `python -c "import secrets; print(secrets.token_hex(32))"` |
| `DATABASE_URL` | ✅ | SQLite | `postgresql+asyncpg://...` from Neon/Supabase |
| `S3_ENDPOINT` | ✅ | localhost:9000 | `https://ACCOUNT.r2.cloudflarestorage.com` |
| `S3_BUCKET` | ✅ | ctt-recordings | `ctt-recordings` |
| `S3_ACCESS_KEY` | ✅ | minioadmin | R2/AWS access key |
| `S3_SECRET_KEY` | ✅ | minioadmin | R2/AWS secret key |
| `S3_REGION` | | auto | `auto` (R2) or `us-east-1` (AWS) |
| `ENVIRONMENT` | | development | `production` |
| `DEBUG` | | true | `false` |
| `BACKEND_CORS_ORIGINS` | | localhost | `https://your-dashboard.vercel.app` |

---

## Local Development (Already Working)

```bash
# Terminal 1 — Backend (SQLite, no config needed)
cd backend
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Dashboard
cd dashboard
npm run dev
```

- Backend: http://localhost:8000
- API Docs: http://localhost:8000/api/docs
- Dashboard: http://localhost:5173
- Login: `admin@demo.com` / `Admin123!`
