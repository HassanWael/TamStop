# Frontend — Tamatem Game Store

Next.js (App Router) · TypeScript · Tailwind CSS · shadcn/ui.

## Pages

| Route             | Purpose                                                                       |
| ----------------- | ----------------------------------------------------------------------------- |
| `/`               | Auth-aware redirect → `/products` (authenticated) or `/login`.                |
| `/login`          | Username/password form; stores the JWT in `localStorage` on success.          |
| `/products`       | Responsive product grid with pagination and a location filter (All/JO/SA).    |
| `/products/[id]`  | Product details with a **Buy** button that creates an order.                  |
| `/receipt`        | Order receipt (id, product info, date, price) after a purchase.               |

All pages except `/login` are wrapped in `AuthGuard`, which redirects unauthenticated users to `/login`. Every API request carries the `Bearer` token; a `401` clears the token and returns the user to login.

## Layout

```
src/
├── app/            Routes (layout, login, products, products/[id], receipt) + globals.css
├── components/     auth-guard, site-header, product-card, pagination-controls, location-filter
│   └── ui/         shadcn primitives (button, card, input, label, select, badge, skeleton)
├── lib/            api.ts (fetch wrapper), auth.ts (token storage), types.ts, utils.ts (cn)
└── hooks/          useAuth (logout)
```

## Run with Docker

Built and served via the root `docker-compose.yml` (production `standalone` build). App: http://localhost:3000.

## Run locally

```bash
cp .env.local.example .env.local      # set NEXT_PUBLIC_API_URL (default http://localhost:8000/api)
npm install
npm run dev                            # http://localhost:3000
```

Other scripts: `npm run build` (production build), `npm run start` (serve the build), `npm run lint`.

## Configuration

`NEXT_PUBLIC_API_URL` points the client at the backend. It is **inlined at build time**, so changing it for a Docker image requires rebuilding with the new value (the compose `frontend.build.args` sets it).

## UI notes

- Product titles are rendered larger and bold (`text-xl font-bold`), visually distinct from the description.
- The grid is responsive: 1 column on mobile, 2 on small screens, 3 on large (`grid-cols-1 sm:grid-cols-2 lg:grid-cols-3`).
- Receipt data is passed via `sessionStorage`, so it survives a same-tab refresh.
