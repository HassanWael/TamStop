# Payments

This service turns the store's purchase step from a stub (insert an order row)
into a realistic **payment lifecycle** behind a **PSP-agnostic gateway**, with
MENA-focused methods and currencies. It's the piece that maps the codebase onto
a payments/fintech remit: provider integration, idempotency, webhooks, refunds,
and an auditable transaction history.

## Lifecycle

A payment moves through an explicit state machine. Synchronous methods (cards,
mada, STC Pay, CLIQ, Apple Pay) authorize and capture in one request; the two
asynchronous methods (eFAWATEERcom, Zain Cash) return a redirect and settle
later via a webhook.

```
                         ┌─────────────┐
   create_payment ─────▶ │   PENDING   │
                         └──────┬──────┘
            authorize           │
        ┌───────────────────────┼───────────────────────┐
        ▼                       ▼                        ▼
  ┌───────────┐         ┌────────────────┐         ┌──────────┐
  │AUTHORIZED │         │REQUIRES_ACTION │         │  FAILED  │
  └─────┬─────┘         └───────┬────────┘         └──────────┘
        │ capture        webhook │ (authorized)
        │                        ▼
        │                  ┌───────────┐
        │                  │AUTHORIZED │
        │                  └─────┬─────┘
        ▼                        ▼ capture
  ┌───────────┐  ◀───────────────┘
  │ CAPTURED  │ ──── refund ────▶ ┌──────────┐
  └───────────┘                   │ REFUNDED │
   creates the order              └──────────┘
```

Every transition writes an immutable row to `payment_events` (an append-only
audit log), so any payment's full history — and the data reconciliation and
finance reporting build on — is reconstructable:

```
payment_id |   event_type    |   from_status   |   to_status
-----------+-----------------+-----------------+----------------
         2 | created         |                 | pending
         2 | requires_action | pending         | requires_action
         2 | authorized      | requires_action | authorized
         2 | captured        | authorized      | captured
         2 | refunded        | captured        | refunded
```

## API

All endpoints require a Bearer token except the webhook (server-to-server,
authenticated by HMAC signature instead).

| Method | Path                              | Description                                            |
| ------ | --------------------------------- | ------------------------------------------------------ |
| GET    | `/api/payments/methods?location=` | Methods + settlement currency available in a region    |
| POST   | `/api/payments`                   | Pay for a product (see statuses below). Idempotent.    |
| GET    | `/api/payments/{id}`              | Payment status (poll this after a redirect)            |
| POST   | `/api/payments/{id}/refund`       | Refund a captured payment                              |
| POST   | `/api/payments/webhook`           | Receive async PSP notifications (HMAC-verified)        |

`POST /api/payments` returns the payment resource; its `status` is the outcome:

- **`captured`** — done; `order_id` references the created order.
- **`requires_action`** — redirect the buyer to `next_action_url`; the payment
  finishes when the PSP calls the webhook.
- **`failed`** — declined; `failure_reason` explains why. The attempt is still
  recorded (declines are normal, audited events — not lost on a rollback).

## Idempotency

Send an `Idempotency-Key` header on `POST /api/payments`. The first request
creates the payment; any replay with the same key (per user) returns the
**original** payment instead of charging again. Backed by a unique constraint on
`(user_id, idempotency_key)`.

## Webhooks

Async methods are confirmed out-of-band. The PSP posts a notification to
`/api/payments/webhook`; the gateway **verifies the HMAC-SHA256 signature**
(`X-Signature`) over the raw body before anything is trusted, then the payment
is advanced (authorize → capture → create order). Redelivery is safe — a webhook
for an already-terminal payment is an idempotent no-op.

## MENA methods & currencies

A product's region (`JO`/`SA`) determines its settlement currency and the
methods a buyer can use. Adding or restricting a method is a one-line change in
`domain/entities/payment.py`.

| Region | Currency | Methods                                                    |
| ------ | -------- | ---------------------------------------------------------- |
| SA     | SAR      | mada, STC Pay, Apple Pay, Visa, Mastercard                 |
| JO     | JOD      | eFAWATEERcom*, CLIQ, Zain Cash*, Visa, Mastercard, Apple Pay |

\* asynchronous (redirect/voucher) methods.

## Onboarding a new PSP

The application layer depends only on the `PaymentGateway` interface
(`infrastructure/payments/gateway.py`), never on a concrete provider. To add a
provider you implement that interface and register it — no changes to services,
routes or the domain:

1. Implement `authorize` / `capture` / `refund` / `verify_webhook` / `parse_webhook`.
2. Register it in `infrastructure/payments/registry.py`.
3. Select it with `PAYMENT_GATEWAY=<name>`.

Two implementations ship:

- **`mock`** (default) — a self-contained simulation that exercises the entire
  lifecycle, signs/verifies real HMAC webhooks, and needs no credentials.
  Test convention: any amount ending in **.99** is declined.
- **`hyperpay`** — a faithful integration skeleton against HyperPay/OPPWA (a
  dominant KSA/MENA PSP with native mada/STC Pay/Apple Pay). It shows the real
  COPYandPAY request/response shape; supply sandbox `HYPERPAY_ENTITY_ID` /
  `HYPERPAY_ACCESS_TOKEN` to run it.

## Configuration

| Variable                 | Description                               | Default        |
| ------------------------ | ----------------------------------------- | -------------- |
| `PAYMENT_GATEWAY`        | Active PSP (`mock` \| `hyperpay`)         | `mock`         |
| `PAYMENT_WEBHOOK_SECRET` | HMAC secret for webhook signatures        | dev placeholder |
| `PAYMENT_RETURN_URL`     | Where async methods redirect the buyer    | localhost:3000 |
| `HYPERPAY_*`             | HyperPay base URL / entity id / token     | test host / —  |

## Trade-offs & next steps

- The gateway is called inside the request's unit-of-work transaction. Fine for
  this scope and the in-process mock; a production system would call the PSP
  outside the DB transaction (or via an outbox) to avoid holding a transaction
  open across a network call.
- Authorize+capture are modelled as distinct steps but run together for
  synchronous methods (correct for digital goods). Separating them (manual
  capture, partial capture) is a natural extension.
- Natural follow-ons that build directly on `payments` + `payment_events`:
  settlement-file **reconciliation**, a **finance dashboard** (GMV, auth rate,
  refund rate by method/currency), and a **risk/fraud** check before authorize.
```
