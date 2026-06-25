# The `extras` Branch, Explained (for beginners)

This document explains, in plain language, what was added to the project on the
`extras` branch and **why**. No prior payments knowledge assumed. If a word looks
scary, check the **[Glossary](#glossary)** at the bottom first.

---

## 1. The big picture

**The job we're aiming at** is a *payments / fintech* developer role. The
original project is a digital game store: you log in, browse items, and "buy"
one.

But here's the thing — in the original code, **"buying" was fake**. The purchase
endpoint just wrote a row in a database table that said "user X got product Y."
No actual money logic happened. There was no card, no payment provider, no
"did the payment succeed or fail?", no refund — nothing.

For a *payments* job, that's the most important missing piece. So the `extras`
branch **turns the fake purchase into a realistic payment system** — the kind of
thing a real store (especially one in the Middle East, like Tamatem) would use.

> **Analogy:** The original app was a shop where the cashier just writes your
> name in a notebook and hands you the item — no card machine, no till, no
> receipt that proves money moved. We added the card machine, the till, the
> receipt, and the security camera that records every step.

---

## 2. The core idea: a "payment lifecycle"

In real life, paying for something isn't one instant event. It's a little
journey with steps. We modelled that journey explicitly. A payment moves through
these **statuses**:

| Status            | What it means (plain English)                                        |
| ----------------- | -------------------------------------------------------------------- |
| `pending`         | We just started. Nothing has happened yet.                           |
| `authorized`      | The bank said "yes, this person has the money, I've put a hold on it."|
| `captured`        | We actually took the money. ✅ **This is success.**                  |
| `requires_action` | The buyer must do something else first (e.g. get redirected to pay). |
| `failed`          | The bank said no (declined card, etc.). ❌                           |
| `refunded`        | We gave a captured payment back.                                     |

> **Analogy (authorize vs capture):** When you check into a hotel, they *hold*
> some money on your card (that's **authorize**). When you check out, they
> actually *charge* you (that's **capture**). Two separate steps. We do the same.

### The journey, as a picture

```
   You click "Pay"
        │
        ▼
   ┌─────────┐    bank approves    ┌────────────┐   we take money   ┌──────────┐
   │ pending │ ──────────────────▶ │ authorized │ ────────────────▶ │ captured │ ✅
   └─────────┘                     └────────────┘                   └────┬─────┘
        │                                                                 │ refund
        │ bank says "go finish payment elsewhere"                         ▼
        ▼                                                            ┌──────────┐
   ┌────────────────┐   (later) webhook says "done"                  │ refunded │
   │ requires_action│ ──────────────────────────────▶ authorized ──▶ captured
   └────────────────┘
        │
        │ bank declines
        ▼
   ┌────────┐
   │ failed │ ❌
   └────────┘
```

When a payment reaches **`captured`**, the app finally creates the **order**
(the receipt). So now an order only exists if money really moved — not before.

---

## 3. The key concepts we added (and why they matter)

These are the things a payments team specifically looks for. Each one is a real
problem that real payment systems must solve.

### a) A "payment gateway" (and why it's swappable)

A **payment gateway** (a.k.a. **PSP** — Payment Service Provider) is the company
that actually talks to the banks/card networks for you. Examples: Stripe,
HyperPay, Checkout.com.

We didn't hard-code one. We made an **interface** (a contract) called
`PaymentGateway` that says "any payment provider must be able to do these 5
things: authorize, capture, refund, verify a webhook, read a webhook." Then we
wrote two providers behind that contract:

- **`mock`** — a *pretend* payment provider that works fully without any real
  account or internet. Perfect for development and tests.
- **`hyperpay`** — a realistic skeleton for [HyperPay](https://www.hyperpay.com/),
  a big real-world payment provider in Saudi Arabia & the Middle East.

Because everything talks to the *contract* and not a specific provider, **switching
providers is a one-line setting change** (`PAYMENT_GATEWAY=mock` or `=hyperpay`).

> **Analogy:** Think of a wall socket. Your laptop charger doesn't care which
> power company made the electricity — it just plugs into the standard socket.
> `PaymentGateway` is that standard socket. We can plug in any provider.

> **Why a job cares:** The role literally lists *"integrate payment providers"*
> and *"onboarding new payment providers."* This is exactly that skill.

### b) Idempotency (don't charge me twice!)

Imagine you click "Pay" and your internet hiccups, so you click again. Did you
just pay twice? In a bad system — yes. 😱

We support an **idempotency key**: the app sends a unique ID with the payment
request. If the *same* key arrives again, we return the **original** payment
instead of charging again.

> **Analogy:** It's like a ticket number at a deli counter. If you hand in
> ticket #42 twice, you still only get one sandwich.

> **Why a job cares:** Double-charging customers is one of the worst bugs a
> payment system can have. Knowing about idempotency signals real experience.

### c) Webhooks (the bank calling you back)

Some payment methods aren't instant. For example, with **eFAWATEERcom** (a
Jordanian bill-payment method), the buyer gets sent somewhere else to pay, and
you find out later whether it worked.

So the payment provider **calls your server back** when it's done — that callback
is a **webhook**. We have an endpoint, `/api/payments/webhook`, that listens for
these "hey, the payment finished" messages and then finishes the order.

**Security:** anyone could *fake* a "payment succeeded!" message. So every
webhook is **signed** with a secret code (HMAC), and we **verify the signature**
before believing it. A fake/unsigned message is rejected.

> **Analogy:** A webhook is the pizza place texting you "your order is ready."
> The signature is a secret password in the text so you know it's really them
> and not a prankster.

### d) An audit trail (the security camera)

Every time a payment changes status, we save a permanent record in a table
called `payment_events`. We never edit or delete these — we only add. So we can
always reconstruct exactly what happened to any payment, in order.

Real example from our test run:

```
payment_id |   event_type    |   from_status   |   to_status
-----------+-----------------+-----------------+----------------
         2 | created         |                 | pending
         2 | requires_action | pending         | requires_action
         2 | authorized      | requires_action | authorized
         2 | captured        | authorized      | captured
         2 | refunded        | captured        | refunded
```

> **Why a job cares:** The role mentions *reconciliation, troubleshooting, and
> reporting*. All of those are built on having a trustworthy history like this.

### e) MENA payment methods & currencies (knowing the local market)

Tamatem is a Middle-East/North-Africa (MENA) games company. People there don't
all pay with Visa — they use local methods. So we modelled them:

| Region            | Currency | Payment methods available                                  |
| ----------------- | -------- | ---------------------------------------------------------- |
| 🇸🇦 Saudi (`SA`)  | **SAR**  | mada, STC Pay, Apple Pay, Visa, Mastercard                 |
| 🇯🇴 Jordan (`JO`) | **JOD**  | eFAWATEERcom, CLIQ, Zain Cash, Visa, Mastercard, Apple Pay |

The app knows that a Saudi product is priced in SAR and can only be paid with
Saudi-valid methods. Try to pay for a Saudi item with a Jordan-only method and
it correctly refuses.

> **Why a job cares:** It shows you researched *their* actual business, not just
> "payments in general."

---

## 4. What happens when you pay — a full walkthrough

Let's trace a real request (these are real results from testing the running app).

**Step 1 — Ask what methods are available** for a Saudi product:
```
GET /api/payments/methods?location=SA
→ { "currency": "SAR", "methods": ["mada","stc_pay","apple_pay","visa","mastercard"] }
```

**Step 2 — Pay** for product #2 (a Saudi item) using mada:
```
POST /api/payments     { "product_id": 2, "method": "mada" }
→ {
    "payment_id": 1,
    "amount": 120.0, "currency": "SAR",
    "status": "captured",        ← success!
    "order_id": 1,               ← the order/receipt was created
    "provider": "mock"
  }
```
That was a *synchronous* (instant) method, so it went `pending → authorized →
captured` in one go and created the order.

**Step 3 — An *asynchronous* method** (product #1, Jordan, eFAWATEERcom):
```
POST /api/payments    { "product_id": 1, "method": "efawateercom" }
→ {
    "payment_id": 2,
    "status": "requires_action",                       ← not done yet
    "next_action_url": "https://pay.mock/redirect/..." ← send buyer here
  }
```
The buyer goes off to pay. Later, the provider calls our **webhook**:
```
POST /api/payments/webhook   (signed)   { "provider_ref": "...", "status": "authorized" }
→ the payment becomes "captured" and the order is created.
```

**Step 4 — Refund** it:
```
POST /api/payments/2/refund
→ { "status": "refunded" }
```

If a card is declined, you instead get `status: "failed"` with a reason — and we
*still* save that attempt in the audit trail (failures matter too).

---

## 5. File-by-file: what was added and what each file does

You don't need to read the code — this is just a map so nothing feels like magic.
The project is organised in **layers**: `presentation` (the web endpoints) →
`application` (the logic) → `infrastructure` (database & providers) → `domain`
(the core concepts). We added to each layer.

### Brand-new files

| File | Layer | What it does (plain English) |
| ---- | ----- | ---------------------------- |
| `domain/entities/payment.py` | domain | Defines the core ideas: the list of currencies, payment methods, statuses, and the `Payment` itself. Also the rules for which methods belong to which region. |
| `domain/entities/payment_event.py` | domain | One row of the audit trail (a single "this changed to that" record). |
| `infrastructure/payments/gateway.py` | infra | The **contract** every payment provider must follow (authorize/capture/refund/webhook). |
| `infrastructure/payments/mock_gateway.py` | infra | A fake-but-fully-working provider for dev & tests. Signs/verifies webhooks for real. |
| `infrastructure/payments/hyperpay_gateway.py` | infra | A realistic skeleton for the real HyperPay provider, showing how a real one is wired. |
| `infrastructure/payments/registry.py` | infra | Picks which provider to use based on a setting. |
| `infrastructure/repo/payment_repo.py` | infra | Reads/writes payments in the database. |
| `infrastructure/repo/payment_event_repo.py` | infra | Reads/writes audit-trail rows. |
| `application/payment_service.py` | application | **The brain.** Runs the whole lifecycle: create → authorize → capture → refund, handles idempotency and webhooks, creates the order on success. |
| `presentation/models/payment.py` | presentation | The shapes of the request/response JSON for the payment endpoints. |
| `presentation/routes/payment_routes.py` | presentation | The actual web endpoints (`/api/payments/...`). |
| `infrastructure/db/alembic/versions/0002_payments.py` | infra | A **migration**: the script that adds the new database tables when the app starts. |
| `tests/test_payments.py` | tests | 13 automated tests proving all of the above works. |
| `backend/PAYMENTS.md` | docs | A more technical write-up of the payments design. |

### Existing files we modified (and why)

| File | What changed |
| ---- | ------------ |
| `infrastructure/db/connection.py` | Added the new `payments` and `payment_events` tables, and a `currency` column on orders. |
| `domain/entities/order.py` | Orders now remember their currency. |
| `config.py` | New settings: which provider to use, the webhook secret, etc. |
| `errors/exceptions.py` + `exceptionhandlers.py` | New, clear error types (e.g. "payment declined" → HTTP 402, "method not allowed here" → 422). |
| `presentation/middleware/authmiddleware.py` | Let the webhook endpoint skip the login check (it's verified by signature instead). |
| `app.py` | Plugged in the new payment endpoints. |
| `tests/conftest.py` | A small fix so the tests can run *inside* the Docker container too (see note below). |
| `README.md` | Documented the new endpoints and feature. |

---

## 6. How to run it yourself

Everything runs in Docker, so you don't need Python installed.

**Start the app:**
```bash
docker compose up --build
```
- Web app: http://localhost:3000
- API + interactive docs: http://localhost:8000/docs  ← you can click "Try it out" here
- Login: `admin` / `password`

**Run the tests** (proves the payment logic works):
```bash
docker compose exec -e TEST_DB_HOST=db backend python -m pytest
```
You should see `25 passed`.

> **Note on `TEST_DB_HOST=db`:** the database lives in a container called `db`.
> When tests run *inside* another container, they need to know that name. When
> tests run on your own computer instead, leave it off (it defaults to
> `localhost`). This was a small fix we made so both ways work.

**Stop everything:**
```bash
docker compose down          # add -v to also wipe the database
```

---

## 7. How this maps to the job description

| The job asks for…                              | What we built that shows it                              |
| ---------------------------------------------- | -------------------------------------------------------- |
| Integrate payment providers (PSPs) via APIs    | The `PaymentGateway` contract + mock + HyperPay skeleton |
| Troubleshoot payment issues                    | Webhooks, idempotency, and the `payment_events` audit log |
| Analyze transaction flows & reconciliation     | The append-only event history every report builds on      |
| Onboard new payment methods/providers          | Add a method in one line; swap provider with one setting |
| Reports & dashboards from transaction data     | The data model is ready for it (a natural next step)     |
| REST APIs + JSON                               | All the new `/api/payments` endpoints                    |
| SQL / databases                                | New tables, migration, foreign keys, a unique constraint |

---

## 8. What could come next

These build directly on what's here, if you want to keep impressing:

1. **Fraud / risk checks** — score a payment before approving it (e.g. too many
   attempts too fast, suspicious amount). The job lists *fraud prevention*.
2. **A finance dashboard** — charts of sales, success rates, refunds by method
   and currency. The job lists *reports and dashboards*.
3. **Reconciliation** — match our records against the provider's daily settlement
   file and flag mismatches. The job lists *reconciliation processes*.

---

## Glossary

- **PSP / payment gateway** — the company that talks to banks/cards for you
  (Stripe, HyperPay, …).
- **Authorize** — the bank puts a temporary *hold* on the money.
- **Capture** — actually *taking* the held money.
- **Refund** — giving captured money back.
- **Idempotency key** — a unique ID on a request so retrying it doesn't charge
  twice.
- **Webhook** — the provider's server calling *your* server to report an update.
- **HMAC / signature** — a secret-based stamp that proves a message is genuine.
- **Audit trail** — a permanent, append-only history of what happened.
- **Migration** — a script that updates the database structure.
- **mada / STC Pay / eFAWATEERcom / CLIQ / Zain Cash** — real local payment
  methods in Saudi Arabia and Jordan.
- **SAR / JOD** — the Saudi Riyal and Jordanian Dinar currencies.
- **Mock** — a fake stand-in used for testing (here, a pretend payment provider).
```
