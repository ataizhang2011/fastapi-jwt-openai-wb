WorkingBetter AI

An AI-powered full-stack task management and career intelligence platform built with React and FastAPI. Beyond standard Kanban CRUD workflows and multi-provider OAuth authentication, it integrates an LLM-driven Tech Lead assistant that breaks down high-level product requirements into actionable subtasks, alongside an isolated AI Resume & Career Analysis module.

Key Features

• AI Task Breakdown: Converts natural language requirements into 3–5 structured technical subtasks (Frontend, Backend, Database, Design) using structured JSON outputs (AsyncOpenAI / Gemini).
• AI Career & Resume Analysis: Independent vertical domain module that evaluates resumes and provides career insights, decoupled from Kanban task data.
• Batch Task Creation: One-click persistence of AI-generated subtasks into projects with transactional database commits and N+1 query optimization (joinedload).
• Multi-Provider Authentication: Supports standard credential login (bcrypt hashing + JWT) alongside seamless Google OAuth 2.0 and GitHub OAuth account linking.

Tech Stack

• Frontend: React (Vite), Axios, React Router, Tailwind CSS (Deployed on Vercel)
• Backend: Python 3.10+, FastAPI, SQLAlchemy ORM, Pydantic v2, PyJWT, Bcrypt
• Database: MySQL / PostgreSQL (Relational schema for Users, Projects, Tasks, Types, States, and Career Analytics)
• AI Integration: OpenAI Python SDK (AsyncOpenAI) compatible with Gemini / OpenAI endpoints

System Architecture & Directory Structure

Architecture Decision: Hybrid Modular Monolith

This backend adopts a pragmatic Hybrid Modular Monolith architecture tailored to data coupling boundaries:

1. Shared Core & Layered Structure (routers/ & services/): Authentication, user management, and Kanban task modules share tightly coupled relational models (Usuario, Tarea, Proyecto, Tipo, Estado), making a standard layered separation ideal for query optimization and maintainability.
2. Isolated Vertical Domain (app/domains/career/): The AI Career & Resume Analysis module is completely decoupled from Kanban task tables—sharing only the global user identity (id_usuario) and JWT security layer. Isolating it as a self-contained domain module prevents cross-domain clutter and allows it to be independently scaled or extracted into a standalone microservice in the future.
   text
   workingbetter-react/
   ├── frontend/ # React SPA client
   │ ├── src/
   │ │ ├── api/ # Centralized Axios instance & token interceptors
   │ │ ├── pages/ # Login, Register, Dashboard, Career views
   │ │ └── App.jsx # Protected routes & global auth state
   │ └── package.json
   │
   └── backend/ # FastAPI RESTful API
   ├── main.py # App entry point, CORS middleware, router mounting
   ├── config.py # Centralized environment & settings management
   ├── security.py # Global JWT generation & Depends(get_current_user)
   ├── database.py # SQLAlchemy engine & session lifecycle
   ├── models.py # Core relational ORM models (Users, Projects, Tasks)
   ├── schemas.py # Core Pydantic validation contracts
   │
   ├── routers/ # [Layered Core] Presentation layer (HTTP & status codes)
   │ ├── auth_router.py # /api/login, /api/register, /api/auth/{google,github}
   │ ├── tarea_router.py # /api/tareas CRUD & /batch endpoints
   │ └── ai_router.py # /api/ai/breakdown async endpoint
   ├── services/ # [Layered Core] Business logic & DB transactions
   │ ├── auth_service.py # Password hashing & OAuth account linking
   │ ├── tarea_service.py # Query optimization & batch task persistence
   │ └── ai_service.py # Prompt engineering & non-blocking LLM calls
   │
   ├── app/ # [Vertical Domains] Self-contained business modules
   │ └── domains/
   │ └── career/ # AI Resume & Career Analysis (Decoupled from Kanban)
   │ ├── models.py # Career-specific ORM tables
   │ ├── schemas.py # Career request/response schemas
   │ ├── service.py # Resume parsing & AI evaluation logic
   │ └── router.py # /api/career endpoints
   └── requirements.txt
   请谨慎使用此类代码。

Data Flow Lifecycle

1. Client Request: React attaches the Bearer <JWT> header via Axios interceptors and sends a JSON payload.
2. Validation & Security: Pydantic schemas validate input contracts while security.py verifies token signatures before reaching business logic.
3. Domain / Service Execution: Routers delegate work to services/ (for core Kanban workflows) or app/domains/career/ (for isolated career analytics), keeping HTTP handling decoupled from database transactions.
4. Response Serialization: Output schemas filter sensitive fields and return clean JSON to update React state.

Environment Variables Setup

Create a .env file inside the backend/ directory based on the template below (never commit your actual .env file to version control):
env

# ================= Database Configuration =================

DATABASE_URL=mysql+pymysql://user:password@localhost:3306/workingbetter_db

# ================= Security & JWT =========================

SECRET_KEY=your_super_secret_jwt_signing_key_here

# ================= LLM / AI Assistant =====================

LLM_API_KEY=your_openai_or_gemini_api_key
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_MODEL=gemini-2.5-flash

# ================= OAuth 2.0 Credentials ==================

GOOGLE_CLIENT_ID=your_google_oauth_client_id.apps.googleusercontent.com
GITHUB_CLIENT_ID=your_github_oauth_client_id
GITHUB_CLIENT_SECRET=your_github_oauth_client_secret
请谨慎使用此类代码。

Local Development Setup

1. Clone the Repository

bash
git clone https://github.com/your-username/workingbetter-react.git
cd workingbetter-react
请谨慎使用此类代码。

2. Backend Setup (FastAPI)

bash
cd backend

# Create and activate a virtual environment

python -m venv venv
source venv/bin/activate # On Windows: venv\Scripts\activate

# Install dependencies

pip install -r requirements.txt

# Start the development server

uvicorn main:app --reload --port 5000
请谨慎使用此类代码。
Once running, interactive API documentation (Swagger UI) is available at: http://localhost:5000/docs

3. Frontend Setup (React)

bash
cd ../frontend

# Install dependencies

npm install

# Start the Vite dev server

npm run dev
请谨慎使用此类代码。
Access the application at: http://localhost:5173

Key Engineering Highlights

• Pragmatic Boundary Design: Combines layered architecture for shared core entities with vertical domain isolation (app/domains/career/) for independent features, avoiding both tight coupling and premature microservices overhead.
• Non-Blocking AI Calls: Uses AsyncOpenAI inside async def routes so external LLM latency never blocks the main Uvicorn event loop.
• N+1 Query Prevention: Uses SQLAlchemy joinedload when fetching tasks across Proyecto, Tipo, Estado, and Usuario relationships.
• Unified OAuth Onboarding: Automatically links existing accounts by email or provisions new users with collision-safe aliases and randomized bcrypt password placeholders.
