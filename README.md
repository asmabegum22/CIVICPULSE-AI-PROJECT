# CivicPulse AI
**AI-Powered Citizen Grievance Analysis and Community Intelligence Platform**  
*HackNorth VIT 2026 | Team: DevNova*

CivicPulse AI is a full-stack civic governance platform connecting citizens, municipal field officers, and city administrators. Citizens report civic issues with optional photo evidence, an explainable NLP baseline classifies and prioritizes complaints in real time, and officers/admins triage, assign, and resolve issues with ward-level hotspot & duplicate cluster intelligence.

---

## Project Structure

```text
CIVICPULSE-AI/
├── civicpulse-backend/               # Python 3.13 + FastAPI + SQLAlchemy + PostgreSQL
│   ├── app/
│   │   ├── main.py                   # FastAPI entrypoint, CORS, static uploads, lifespan
│   │   ├── core/                     # Settings (.env), PBKDF2 hashing, JWT auth, RBAC
│   │   ├── db/                       # ORM models (9 tables), session, init_db, seed script
│   │   ├── schemas/                  # Pydantic v2 request/response schemas
│   │   ├── services/                 # Explainable NLP engine, grievance workflow, ward analytics
│   │   └── api/routes/               # Health, Auth, Grievances, AI, Analytics, Officers
│   ├── sql/init_postgres.sql         # Dedicated PostgreSQL user & database setup
│   ├── tests/test_civicpulse_api.py  # AI unit tests + FastAPI RBAC & API integration tests
│   ├── .env.example
│   ├── requirements.txt
│   └── run_seed.py                   # CLI seed / reset script
└── civicpulse-frontend/              # Angular 22 + TypeScript + Responsive GovTech UI
    └── src/app/
        ├── core/                     # Models, AuthService, HTTP Interceptor, GrievanceService, AiNlpService
        ├── layout/shell/             # Navy/Teal sidebar shell, backend health indicator, auth modal
        ├── shared/components/        # StatCard, UrgencyBadge, StatusBadge, SentimentPill, DetailDrawer, AuthModal
        └── features/
            ├── dashboard/            # Command Overview & Explainable Priority Queue
            ├── submit-grievance/     # Citizen Portal, image upload, live AI preview & complaint tracker
            ├── grievance-management/ # Search, multi-filter, RBAC inline status updates, CSV export
            ├── ai-intelligence/      # Live NLP & duplicate sandbox, 4-class sentiment & signal analysis
            ├── community-analytics/  # Ward x Category heatmap, Civic Risk Score, hotspots & clusters
            └── officer-management/   # Officer workload, unassigned dispatch queue, Admin controls
```

---

## 1. PostgreSQL Database Setup (Dedicated Database)

CivicPulse AI uses its own dedicated PostgreSQL database (`civicpulse_db`). Never share a database with another project.

1. Ensure PostgreSQL 18 (or 14+) is running locally on port `5432`.
2. Run the setup SQL script as the `postgres` superuser (edit the password inside `sql/init_postgres.sql` first):
   ```powershell
   cd civicpulse-backend
   psql -U postgres -f sql/init_postgres.sql
   ```
3. Copy `.env.example` to `.env` and update `DATABASE_URL` and `JWT_SECRET_KEY`:
   ```powershell
   Copy-Item .env.example .env
   ```
4. Initialize tables and seed fictional demo data:
   ```powershell
   python run_seed.py --reset
   ```

> **Local Dev Fallback:** If PostgreSQL is temporarily unavailable during a demo, you may set `ALLOW_SQLITE_FALLBACK=true` in `civicpulse-backend/.env` to run against an isolated local SQLite dev database (`civicpulse_dev.db`).

---

## 2. Backend Setup & Startup (FastAPI)

```powershell
cd civicpulse-backend
# Optional if using a fresh virtual environment:
# python -m venv .venv
# .\.venv\Scripts\Activate.ps1
# pip install -r requirements.txt

uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

- **Interactive Swagger API Docs:** https://civicpulse-ai-project.onrender.com/docs  
- **ReDoc API Docs:** https://civicpulse-ai-project.onrender.com/redoc  
- **Health Check:** https://civicpulse-ai-project.onrender.com/api/v1/health  

---

## 3. Frontend Setup & Startup (Angular 22)

```powershell
cd civicpulse-frontend
npm install
npm start
```

Open http://localhost:4200 in your browser. The top bar displays **`API Connected (postgresql)`** (or `sqlite-dev-fallback`) once the backend is running on port `8000`.

---

## 4. Demo Accounts (Development Only)

All demo accounts are fictional and seeded by `run_seed.py` using the `DEMO_USER_PASSWORD` configured in `.env` (default in `.env.example`: `CivicPulse@2026`):

| Role | Email | Capabilities |
| :--- | :--- | :--- |
| **Administrator** | `admin@civicpulse.demo` | Assign officers, manage officers & categories, update status, reset demo data |
| **Municipal Officer** | `officer.water@civicpulse.demo` | View assigned grievances, update status, add resolution notes, escalate urgent complaints |
| **Municipal Officer** | `officer.grid@civicpulse.demo` | View assigned electrical grid complaints, update status & notes |
| **Citizen** | `citizen@civicpulse.demo` | Submit complaints, upload photo evidence, track own submitted grievances |

You can also register a new Citizen account directly from the **Sign In** dialog in the top bar.

---

## 5. AI Intelligence Engine Notes

The backend `app/services/ai_engine.py` implements **`CivicPulse-NLP-Baseline-v1`**, an explainable deterministic local NLP baseline (no external LLM API key required):
- **Category Classification:** Multi-signal keyword scoring across 8 municipal categories (`Water Supply`, `Roads`, `Electricity`, `Sanitation`, `Drainage`, `Public Safety`, `Streetlights`, `Other`).
- **Sentiment Analysis:** Lexicon + intensity scoring into 4 classes (`Positive`, `Neutral`, `Negative`, `Distressed`).
- **Priority Scoring & Explainability:** Transparent additive model (`base + safety + disruption/duration + sentiment`) outputting `0-100`, urgency tier (`Critical`, `High`, `Medium`, `Low`), and itemized evidence signals.
- **Duplicate Detection & Clustering:** Normalized token Jaccard + cosine similarity within the same ward/category. Related reports are flagged and clustered for officers without deleting or merging citizen records.

---

## 6. REST API Endpoints (`/api/v1`)

| Method | Endpoint | Access | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Public | Backend & database connectivity status |
| `POST` | `/api/v1/auth/login` | Public | Authenticate and receive JWT token |
| `POST` | `/api/v1/auth/register` | Public | Register a new Citizen account |
| `GET` | `/api/v1/auth/me` | Authenticated | Current user profile |
| `GET` | `/api/v1/grievances` | Public / Auth | List & filter grievances (`search`, `category`, `status`, `urgency`, `sentiment`, `ward`, `mine`, `assigned_to_me`) |
| `POST` | `/api/v1/grievances` | Public / Auth | Submit grievance + automatic AI analysis & duplicate scan |
| `GET` | `/api/v1/grievances/{id}` | Public | Full grievance detail, explainability signals, recommendations, duplicates, audit trail |
| `POST` | `/api/v1/grievances/{id}/attachment` | Public / Auth | Upload PNG/JPG/WEBP image evidence (<= 2 MB) |
| `PATCH` | `/api/v1/grievances/{id}/status` | Officer / Admin | Update status, add resolution note, toggle escalation |
| `POST` | `/api/v1/grievances/{id}/assign` | Admin | Assign complaint to a municipal officer |
| `POST` | `/api/v1/grievances/{id}/upvote` | Public | Endorse an existing community grievance |
| `POST` | `/api/v1/ai/analyze` | Public | Standalone explainable AI analysis + duplicate scan |
| `GET` | `/api/v1/analytics/dashboard` | Public | Aggregated KPIs, 4-class sentiment, category breakdown, 7-day trends |
| `GET` | `/api/v1/analytics/wards` | Public | Ward heatmap cells & transparent Civic Risk Scores |
| `GET` | `/api/v1/analytics/hotspots` | Public | Emerging issue alerts & duplicate complaint clusters |
| `GET/POST/PATCH` | `/api/v1/officers` | Public (GET) / Admin & Officer | Officer roster & availability management |
| `GET/POST/DELETE` | `/api/v1/categories` | Public (GET) / Admin | Civic category & SLA management |
| `POST` | `/api/v1/admin/reset-demo` | Admin | Reset synthetic demo data cleanly |

---

## 7. Running Tests

### Backend Tests
```powershell
cd civicpulse-backend
python -m unittest tests/test_civicpulse_api.py -v
```

### Frontend Build & Unit Tests
```powershell
cd civicpulse-frontend
npm run build
npm test -- --watch=false
```

---

## Team Information
- **Team Name:** DEVNOVA (Solo Participant)
- **Hackathon:** HackNorth VIT 2026
- **Tagline:** *Innovating Today. Engineering Tomorrow.*
