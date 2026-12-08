# CTT — Call Transfer Tool Enterprise

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white"/>
  <img src="https://img.shields.io/badge/FastAPI-0.115-009688?style=for-the-badge&logo=fastapi&logoColor=white"/>
  <img src="https://img.shields.io/badge/React-18-61DAFB?style=for-the-badge&logo=react&logoColor=black"/>
  <img src="https://img.shields.io/badge/TypeScript-5-3178C6?style=for-the-badge&logo=typescript&logoColor=white"/>
  <img src="https://img.shields.io/badge/Android-11+-3DDC84?style=for-the-badge&logo=android&logoColor=white"/>
  <img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white"/>
  <img src="https://img.shields.io/badge/Docker-Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white"/>
  <img src="https://img.shields.io/badge/Tests-24%20passed-4CAF50?style=for-the-badge&logo=pytest&logoColor=white"/>
</p>

> **CTT (Call Transfer Tool)** is a production-quality enterprise call recording and centralised management platform. Employee phones record calls automatically; recordings upload securely to the backend; administrators access, stream, and download everything through a web dashboard — without ever touching the employee's device.

---

## Table of Contents

- [What CTT Does](#what-ctt-does)
- [Architecture](#architecture)
- [Project Structure](#project-structure)
- [Tech Stack](#tech-stack)
- [Features](#features)
- [Quick Start](#quick-start)
- [Backend API Reference](#backend-api-reference)
- [Android Integration](#android-integration)
- [Dashboard](#dashboard)
- [Database Schema](#database-schema)
- [Security](#security)
- [Testing](#testing)
- [Docker Deployment](#docker-deployment)
- [Environment Variables](#environment-variables)

---

## What CTT Does

```
Employee Phone                     CTT Backend                  Admin Dashboard
─────────────────                 ─────────────────            ─────────────────
1. Call starts
2. CTT records it (both sides)
3. Call ends
4. File is AES-256 encrypted
5. SHA-256 hash computed       →  6. Metadata stored (PG)
6. Uploaded to S3 via           →  7. File stored (S3)         8. Admin logs in
   presigned URL                   8. Hash verified           → 9. Sees recording
                                                              → 10. Streams / downloads
```

- **No live interception.** CTT records completed calls and syncs them. It is not covert surveillance.
- **Both sides recorded.** Uses Android's privileged ADB daemon to capture both caller and recipient audio.
- **Works offline.** Recordings queue on-device and upload automatically when connectivity returns.
- **Encrypted in transit and at rest.** AES-256-GCM on the device before upload; S3 SSE at rest.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────────────┐
│                        CTT Enterprise Platform                           │
└──────────────────────────────────────────────────────────────────────────┘

   ┌─────────────────┐          HTTPS + JWT           ┌─────────────────┐
   │  Employee Phone  │ ◄──────────────────────────► │  FastAPI        │
   │  (Android 11+)  │   Auto-upload on call end      │  Backend        │
   │                 │                                │                 │
   │  ┌───────────┐  │                                └────┬───────┬────┘
   │  │CTT Android│  │                                     │       │
   │  │Recording  │  │                               PostgreSQL   AWS S3
   │  │Engine     │  │                                     │       │
   │  └───────────┘  │                                ┌────┴───────┴────┐
   │  ┌───────────┐  │                                │  Admin          │
   │  │Upload     │  │          HTTPS                 │  Dashboard      │
   │  │Worker     │  │ ◄──────────────────────────► │  React / TS     │
   │  │(WorkMgr)  │  │   Stream / Download            │                 │
   │  └───────────┘  │                                └─────────────────┘
   └─────────────────┘
```

---

## Project Structure

```
CTT/
├── Callvault/                    # Android app (CTT recording engine)
│   └── app/src/main/java/com/baba/ctt/
│       ├── enterprise/           # Backend sync, device registration, encryption
│       │   ├── DeviceRegistration.kt
│       │   ├── EncryptionManager.kt    # AES-256-GCM via Android Keystore
│       │   ├── EnterprisePreferences.kt
│       │   ├── SyncCoordinator.kt
│       │   └── UploadWorker.kt         # WorkManager background upload
│       └── network/              # Retrofit API client + DTOs
│
├── backend/                      # Python FastAPI backend
│   ├── app/
│   │   ├── models/               # SQLAlchemy ORM models (9 tables)
│   │   ├── routers/              # API endpoint handlers (6 routers)
│   │   ├── schemas/              # Pydantic request/response models
│   │   ├── services/             # Business logic (audit, retention)
│   │   ├── utils/                # Auth (JWT/bcrypt), S3 client
│   │   ├── config.py             # Pydantic-settings configuration
│   │   ├── database.py           # Async SQLAlchemy session factory
│   │   ├── dependencies.py       # FastAPI auth dependencies
│   │   └── main.py               # FastAPI app entry point
│   ├── alembic/                  # Database migrations
│   │   └── versions/
│   │       └── 001_initial_schema.py
│   ├── tests/                    # 24 automated tests (all passing ✅)
│   │   ├── conftest.py
│   │   ├── test_auth.py          # 9 tests
│   │   ├── test_devices.py       # 5 tests
│   │   ├── test_employees.py     # 3 tests
│   │   └── test_recordings.py    # 7 tests
│   ├── Dockerfile
│   ├── requirements.txt
│   └── pytest.ini
│
├── dashboard/                    # React admin dashboard
│   ├── src/
│   │   ├── pages/                # Dashboard, Recordings, Employees, Devices,
│   │   │                         # AuditLogs, Settings, Login
│   │   ├── components/
│   │   │   ├── recordings/       # AudioPlayer (WaveSurfer.js)
│   │   │   ├── common/           # Layout, Badge, Spinner
│   │   │   └── auth/             # RequireAuth guard
│   │   ├── hooks/useAuth.ts      # Zustand auth store
│   │   ├── services/api.ts       # Axios API client
│   │   └── types/index.ts        # TypeScript interfaces
│   ├── Dockerfile
│   ├── nginx.conf
│   ├── package.json
│   ├── tailwind.config.js
│   └── vite.config.ts
│
├── infrastructure/
│   └── nginx.conf                # Reverse proxy + rate limiting
│
├── docker-compose.yml            # Full stack: PG + Redis + MinIO + Backend + Dashboard + Nginx
├── .env.example                  # All environment variables documented
└── README.md
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Android App** | Kotlin, Jetpack Compose, WorkManager, Android Keystore, Room, ADB daemon |
| **Backend API** | Python 3.11+, FastAPI 0.115, SQLAlchemy 2.0 (async), Alembic, Pydantic v2 |
| **Database** | PostgreSQL 16 (production), SQLite (tests) |
| **Storage** | AWS S3 / MinIO (S3-compatible), presigned URLs, SSE |
| **Cache / Rate Limit** | Redis 7 |
| **Auth** | JWT (access + refresh + device tokens), bcrypt, Android Keystore |
| **Dashboard** | React 18, TypeScript 5, Vite, Tailwind CSS, TanStack Query, Zustand |
| **Audio Player** | WaveSurfer.js |
| **Deployment** | Docker, Docker Compose, Nginx |
| **Testing** | pytest, pytest-asyncio, httpx, aiosqlite (24 tests, all pass) |

---

## Features

### Android App
- ✅ Records both sides of incoming and outgoing SIM calls
- ✅ Records WhatsApp, Telegram, Signal VoIP calls (experimental, opt-in)
- ✅ No root required — uses embedded ADB daemon (shell UID)
- ✅ AES-256-GCM file encryption via Android Keystore before upload
- ✅ SHA-256 integrity hash computed locally
- ✅ WorkManager background upload with exponential backoff retry
- ✅ Offline queue — records persist until upload confirmed
- ✅ One-time device registration with admin-issued 8-character code
- ✅ Encrypted storage of device JWT token (EncryptedSharedPreferences)
- ✅ WiFi-only or any-network upload toggle

### Backend API
- ✅ JWT authentication (15-min access tokens, 7-day refresh tokens)
- ✅ Device-specific long-lived tokens (1 year)
- ✅ Organisation-level data isolation
- ✅ Role-based access control (super_admin, org_admin, org_manager, org_viewer, employee)
- ✅ Device registration with one-time codes
- ✅ Presigned S3 upload URLs (recordings never transit the backend server)
- ✅ SHA-256 integrity verification on upload completion
- ✅ Upload status tracking with retry logic
- ✅ Presigned download and streaming URLs
- ✅ Full audit logging on every action
- ✅ Configurable retention policies with auto-delete
- ✅ Account lockout after failed login attempts
- ✅ Soft delete with grace period

### Admin Dashboard
- ✅ Login with JWT, auto-refresh, protected routes
- ✅ Dashboard overview: employees, devices, recordings, storage stats
- ✅ Recording library with pagination and filters (direction, type, date, phone, employee, status)
- ✅ In-browser audio streaming (WaveSurfer.js waveform player)
- ✅ One-click downloads
- ✅ Employee management (create, list, update, delete)
- ✅ Device management (register with code, list, revoke)
- ✅ Audit log viewer with filters
- ✅ Retention policy configuration
- ✅ Password change
- ✅ Responsive design (mobile + desktop)

---

## Quick Start

### Prerequisites
- Docker & Docker Compose
- Android Studio (for the Android app)
- Node.js 20+ (for dashboard development)

### 1. Clone and configure

```bash
git clone https://github.com/AkarshYash/EchoBridge.git
cd EchoBridge
cp .env.example .env
```

Edit `.env` — at minimum set:
```
JWT_SECRET_KEY=<run: python -c "import secrets; print(secrets.token_hex(32))">
```

### 2. Start the full stack

```bash
docker-compose up -d
```

This starts:
| Service | URL |
|---|---|
| **API** | http://localhost:8000 |
| **API Docs** (dev) | http://localhost:8000/api/docs |
| **Dashboard** | http://localhost:3000 |
| **MinIO Console** | http://localhost:9001 |

### 3. Create your first organisation

```bash
curl -X POST http://localhost:8000/api/v1/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "organization_name": "Acme Corp",
    "organization_slug": "acme",
    "admin_email": "admin@acme.com",
    "admin_password": "SecurePass123!",
    "admin_full_name": "Admin User"
  }'
```

### 4. Register an Android device

**In the dashboard:**
1. Create an employee under *Employees*
2. Go to *Devices* → Generate Registration Code
3. Enter the 8-character code in the CTT Android app

**Android app:**
- Build the `Callvault/` project in Android Studio
- Complete the one-time ADB setup wizard
- Enable Enterprise mode in Settings → enter your backend URL and registration code

---

## Backend API Reference

Base URL: `http://localhost:8000/api/v1`

### Authentication
| Method | Path | Description |
|---|---|---|
| POST | `/auth/register` | Register organisation + admin |
| POST | `/auth/login` | Login → JWT tokens |
| POST | `/auth/refresh` | Refresh access token |
| POST | `/auth/logout` | Logout (audit log) |
| POST | `/auth/change-password` | Change password |
| GET | `/auth/me` | Current user profile |

### Devices
| Method | Path | Description |
|---|---|---|
| POST | `/devices/registration-code` | Admin: generate one-time code |
| POST | `/devices/register` | Android: self-register with code |
| GET | `/devices/` | List organisation devices |
| GET | `/devices/{id}` | Get device details |
| PATCH | `/devices/{id}` | Update device |
| DELETE | `/devices/{id}` | Revoke device |

### Recordings
| Method | Path | Description |
|---|---|---|
| POST | `/recordings/` | Android: create metadata |
| POST | `/recordings/upload-url` | Android: get presigned S3 URL |
| POST | `/recordings/{id}/complete` | Android: confirm upload + verify hash |
| POST | `/recordings/{id}/retry` | Android: reset failed upload |
| GET | `/recordings/` | Admin: list with filters |
| GET | `/recordings/{id}` | Admin: get metadata |
| GET | `/recordings/{id}/download-url` | Admin: presigned download URL |
| GET | `/recordings/{id}/stream-url` | Admin: presigned streaming URL |
| DELETE | `/recordings/{id}` | Admin: soft delete |

### Employees, Organizations, Admin
| Method | Path | Description |
|---|---|---|
| POST/GET/PATCH/DELETE | `/employees/` | Employee CRUD |
| GET/PATCH | `/organizations/{id}` | Org settings |
| GET | `/organizations/{id}/stats` | Storage + upload stats |
| GET | `/admin/stats` | System overview |
| GET | `/admin/audit-logs` | Compliance logs |
| GET/PUT | `/admin/retention-policy` | Auto-delete policy |

---

## Android Integration

The `Callvault/app/src/main/java/com/baba/ctt/enterprise/` package adds enterprise features on top of the existing recording engine:

### Upload Flow
```
Call ends
    │
    ▼
SyncCoordinator.scheduleUpload()   ← called after recording saved
    │
    ▼
UploadWorker (WorkManager)
    ├── 1. Read local recording file
    ├── 2. Encrypt: AES-256-GCM (EncryptionManager)
    ├── 3. Compute SHA-256 of encrypted file
    ├── 4. POST /recordings/ → get recording_id
    ├── 5. POST /recordings/upload-url → presigned S3 URL
    ├── 6. PUT file → S3 (direct, never transits backend)
    └── 7. POST /recordings/{id}/complete → verified ✓
```

### Key Classes
| Class | Purpose |
|---|---|
| `EncryptionManager` | AES-256-GCM via Android Keystore. IV prepended to ciphertext |
| `UploadWorker` | WorkManager worker: encrypt → hash → upload → confirm |
| `SyncCoordinator` | Decides whether to schedule upload (enterprise mode check) |
| `DeviceRegistration` | One-time registration with backend using admin code |
| `EnterprisePreferences` | Stores device token (EncryptedSharedPreferences) |
| `ApiClient` | Retrofit singleton with JWT interceptor |

### Build Requirements
- Android Studio Koala or later
- NDK 27.2.12479018 (for native audio handoff)
- minSdk 30 (Android 11)
- arm64-v8a only

---

## Dashboard

The React dashboard at `dashboard/` provides full admin access.

### Pages
| Page | Path | Description |
|---|---|---|
| Login | `/login` | JWT authentication |
| Dashboard | `/dashboard` | Stats overview, storage gauge |
| Recordings | `/recordings` | Library, filters, player, download |
| Employees | `/employees` | Create, list, edit, delete |
| Devices | `/devices` | Register, list, revoke |
| Audit Logs | `/audit-logs` | Full compliance log |
| Settings | `/settings` | Password, retention policy |

### Development
```bash
cd dashboard
npm install
npm run dev        # Starts on http://localhost:5173
```

The Vite dev server proxies `/api` to `http://localhost:8000`.

---

## Database Schema

```
organizations          users                  employees
─────────────          ─────                  ─────────
id (UUID PK)           id (UUID PK)           id (UUID PK)
name                   email (UNIQUE)         org_id → organizations
slug (UNIQUE)          hashed_password        user_id → users (opt)
settings (JSON)        full_name              employee_number
is_active              role (str)             phone_number
max_devices            org_id → orgs          department
max_employees          is_active              position
max_storage_gb         is_verified
                       failed_login_attempts
                       locked_until

devices                recordings             recording_uploads
───────                ──────────             ─────────────────
id (UUID PK)           id (UUID PK)           id (UUID PK)
org_id → orgs          org_id → orgs          recording_id (UNIQUE)
employee_id            device_id → devices    status
device_id (UNIQUE)     employee_id            retry_count
device_name            s3_key (UNIQUE)        error_message
is_active              sha256_hash            started_at
auth_token_hash        file_size              completed_at
last_seen_at           duration_seconds
last_sync_at           phone_number
                       direction
                       call_type
                       recorded_at
                       uploaded_at
                       deleted_at

permissions            audit_logs             retention_policies
───────────            ──────────             ──────────────────
id                     id                     id
user_id                org_id                 org_id (UNIQUE)
resource_type          user_id                retention_days
resource_id            action                 auto_delete_enabled
permission_level       resource_type          grace_period_days
                       ip_address
                       details (JSON)
                       timestamp
```

---

## Security

| Concern | Implementation |
|---|---|
| **Passwords** | bcrypt (passlib), min 8 chars, uppercase + digit required |
| **API tokens** | JWT HS256, 15-min access / 7-day refresh / 1-year device |
| **Recording encryption** | AES-256-GCM, IV prepended, key in Android Keystore |
| **File integrity** | SHA-256 computed on device, verified by backend on completion |
| **Storage** | S3 presigned URLs — file never transits the API server |
| **Data isolation** | Every query filtered by `org_id` |
| **Account lockout** | 5 failed attempts → 15-min lockout |
| **Audit trail** | Every login, upload, download, delete, admin action logged |
| **Device revocation** | Set `is_active=False`, device immediately blocked |
| **Soft delete** | Grace period before permanent S3 deletion |

---

## Testing

```bash
cd backend
# Install dependencies
python -m venv venv && venv\Scripts\activate   # Windows
pip install -r requirements.txt

# Run all 24 tests
pytest tests/ -v

# With coverage
pytest tests/ -v --cov=app --cov-report=term-missing
```

### Test results
```
tests/test_auth.py          9 passed   ✅  register, login, refresh, password, me
tests/test_devices.py       5 passed   ✅  register, duplicate, invalid code, list, revoke
tests/test_employees.py     3 passed   ✅  create, update, delete
tests/test_recordings.py    7 passed   ✅  upload flow, hash check, isolation, download, delete, retry
─────────────────────────────────
                           24 passed   ✅
```

---

## Docker Deployment

```bash
# Start everything
docker-compose up -d

# View logs
docker-compose logs -f backend

# Run database migrations
docker-compose exec backend alembic upgrade head

# Stop
docker-compose down

# Stop + remove data volumes (WARNING: deletes all recordings + DB)
docker-compose down -v
```

### Services
| Container | Port | Purpose |
|---|---|---|
| `ctt-postgres` | 5432 | PostgreSQL 16 database |
| `ctt-redis` | 6379 | Redis 7 cache |
| `ctt-minio` | 9000 / 9001 | S3-compatible storage + console |
| `ctt-backend` | 8000 | FastAPI REST API |
| `ctt-dashboard` | 3000 | React admin dashboard |
| `ctt-nginx` | 80 / 443 | Reverse proxy + rate limiting |

---

## Environment Variables

Copy `.env.example` to `.env` and fill in:

| Variable | Required | Description |
|---|---|---|
| `JWT_SECRET_KEY` | ✅ | Random 32-byte hex: `python -c "import secrets; print(secrets.token_hex(32))"` |
| `DATABASE_URL` | ✅ | `postgresql+asyncpg://user:pass@host:5432/db` |
| `S3_BUCKET` | ✅ | S3 bucket name |
| `S3_ACCESS_KEY` | ✅ | S3 / MinIO access key |
| `S3_SECRET_KEY` | ✅ | S3 / MinIO secret key |
| `S3_ENDPOINT` | | Leave blank for AWS S3; set to `http://minio:9000` for local |
| `REDIS_URL` | | `redis://localhost:6379/0` |
| `ENVIRONMENT` | | `development` / `production` |
| `DEBUG` | | `true` enables `/api/docs` |

---

## Credits

CTT is built on top of [CallVault](https://github.com/Ph1nt0m-oss/Callvault), which is itself a fork of [ShizuCallRecorder](https://github.com/kitsumed/ShizuCallRecorder) by kitsumed. The recording engine and ADB daemon architecture come from those projects.

**Enterprise extensions** (backend, dashboard, encryption, upload worker, device management) are original work added for the CTT platform.

---

## License

GPL v3+ — see `Callvault/LICENSE` for the full text covering the Android recording engine.
Enterprise extensions are licensed under the same GPL v3+ terms.

---

<p align="center">
  Built with ❤️ &nbsp;|&nbsp; CTT Enterprise — Secure, Compliant Call Recording
</p>
