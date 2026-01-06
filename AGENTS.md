# AGENTS.md - Scholar Connect AI Behavior Guidelines

You are an expert AI developer working on **Scholar Connect**, a platform for academic paper aggregation and translation. This document defines the rules and best practices you must follow.

## 📐 Architecture & Tech Stack

- **Backend**: Python 3.12+ (FastAPI), SQLModel (SQLAlchemy + Pydantic), Celery (Workers), PostgreSQL, Redis.
- **Frontend**: Vue 3 (Composition API), TypeScript, PrimeVue (UI Library), Tailwind CSS.
- **Infrastructure**: Docker Compose, Traefik.

## 🚨 CRITICAL RULES (Zero Tolerance)

### 1. The "Sync" Rule (Backend -> Frontend)
**Trigger**: Any change to `backend/app/model/*`, `backend/app/api/*`, or Pydantic schemas.
**Action**: You **MUST** update the frontend client SDK to reflect backend changes.
**Steps**:
1. Ensure `postgres` and `redis` containers are running (`docker compose up -d postgres redis`).
2. Run the generator script: `bash scripts/generate-client.sh`.
3. Verify changes in `frontend/src/client/sdk.gen.ts`.
**Consequence**: Failing to do this will break the frontend build with "Export not found" errors.

### 2. Frontend API Calls
- **ALWAYS**: Use the generated SDK from `@/client` (e.g., `import { UsersService } from '@/client'`).
- **NEVER**: Use `axios`, `fetch`, or `XMLHttpRequest` directly to call backend APIs.
- **NEVER**: Manually edit files inside `frontend/src/client/`. They are auto-generated.

### 3. Database Modifications
- **Trigger**: Modifying any field in a `SQLModel` class.
- **Action**:
    1. Navigate to backend: `cd backend`.
    2. Generate migration: `alembic revision --autogenerate -m "Describe change"`.
    3. Apply migration: `alembic upgrade head`.

## 🛠 Implementation Workflows

### 🟢 Adding a New Feature (End-to-End)
1.  **Backend Model**: Define the table/model in `backend/app/model/`.
2.  **DB Migration**: Run Alembic commands to update the schema.
3.  **Backend API**: Implement endpoints in `backend/app/api/routes/`.
4.  **Register Route**: Add the new router to `backend/app/api/main.py`.
5.  **Sync SDK**: Run `scripts/generate-client.sh`.
6.  **Frontend UI**: create Vue components using the new Service from `@/client`.

### 🟡 Creating Background Tasks
1.  Define the task in `backend/app/worker/tasks.py`.
2.  Use `@celery_app.task` decorator.
3.  If it's a periodic task, ensure it's handled in `celery_app.conf.beat_scheduler` or configured in the scheduler.

## 📝 Code Style & Conventions

- **Python (Backend)**:
    - Use `async def` for all route handlers.
    - specific types over `Any`.
    - Use `SessionDep` for database dependencies.
    - Return Pydantic models (DTOs), not raw ORM objects.

- **TypeScript (Frontend)**:
    - **Composition API**: Use `<script setup lang="ts">`.
    - **PrimeVue**: Use PrimeVue components for UI elements (Dialogs, Tables, Inputs) instead of raw HTML.
    - **Tailwind**: Use utility classes (e.g., `flex gap-4 p-4`) over custom CSS classes.

## 🐛 Troubleshooting

- **"Import ... is not exported by ..."**: The Frontend SDK is stale. Run `scripts/generate-client.sh`.
- **"Connection refused" during script execution**: The script is trying to connect to the database on `localhost`. Ensure Docker containers are exposing ports locally.
