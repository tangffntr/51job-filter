# Multi-User Registration & Docker Deployment Design

## Overview

Transform the current single-user JobFilter system into a multi-user platform where:
- Users are created by a super admin (invitation-only, no self-registration)
- Each user gets an independent SQLite database file
- The system is deployed via a single Docker container

## User Scale

Small team: <20 concurrent users. Simplicity and reliability over horizontal scaling.

## Architecture

### Database Topology

```
data/
  users.db          ← Global auth DB (User table only)
  user_1.db         ← User 1's business data (resumes, jobs, greetings, settings, etc.)
  user_2.db         ← User 2's business data
  ...
```

The global `users.db` stores only authentication/authorization data. All business data (resumes, jobs, greetings, greeting_queue, settings) remains in per-user SQLite files with the existing schema unchanged.

### Authentication

**User model** (in `users.db`):
```
users:
  id                  INTEGER PRIMARY KEY AUTOINCREMENT
  username            VARCHAR(50) UNIQUE NOT NULL
  password_hash       VARCHAR(128) NOT NULL       -- bcrypt
  display_name        VARCHAR(100) DEFAULT ''
  role                VARCHAR(20) DEFAULT 'user'  -- 'admin' | 'user'
  is_active           BOOLEAN DEFAULT TRUE
  must_change_password BOOLEAN DEFAULT FALSE
  created_at          DATETIME
  updated_at          DATETIME
```

**JWT-based authentication**:
- Login endpoint validates credentials, returns JWT access token
- Token payload: `{"sub": user_id, "username": "...", "role": "...", "exp": ...}`
- **Dual token delivery**: Login response sets httpOnly cookie (`SameSite=Lax`) AND returns raw JWT in response body (`data.token`). Frontend stores token in localStorage for API calls via `Authorization: Bearer` header. Cookie is for page-level browser requests; header is for programmatic API calls.
- Cookie attributes: `httponly=True`, `samesite=Lax`, `path=/`, `max_age=TOKEN_EXPIRE_DAYS * 86400`
- Token expiry: 7 days (configurable via `TOKEN_EXPIRE_DAYS` env var)
- Secret key from `SECRET_KEY` env var

**CSRF protection**: `SameSite=Lax` cookie policy is sufficient for this use case (<20 internal users). No additional CSRF token needed.

**Password hashing**: bcrypt via `passlib` (cost factor 12).

**Chrome extension auth**: The Chrome extension uses `Authorization: Bearer <token>` header for all API calls. The extension stores the JWT obtained from login. The `TenantMiddleware` checks both cookie and header on every request, preferring the header.

**First-time setup**: On first startup, if no admin exists, the system creates one from `WEB_USERNAME` / `WEB_PASSWORD` env vars. A `must_change_password` flag is set to `true` on this auto-created admin; frontend forces password change before accessing other pages.

### Database Routing (Tenant Isolation)

**Engine pool**: A module-level dictionary caches SQLAlchemy engines per user_id. Each engine connects to `data/user_{user_id}.db`.

```python
_engine_pool: dict[int, Engine] = {}

def get_user_engine(user_id: int) -> Engine:
    if user_id not in _engine_pool:
        db_path = Path(settings.data_dir) / f"user_{user_id}.db"
        db_path.parent.mkdir(parents=True, exist_ok=True)
        engine = create_engine(
            f"sqlite:///{db_path}",
            connect_args={"check_same_thread": False},
        )
        Base.metadata.create_all(engine)
        _engine_pool[user_id] = engine
    return _engine_pool[user_id]
```

Engine creation uses a configurable `DATA_DIR` base path (default `./data`), uses absolute paths, and enables `check_same_thread=False` for FastAPI compatibility. SQLite WAL mode is enabled via `PRAGMA journal_mode=WAL` on first connection.

**Request flow**:
1. `TenantMiddleware` runs **after** CORS middleware. It extracts JWT from `Authorization: Bearer` header first, falls back to `auth_token` cookie.
2. Routes excluded from auth: `/api/auth/login`, `/api/auth/status`, `/assets/*`, static files, SPA fallback.
3. Decodes token → gets `user_id`
4. Checks `is_active` status; inactive users get 403
5. Sets `request.state.user_id`, `request.state.user_role`, `request.state.username`
6. `get_db()` dependency reads `request.state.user_id`, returns session from that user's engine

**Business DB initialization**: When a new user is created, `data/user_{user_id}.db` is created with all business tables (Resume, Job, Greeting, GreetingQueue, Setting). Default settings are seeded.

### API Changes

**Auth endpoints** (`/api/auth`):
| Method | Path | Access | Description |
|--------|------|--------|-------------|
| POST | `/api/auth/login` | Public | Login, returns JWT in cookie + response body |
| POST | `/api/auth/logout` | Any | Clear JWT cookie |
| GET | `/api/auth/status` | Any | Check auth status |
| PUT | `/api/auth/password` | Any user | Change own password |

**Admin endpoints** (`/api/admin/users`):
| Method | Path | Access | Description |
|--------|------|--------|-------------|
| GET | `/api/admin/users` | Admin | List all users |
| POST | `/api/admin/users` | Admin | Create user |
| PUT | `/api/admin/users/{id}` | Admin | Update user (activate/deactivate, reset password) |
| DELETE | `/api/admin/users/{id}` | Admin | Soft-delete user (set `is_active=false`). Hard delete requires separate confirmation endpoint. |

**Admin guards**: Admin cannot delete or deactivate their own account.

All existing business API endpoints (`/api/resumes`, `/api/jobs`, etc.) remain unchanged — the tenant isolation happens transparently in the dependency injection layer.

### Frontend Changes

**New pages**:
- **UserManagementView** (`/admin/users`): Admin-only. Table of users with create/edit/disable/delete actions. Uses modal forms for create and edit.

**Modified pages**:
- **LoginView**: Updated to handle JWT response format, store token in localStorage
- **App.vue / router**: Route guard checks JWT expiry, redirects to login if expired; if `must_change_password` is true, force redirect to password change page
- **SettingsView**: Add "change password" section
- **Navigation**: Show username + logout button in header; show "用户管理" link for admin users

**New composables/APIs**:
- `useAuth()` composable: stores user info (id, username, role, must_change_password) from JWT payload; decodes token locally for expiry checks
- `api/auth.ts`: login, logout, changePassword, getStatus
- `api/admin.ts`: CRUD user operations

### Docker Deployment

**Dockerfile** (single container):
```dockerfile
FROM node:20-slim AS frontend-builder
WORKDIR /app/web-ui
COPY web-ui/ .
RUN npm install && npm run build

FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ src/
COPY --from=frontend-builder /app/web-ui/dist /app/web-ui/dist
EXPOSE 8000
CMD ["uvicorn", "src.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

**docker-compose.yml**:
```yaml
services:
  jobfilter:
    build: .
    ports:
      - "8000:8000"
    volumes:
      - ./data:/app/data
    environment:
      - WEB_USERNAME=admin
      - WEB_PASSWORD=admin123
      - SECRET_KEY=change-me-to-a-random-string
      - SERVER_PORT=8000
    restart: unless-stopped
```

**.dockerignore**: venv/, node_modules/, data/, .git/, *.db, __pycache__/

### Configuration Changes

**New env vars** (`.env.example`):
```
SERVER_PORT=8000
DATA_DIR=./data                          # Base directory for all DB files
DB_URL=sqlite:///./data/users.db         # Global auth DB
SECRET_KEY=your-secret-key-here          # JWT signing key
WEB_USERNAME=admin                       # Initial admin username
WEB_PASSWORD=admin123                    # Initial admin password
TOKEN_EXPIRE_DAYS=7                      # JWT expiry in days
CORS_ORIGINS=["http://localhost:5173"]
```

`DB_URL` now points to the auth DB. Business DBs are auto-created per user.

### New Dependencies

```
PyJWT==2.8.0
bcrypt==4.1.2
passlib==1.7.4
```

### Migration Path

1. **Backend**: Add user model, auth system, tenant middleware, admin API
2. **Frontend**: Update auth flow, add admin page
3. **Docker**: Add Dockerfile + docker-compose.yml
4. **Data migration**: Existing `data/jobfilter.db` becomes the admin's business DB (`data/user_1.db`)

**Migration safety**: On startup, if `data/jobfilter.db` exists and no admin user exists yet, the system **copies** (not renames) `data/jobfilter.db` to `data/user_1.db`, creates the admin account in `users.db`, and only deletes the original after both steps succeed. If any step fails, the original file is untouched.

### Security Considerations

- Passwords hashed with bcrypt (cost factor 12)
- JWT signed with SECRET_KEY (must be changed in production)
- httpOnly cookies prevent XSS token theft
- Admin endpoints check role === 'admin'
- Tenant middleware ensures users can only access their own DB
- No self-registration reduces attack surface
