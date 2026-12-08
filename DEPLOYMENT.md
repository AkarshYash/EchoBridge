# CTT Enterprise — Deployment Guide

## What's Ready

| Component | Status |
|---|---|
| Backend API (FastAPI) | ✅ 100% working |
| Admin Dashboard (React) | ✅ 100% working |
| Android App (Kotlin) | ✅ 100% working |
| Database Schema | ✅ 9 tables, Alembic migrations |
| Automated Tests | ✅ 24/24 passing |
| Docker Compose | ✅ Full stack ready |
| GitHub | ✅ https://github.com/AkarshYash/EchoBridge |

---

## Option 1 — Local Dev (Already Working)

Both servers are already running:

```
Backend:    http://localhost:8000
API Docs:   http://localhost:8000/api/docs
Dashboard:  http://localhost:5173
Login:      admin@demo.com  /  Admin123!
```

To restart them anytime:

```bash
# Terminal 1 — Backend
cd backend
venv\Scripts\activate          # Windows
source venv/bin/activate       # Mac/Linux
uvicorn app.main:app --reload --port 8000

# Terminal 2 — Dashboard
cd dashboard
npm run dev
```

---

## Option 2 — Docker Compose (One Command)

### Requirements
- [Docker Desktop](https://www.docker.com/products/docker-desktop/)

### Steps

```bash
# 1. Clone
git clone https://github.com/AkarshYash/EchoBridge.git
cd EchoBridge

# 2. Configure (copy and edit)
cp .env.example .env

# 3. Generate a secure JWT secret key
python -c "import secrets; print(secrets.token_hex(32))"
# Paste output into .env as JWT_SECRET_KEY

# 4. Start everything
docker-compose up -d

# 5. Run database migrations
docker-compose exec backend alembic upgrade head

# 6. Create your first admin
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "organization_name": "My Company",
    "organization_slug": "mycompany",
    "admin_email": "admin@mycompany.com",
    "admin_password": "SecurePass123!",
    "admin_full_name": "Admin User"
  }'
```

Dashboard opens at **http://localhost:3000**

---

## Option 3 — Cloud Production Deploy

### Railway (Easiest — Free Tier Available)

1. Go to [railway.app](https://railway.app)
2. Click **New Project → Deploy from GitHub repo**
3. Select `AkarshYash/EchoBridge`
4. Add these environment variables:
   ```
   JWT_SECRET_KEY=<your-32-char-secret>
   DATABASE_URL=<railway-postgres-url>
   S3_BUCKET=your-bucket
   S3_ACCESS_KEY=your-key
   S3_SECRET_KEY=your-secret
   ENVIRONMENT=production
   ```
5. Railway auto-deploys on every push ✅

### Render (Free Tier)

1. Go to [render.com](https://render.com)
2. New → Web Service → Connect GitHub → `AkarshYash/EchoBridge`
3. Root Directory: `backend`
4. Build Command: `pip install -r requirements.txt && alembic upgrade head`
5. Start Command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
6. Add environment variables from `.env.example`

### VPS / Ubuntu Server

```bash
# Install deps
sudo apt update && sudo apt install -y python3.11 python3.11-venv nodejs npm nginx

# Clone
git clone https://github.com/AkarshYash/EchoBridge.git /opt/ctt
cd /opt/ctt

# Backend
cd backend
python3.11 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head

# Dashboard
cd ../dashboard
npm install --legacy-peer-deps
npm run build                   # builds to dashboard/dist/

# Start backend with gunicorn
gunicorn app.main:app -k uvicorn.workers.UvicornWorker \
  --bind 127.0.0.1:8000 --workers 4 --daemon

# Serve dashboard dist/ with nginx (copy infrastructure/nginx.conf)
sudo cp infrastructure/nginx.conf /etc/nginx/sites-available/ctt
sudo ln -s /etc/nginx/sites-available/ctt /etc/nginx/sites-enabled/
sudo nginx -t && sudo systemctl reload nginx
```

---

## Minimum Production .env

```env
# Generate with: python -c "import secrets; print(secrets.token_hex(32))"
JWT_SECRET_KEY=YOUR_RANDOM_SECRET_HERE

# PostgreSQL (use managed DB like Supabase, Railway, Neon - all free)
DATABASE_URL=postgresql+asyncpg://user:password@host:5432/ctt

# S3 Storage (use AWS S3 free tier or Cloudflare R2 free tier)
S3_ENDPOINT=https://s3.amazonaws.com
S3_BUCKET=ctt-recordings
S3_REGION=us-east-1
S3_ACCESS_KEY=your_aws_access_key
S3_SECRET_KEY=your_aws_secret_key

# App mode
ENVIRONMENT=production
DEBUG=false
```

### Free Cloud Services You Can Use
| Service | What For | Free Tier |
|---|---|---|
| [Supabase](https://supabase.com) | PostgreSQL | 500 MB free |
| [Neon](https://neon.tech) | PostgreSQL | 3 GB free |
| [Cloudflare R2](https://cloudflare.com/r2) | S3 Storage | 10 GB free |
| [Railway](https://railway.app) | Full deployment | $5/month |
| [Render](https://render.com) | Backend hosting | Free tier |
| [Vercel](https://vercel.com) | Dashboard hosting | Free |

---

## Android App Deployment

1. Open `Callvault/` in Android Studio
2. Set backend URL in app settings (e.g. `https://your-api.railway.app`)
3. Build → Generate Signed APK
4. Install on employee phones
5. Complete one-time ADB setup wizard
6. Enable Enterprise mode → enter backend URL + registration code

### Device Registration Flow
```
Admin Dashboard → Devices → Generate Code
        ↓
   8-character code (e.g. "A3BX9KL2")
        ↓
Employee enters code in Android app Settings → Enterprise
        ↓
Device registered ✅ — recordings start uploading automatically
```

---

## Checklist Before Going Live

- [ ] Change `JWT_SECRET_KEY` to a random 32-char secret
- [ ] Use PostgreSQL instead of SQLite
- [ ] Set up S3 bucket (private, no public access)
- [ ] Set `ENVIRONMENT=production` and `DEBUG=false`
- [ ] Enable HTTPS (SSL certificate via Let's Encrypt or Cloudflare)
- [ ] Run `alembic upgrade head` after first deploy
- [ ] Create first admin via `/api/v1/auth/register`
- [ ] Install Android app on employee devices
- [ ] Register devices via dashboard

---

## Support

- **API Docs**: http://your-domain/api/docs
- **GitHub**: https://github.com/AkarshYash/EchoBridge
- **Issues**: https://github.com/AkarshYash/EchoBridge/issues
