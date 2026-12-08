# CTT — Call Transfer Tool Enterprise

<p align="center">
  <img src="docs/images/architecture.svg" alt="CTT Architecture" width="100%"/>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white"/>
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black"/>
  <img src="https://img.shields.io/badge/TypeScript-5-3178C6?style=for-the-badge&logo=typescript&logoColor=white"/>
  <img src="https://img.shields.io/badge/Android-11+-3DDC84?style=for-the-badge&logo=android&logoColor=white"/>
  <img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white"/>
  <img src="https://img.shields.io/badge/Tests-24%20passed-4CAF50?style=for-the-badge"/>
</p>

> **CTT (Call Transfer Tool)** is a production-quality **enterprise call recording and centralised management platform**.

---

## 🚀 Want to Try It?

### ➤ Deploy your own free instance in 2 minutes

[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/new/template?repo=https://github.com/AkarshYash/EchoBridge)

> Click the button → connect GitHub → add env vars from the table below → Deploy  
> **Total cost: $0** (Railway free tier + Neon free DB + Cloudflare R2 free storage)

| Variable | Where to get it (all free) |
|---|---|
| `JWT_SECRET_KEY` | Run: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `DATABASE_URL` | [neon.tech](https://neon.tech) → new project → copy connection string → change `postgres://` to `postgresql+asyncpg://` |
| `S3_ENDPOINT` | [cloudflare.com/r2](https://cloudflare.com/r2) → R2 → copy `https://ACCOUNT_ID.r2.cloudflarestorage.com` |
| `S3_BUCKET` | Create R2 bucket named `ctt-recordings` |
| `S3_ACCESS_KEY` | R2 → Manage API Tokens → create token |
| `S3_SECRET_KEY` | Same R2 token page |
| `ENVIRONMENT` | `production` |
| `DEBUG` | `false` |

### ➤ Run locally right now (zero config needed)

```bash
git clone https://github.com/AkarshYash/EchoBridge.git
cd EchoBridge/backend
python -m venv venv && venv\Scripts\activate   # Windows
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Then in another terminal:
```bash
cd EchoBridge/dashboard
npm install --legacy-peer-deps
npm run dev
```

| URL | What |
|---|---|
| http://localhost:5173 | Admin Dashboard |
| http://localhost:8000/api/docs | Full API docs (Swagger) |

Create your first org at: `POST http://localhost:8000/api/v1/auth/register`

--- Employee phones record calls automatically; recordings are AES-256 encrypted and uploaded securely to the backend; administrators access, stream, and download everything through the web dashboard — without ever touching the employee's device.

---

## Screenshots

### Login Page
<p align="center">
  <img src="docs/images/login.svg" alt="CTT Login" width="80%"/>
</p>

### Admin Dashboard
<p align="center">
  <img src="docs/images/dashboard.svg" alt="CTT Dashboard" width="100%"/>
</p>

### Recordings Library
<p align="center">
  <img src="docs/images/recordings.svg" alt="CTT Recordings" width="100%"/>
</p>

### Device Management
<p align="center">
  <img src="docs/images/devices.svg" alt="CTT Devices" width="100%"/>
</p>

### REST API Docs (Swagger)
<p align="center">
  <img src="docs/images/api-docs.svg" alt="CTT API Docs" width="100%"/>
</p>

---

## 🚀 Deploy to Railway (Free — One Click)

[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/new/template?repo=https://github.com/AkarshYash/EchoBridge)

> Railway gives you a free hosted backend in ~2 minutes.  
> You just need to set **3 environment variables** after deploy.

### After clicking Deploy, set these in Railway → Variables tab:

| Variable | How to get it | Example |
|---|---|---|
| `JWT_SECRET_KEY` | Run: `python -c "import secrets; print(secrets.token_hex(32))"` | `47f9831f5576...` |
| `DATABASE_URL` | [Neon.tech](https://neon.tech) free → copy connection string | `postgresql+asyncpg://user:pass@ep-xxx.neon.tech/ctt` |
| `S3_ENDPOINT` | [Cloudflare R2](https://cloudflare.com/r2) free → Account ID | `https://ACCOUNT_ID.r2.cloudflarestorage.com` |
| `S3_BUCKET` | Your R2 bucket name | `ctt-recordings` |
| `S3_ACCESS_KEY` | R2 → Manage API tokens | `abc123...` |
| `S3_SECRET_KEY` | R2 → Manage API tokens | `xyz789...` |
| `ENVIRONMENT` | Set manually | `production` |
| `DEBUG` | Set manually | `false` |

### Free services used (all have free tiers, no credit card needed for basics):

```
JWT Key    →  generate locally with Python (free, instant)
Database   →  Neon.tech PostgreSQL  (3 GB free)
           →  OR Supabase           (500 MB free)
           →  OR Railway add Postgres plugin
Storage    →  Cloudflare R2         (10 GB free, zero egress fees) ← best option
           →  OR AWS S3             (5 GB free tier)
Hosting    →  Railway               (free hobby tier)
Dashboard  →  Vercel                (free, deploy dashboard/ folder)
```

### Step-by-step (10 minutes total):

**1. Database — Neon (free, no credit card):**
```
1. Go to https://neon.tech → Sign up free
2. Create project "ctt"
3. Copy the connection string
4. Replace postgres:// with postgresql+asyncpg://
5. Paste as DATABASE_URL in Railway
```

**2. Storage — Cloudflare R2 (10 GB free):**
```
1. Go to https://cloudflare.com → Sign up free
2. R2 Storage → Create bucket "ctt-recordings"
3. Manage R2 API Tokens → Create token (read+write)
4. Copy Account ID, Access Key ID, Secret Access Key
5. Paste into Railway variables
```

**3. JWT Secret:**
```bash
python -c "import secrets; print(secrets.token_hex(32))"
# Copy output → paste as JWT_SECRET_KEY in Railway
```

**4. Set `ENVIRONMENT=production` and `DEBUG=false` in Railway variables**

**5. After deploy, create your first admin:**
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

**6. API Docs:** `https://YOUR-APP.railway.app/api/docs`

---

## How It Works

```
Employee Phone                      CTT Backend                  Admin Dashboard
──────────────                     ─────────────                ───────────────
1. Call starts
2. CTT records it (both sides)
3. Call ends
4. AES-256-GCM encrypt file   ──►  5. Metadata stored (PG)
5. SHA-256 hash computed       ──►  6. File stored (S3)
6. Upload via presigned URL         7. Hash verified          ──►  8. Admin logs in
                                                               ──►  9. Stream / Download
```

- **No live interception.** Records completed calls then syncs. Not covert surveillance.
- **Both sides recorded.** Uses Android's privileged ADB daemon (no root required).
- **Works offline.** Recordings queue on-device; upload when connectivity returns.
- **Encrypted always.** AES-256-GCM on device before upload; S3 SSE at rest.

---

## Quick Start (5 minutes)

### Prerequisites
- Python 3.11+ · Node.js 20+ · Git

### 1. Clone

```bash
git clone https://github.com/AkarshYash/EchoBridge.git
cd EchoBridge
```

### 2. Start the Backend

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

The backend starts at **http://localhost:8000** with SQLite automatically.  
API docs at **http://localhost:8000/api/docs** ✅

### 3. Start the Dashboard

```bash
# In a new terminal
cd dashboard
npm install --legacy-peer-deps
npm run dev
```

Dashboard at **http://localhost:5173** ✅

### 4. Create Your First Organisation

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "organization_name": "Acme Corp",
    "organization_slug": "acme",
    "admin_email": "admin@acme.com",
    "admin_password": "Admin123!",
    "admin_full_name": "Admin User"
  }'
```

Then open **http://localhost:5173** and log in with those credentials.

---

## Project Structure

```
CTT/
├── Callvault/                    # Android app (CTT recording engine)
│   └── app/src/main/java/com/baba/ctt/
│       ├── enterprise/
│       │   ├── DeviceRegistration.kt     # One-time backend registration
│       │   ├── EncryptionManager.kt      # AES-256-GCM via Android Keystore
│       │   ├── EnterprisePreferences.kt  # Secure token storage
│       │   ├── SyncCoordinator.kt        # Upload orchestration
│       │   └── UploadWorker.kt           # WorkManager background upload
│       └── network/
│           ├── ApiClient.kt              # Retrofit + JWT interceptor
│           ├── ApiService.kt             # API interface
│           └── dto/ApiDtos.kt            # Request/response models
│
├── backend/                      # Python FastAPI backend
│   ├── app/
│   │   ├── models/               # 9 SQLAlchemy ORM models
│   │   │   ├── user.py           # Users with RBAC roles
│   │   │   ├── organization.py   # Multi-tenant organisations
│   │   │   ├── employee.py       # Company employees
│   │   │   ├── device.py         # Registered Android devices
│   │   │   ├── recording.py      # Call recording metadata
│   │   │   └── audit_log.py      # Compliance audit trail
│   │   ├── routers/              # 6 API routers, 30+ endpoints
│   │   │   ├── auth.py           # Login, register, refresh, logout
│   │   │   ├── devices.py        # Device registration & management
│   │   │   ├── recordings.py     # Upload, stream, download, delete
│   │   │   ├── employees.py      # Employee CRUD
│   │   │   ├── organizations.py  # Org settings & stats
│   │   │   └── admin.py          # Audit logs, retention policy
│   │   ├── schemas/              # Pydantic v2 request/response models
│   │   ├── services/             # Business logic (audit, retention)
│   │   ├── utils/                # JWT/bcrypt auth, S3 client
│   │   ├── config.py             # Pydantic-settings (zero-config dev)
│   │   ├── database.py           # Async SQLAlchemy sessions
│   │   ├── dependencies.py       # FastAPI auth dependencies
│   │   └── main.py               # App entry point + lifespan
│   ├── alembic/                  # Database migrations
│   │   └── versions/001_initial_schema.py
│   ├── tests/                    # 24 automated tests ✅
│   │   ├── test_auth.py          # 9 tests
│   │   ├── test_devices.py       # 5 tests
│   │   ├── test_employees.py     # 3 tests
│   │   └── test_recordings.py    # 7 tests
│   ├── Dockerfile
│   └── requirements.txt
│
├── dashboard/                    # React 18 + TypeScript admin UI
│   └── src/
│       ├── pages/                # Login, Dashboard, Recordings,
│       │                         # Employees, Devices, AuditLogs, Settings
│       ├── components/
│       │   ├── recordings/AudioPlayer.tsx   # WaveSurfer.js player
│       │   ├── common/Layout.tsx            # Sidebar navigation
│       │   └── auth/RequireAuth.tsx         # Route guard
│       ├── hooks/useAuth.ts      # Zustand auth store
│       ├── services/api.ts       # Axios + auto token refresh
│       └── types/index.ts        # TypeScript interfaces
│
├── docs/images/                  # Screenshot SVGs for README
├── infrastructure/nginx.conf     # Production reverse proxy
├── docker-compose.yml            # Full stack: PG+Redis+MinIO+App+Nginx
├── .env.example                  # All environment variables documented
└── README.md
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Android App** | Kotlin, Jetpack Compose, WorkManager, Android Keystore, Room |
| **Recording Engine** | Privileged ADB daemon (no root), AudioRecord, scrcpy fallback |
| **Backend** | Python 3.11, FastAPI 0.115, SQLAlchemy 2.0 async, Pydantic v2 |
| **Database** | PostgreSQL 16 (prod) · SQLite auto-created (dev/test) |
| **Storage** | AWS S3 / MinIO, presigned URLs, server-side encryption |
| **Cache** | Redis 7 |
| **Authentication** | JWT HS256 (access 60min · refresh 7d · device 1yr) + bcrypt |
| **Dashboard** | React 18, TypeScript 5, Vite, Tailwind CSS |
| **State Management** | TanStack Query v5, Zustand |
| **Audio Player** | WaveSurfer.js |
| **Deployment** | Docker Compose, Nginx |
| **Testing** | pytest, pytest-asyncio, httpx, aiosqlite — **24 tests, all pass** |

---

## Features

### ✅ Android App
- Records **both sides** of incoming & outgoing SIM calls
- Records WhatsApp, Telegram, Signal VoIP (opt-in, experimental)
- **No root required** — privileged ADB daemon (shell UID)
- **AES-256-GCM encryption** via Android Keystore before upload
- **SHA-256 integrity hash** computed locally, verified by backend
- **WorkManager upload** with exponential backoff retry
- **Offline queue** — recordings persist until upload confirmed
- **One-time device registration** with admin-issued 8-char code
- Device JWT stored in `EncryptedSharedPreferences`

### ✅ Backend API
- JWT authentication (access + refresh + device tokens)
- **Organisation-level data isolation** (multi-tenant)
- **Role-based access control** (super_admin / org_admin / org_manager / org_viewer / employee)
- Device registration with one-time codes (24-hour expiry)
- **Presigned S3 URLs** — files never transit the API server
- **SHA-256 integrity verification** on every upload completion
- Upload status tracking with retry logic
- Full **audit logging** on every action
- **Configurable retention policies** with auto-delete + grace period
- Account lockout after 5 failed login attempts
- Soft delete with configurable grace period

### ✅ Admin Dashboard
- Login with JWT, automatic token refresh, protected routes
- **Dashboard overview** — employees, devices, recordings, storage gauge
- **Recording library** — paginated, with 6 filters
- **In-browser audio streaming** — WaveSurfer.js waveform player
- One-click **downloads** via presigned URL
- Employee management (create / list / update / delete)
- Device management (generate code / register / revoke)
- **Audit log viewer** with action + date filters
- **Retention policy** configuration UI
- Password change
- Responsive — works on desktop and tablet

---

## API Reference

Base URL: `http://localhost:8000/api/v1`  
Interactive docs: **http://localhost:8000/api/docs**

### Authentication
| Method | Path | Description |
|---|---|---|
| `POST` | `/auth/register` | Register org + admin |
| `POST` | `/auth/login` | Login → JWT tokens |
| `POST` | `/auth/refresh` | Refresh access token |
| `POST` | `/auth/logout` | Logout + audit log |
| `POST` | `/auth/change-password` | Change password |
| `GET` | `/auth/me` | Current user profile |

### Devices
| Method | Path | Description |
|---|---|---|
| `POST` | `/devices/registration-code` | Admin: generate 8-char code |
| `POST` | `/devices/register` | Android: register with code |
| `GET` | `/devices/` | List org devices |
| `GET` | `/devices/{id}` | Device details |
| `PATCH` | `/devices/{id}` | Update device |
| `DELETE` | `/devices/{id}` | Revoke device |

### Recordings
| Method | Path | Description |
|---|---|---|
| `POST` | `/recordings/` | Android: create metadata |
| `POST` | `/recordings/upload-url` | Android: get presigned S3 URL |
| `POST` | `/recordings/{id}/complete` | Android: confirm + verify hash |
| `POST` | `/recordings/{id}/retry` | Android: retry failed upload |
| `GET` | `/recordings/` | Admin: list with filters |
| `GET` | `/recordings/{id}` | Admin: get details |
| `GET` | `/recordings/{id}/download-url` | Admin: download link |
| `GET` | `/recordings/{id}/stream-url` | Admin: streaming link |
| `DELETE` | `/recordings/{id}` | Admin: soft delete |

### Employees / Organizations / Admin
| Method | Path | Description |
|---|---|---|
| `POST/GET/PATCH/DELETE` | `/employees/` | Employee CRUD |
| `GET/PATCH` | `/organizations/{id}` | Org settings |
| `GET` | `/organizations/{id}/stats` | Storage + upload stats |
| `GET` | `/admin/stats` | System overview |
| `GET` | `/admin/audit-logs` | Compliance logs |
| `GET/PUT` | `/admin/retention-policy` | Auto-delete policy |

---

## Android Integration

### Upload Flow (what happens after every call ends)

```
Call ends
    │
    ▼
SyncCoordinator.scheduleUpload()
    │
    ▼
UploadWorker  (WorkManager, runs in background)
    ├── 1. Read local recording file from SAF
    ├── 2. AES-256-GCM encrypt  (key in Android Keystore)
    ├── 3. SHA-256 hash of encrypted file
    ├── 4. POST /recordings/      →  get recording_id
    ├── 5. POST /recordings/upload-url  →  presigned S3 PUT URL
    ├── 6. PUT file bytes → S3   (direct upload, no backend transit)
    └── 7. POST /recordings/{id}/complete  →  hash verified ✅
```

### Key Classes

| Class | Purpose |
|---|---|
| `EncryptionManager` | AES-256-GCM via Android Keystore. IV prepended to output |
| `UploadWorker` | WorkManager worker: encrypt → hash → metadata → upload → confirm |
| `SyncCoordinator` | Checks enterprise mode active before scheduling upload |
| `DeviceRegistration` | Calls `/devices/register` with admin-issued 8-char code |
| `EnterprisePreferences` | Stores device JWT in `EncryptedSharedPreferences` |
| `ApiClient` | Retrofit singleton with auto-attach JWT interceptor |

### Build Requirements
- Android Studio Koala+
- NDK `27.2.12479018`
- `minSdk 30` (Android 11)
- `arm64-v8a` only

---

## Database Schema

```
organizations          users                  employees
─────────────          ─────                  ─────────
id · name · slug       id · email · password  id · org_id · user_id
settings (JSON)        full_name · role        employee_number
max_devices/employees  org_id · is_active      phone_number
max_storage_gb         failed_logins           department · position
                       locked_until

devices                recordings             recording_uploads
───────                ──────────             ─────────────────
id · org_id            id · org_id            id · recording_id
employee_id            device_id              status · retry_count
device_id (UNIQUE)     employee_id            error_message
device_name            s3_key (UNIQUE)        started_at
auth_token_hash        sha256_hash            completed_at
is_active              file_size · duration
last_seen_at           phone_number
                       direction · call_type
                       recorded_at · uploaded_at
                       deleted_at (soft delete)

permissions            audit_logs             retention_policies
───────────            ──────────             ──────────────────
user_id                org_id · user_id       org_id (UNIQUE)
resource_type          action                 retention_days
resource_id            resource_type/id       auto_delete_enabled
permission_level       ip_address             grace_period_days
                       details (JSON)
                       timestamp
```

---

## Security

| Concern | Implementation |
|---|---|
| **Passwords** | bcrypt, min 8 chars, uppercase + digit enforced |
| **API tokens** | JWT HS256: 60-min access / 7-day refresh / 1-year device |
| **Recording encryption** | AES-256-GCM, IV prepended, key in Android Keystore |
| **File integrity** | SHA-256 on device, verified by server on completion |
| **File storage** | S3 presigned URLs — files never transit the API server |
| **Data isolation** | Every query filtered by `org_id` |
| **Account lockout** | 5 failed attempts → 15-min lockout |
| **Audit trail** | Every login, upload, download, delete, admin action logged |
| **Device revocation** | `is_active=False` blocks device immediately |
| **Soft delete** | Grace period before permanent S3 deletion |

---

## Tests — 24/24 Passing ✅

```bash
cd backend
pytest tests/ -v

tests/test_auth.py          9 passed  ✅  register · login · refresh · password · lockout · /me
tests/test_devices.py       5 passed  ✅  register · duplicate block · invalid code · list · revoke
tests/test_employees.py     3 passed  ✅  create · update · delete
tests/test_recordings.py    7 passed  ✅  full upload flow · hash mismatch · org isolation
                                           download URL · delete · retry
─────────────────────────────────────
                           24 passed  ✅
```

---

## Docker Deployment (Production)

```bash
# Copy and configure
cp .env.example .env
# Edit .env — set JWT_SECRET_KEY, DB password, S3 credentials

# Start all services
docker-compose up -d

# Run migrations
docker-compose exec backend alembic upgrade head

# View logs
docker-compose logs -f backend
```

| Container | Port | Purpose |
|---|---|---|
| `ctt-postgres` | 5432 | PostgreSQL 16 |
| `ctt-redis` | 6379 | Redis 7 cache |
| `ctt-minio` | 9000/9001 | S3-compatible storage |
| `ctt-backend` | 8000 | FastAPI REST API |
| `ctt-dashboard` | 3000 | React admin dashboard |
| `ctt-nginx` | 80/443 | Reverse proxy |

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `JWT_SECRET_KEY` | dev default | **Change in production** — `python -c "import secrets; print(secrets.token_hex(32))"` |
| `DATABASE_URL` | SQLite (dev) | `postgresql+asyncpg://user:pass@host:5432/ctt` |
| `S3_BUCKET` | `ctt-recordings` | S3 / MinIO bucket name |
| `S3_ACCESS_KEY` | `minioadmin` | S3 access key |
| `S3_SECRET_KEY` | `minioadmin` | S3 secret key |
| `S3_ENDPOINT` | `http://localhost:9000` | Blank for AWS S3 |
| `ENVIRONMENT` | `development` | `development` / `production` |
| `DEBUG` | `true` | `false` disables Swagger docs |

---

## Credits

CTT is built on **[CallVault](https://github.com/Ph1nt0m-oss/Callvault)**, which is a fork of **[ShizuCallRecorder](https://github.com/kitsumed/ShizuCallRecorder)** by kitsumed. The Android recording engine and ADB daemon architecture come from those projects.

Enterprise extensions (backend, dashboard, encryption, upload worker, device management) are original additions for the CTT platform.

---

## License

GPL v3+ — `Callvault/LICENSE` covers the Android recording engine.  
Enterprise extensions are licensed under the same GPL v3+ terms.

---

<p align="center">
  <b>CTT Enterprise</b> — Secure, Compliant Call Recording for Modern Businesses
</p>
