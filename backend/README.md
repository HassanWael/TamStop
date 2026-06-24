# Backend — Tamatem Game Store API

Python · FastAPI · PostgreSQL · SQLAlchemy 2.0 (async, Core), organized in simple layers:
`presentation` → `application` → `domain` / `infrastructure`.

## Layout

```
app.py                       FastAPI app: routers, middleware, CORS, OpenAPI (Bearer), /health.
game_store_api/
├── config.py                Config (env vars via python-dotenv).
├── alembic.ini              Alembic config (script_location points into infrastructure/db/alembic).
├── domain/
│   └── entities/            Plain dataclass entities (Product, User, Order) with to_dict().
├── application/             Services (AuthService, ProductService, OrderService) — orchestration.
├── infrastructure/
│   ├── db/
│   │   ├── connection.py    SQLAlchemy Core MetaData + Table definitions + async engine.
│   │   └── alembic/         Migration environment + versions.
│   ├── repo/                Generic BaseRepo + per-entity repos (Core queries, map rows↔entities).
│   ├── security/            jwt.py (encode/decode), password.py (bcrypt).
│   └── unit_of_work.py      `unit_of_work` context manager + `@uow` decorator (one tx per call).
├── errors/                  Exception classes + handlers (consistent JSON errors).
└── presentation/
    ├── middleware/          AuthMiddleware (validates JWT, sets request.state.user_id).
    ├── models/              Pydantic request/response models.
    └── routes/              auth_routes, product_routes, order_routes.
bin/boot.sh                  Container entrypoint: migrate → seed → import CSV → uvicorn.
scripts/                     import_csv.py, seed_user.py.
tests/                       pytest suite (auth, products, orders).
```

**How a request flows:** `routes` (Pydantic in/out) → a `service` method wrapped in `@uow`
(which opens a transaction and injects the connection) → `repo` methods that run SQLAlchemy
Core statements and map rows to/from domain entities. Authentication is handled once in
`AuthMiddleware`: it validates the `Bearer` JWT and puts the user id on `request.state`.

## Run with Docker

Use the root `docker-compose.yml` (`docker compose up --build`). On startup `bin/boot.sh`
applies migrations, seeds the default user, and imports the CSV (all idempotent).

## Run locally

```bash
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                               # then edit DATABASE_URL etc.
alembic -c game_store_api/alembic.ini upgrade head
python scripts/seed_user.py
python scripts/import_csv.py ../items.csv
uvicorn app:app --reload
```

API: http://localhost:8000 · Docs: http://localhost:8000/docs

## Database

Three tables (see `game_store_api/infrastructure/db/connection.py` and the migration in
`game_store_api/infrastructure/db/alembic/versions/`):

- **products** — `id` (integer PK, from CSV), `title`, `description`, `price` (numeric), `location` (enum `JO`/`SA`), `created_at`.
- **users** — `id` (auto-increment PK), `username` (unique), `password_hash` (bcrypt), `created_at`.
- **orders** — `id` (auto-increment PK), `user_id` → users, `product_id` → products, `price` (snapshot), `created_at`.

Migrations are managed with Alembic:
`alembic -c game_store_api/alembic.ini revision --autogenerate -m "…"`, then `… upgrade head`.

## Scripts

- `python scripts/import_csv.py <path>` — validate and import products; invalid rows are skipped with a logged reason; existing ids are updated (idempotent).
- `python scripts/seed_user.py` — create the default user from `DEFAULT_USER_*` if it does not already exist.

## Tests

```bash
python -m pytest            # locally (needs a reachable PostgreSQL)
# or: docker compose exec backend python -m pytest
```

`tests/conftest.py` provisions a separate `game_store_test` database, creates the schema from
the Core metadata, and points the unit-of-work engine at it for the duration of each test.
Coverage: login (success / bad credentials / unknown user), protected-route 401, product
pagination / second page / location filter / details / 404, and purchase (success / auth
required / unknown product).
