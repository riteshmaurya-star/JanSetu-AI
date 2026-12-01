# JanSetu AI — Smart Grievance Redressal System

JanSetu AI is a full-stack, security-first AI-powered civic grievance redressal platform with separate Citizen, Officer, and Admin portals, automated AI categorization and hazard-aware priority triage, private evidence handling, and append-only auditability.

---

## Architecture Overview

- **`backend/`**: FastAPI + Pydantic v2 + SQLAlchemy 2 + Alembic + Argon2id + HttpOnly Cookie Sessions + Double-Submit CSRF + In-Memory Rate Limiting.
- **`ai/`**: Synthetic civic dataset (`ai/datasets/synthetic_complaints.csv`), TF-IDF + Logistic Regression trainer (`ai/training/train.py`), and hybrid ML + hazard-rule predictor (`ai/inference/predictor.py`).
- **`frontend/`**: React 19 + TypeScript + Vite + Tailwind CSS + Lucide icons + React Router.
- **`docker-compose.yml`**: PostgreSQL 16 service with least-privilege `jansetu_app` user initialization (`backend/scripts/init_db.sql`). Local development defaults cleanly to SQLite (`backend/.env`) when Docker/PostgreSQL is not installed.

---

## Security Controls

- **Password Hashing**: Argon2id via `argon2-cffi`. Password hashes are never logged or returned.
- **Sessions & CSRF**: `HttpOnly`, `SameSite=Lax` signed session cookies (`itsdangerous`) + `X-CSRF-Token` validation on state-changing requests (`POST`, `PATCH`, `PUT`, `DELETE`). No tokens in `localStorage`.
- **RBAC & IDOR Prevention**: Actor identity and role come exclusively from the authenticated session cookie. Citizens can access only their own complaints; officers can access only complaints assigned to them or their department. Public signup hardcodes `role="citizen"`.
- **Secure File Uploads**: Validates file extension, MIME type, magic bytes (JPEG, PNG, WebP), and size (<= 5MB). Files are stored under random UUID filenames in `backend/private_uploads/` outside the web root and served strictly through `GET /api/v1/complaints/{id}/attachments/{att_id}` after authorization checks.
- **Rate Limiting & Safe Errors**: Login (`5/min/IP`) and registration (`3/min/IP`) are rate-limited. Errors return generic messages without stack traces.

---

## Running Locally

### 1. Train the AI Model
```bash
python ai/training/train.py
```

### 2. Backend Setup & Seed
```bash
cd backend
alembic upgrade head
python scripts/seed.py
uvicorn app.main:app --reload --port 8000
```

### 3. Frontend Setup
```bash
cd frontend
npm install
npm run dev
```

### 4. Automated Tests
```bash
cd backend
pytest -v
```

---

## Demo Accounts (Seeded by `backend/scripts/seed.py`)

| Role | Email | Password |
| :--- | :--- | :--- |
| **Admin** | `admin@jansetu.ai` | `Admin@123456` |
| **Officer** (Roads & Transport) | `officer@jansetu.ai` | `Officer@123456` |
| **Citizen** | Publicly register at `/register` | Any 8+ char password |
